"""Play a Spine 4.2 JSON export at its real speed and save what a person needs to review it.

  preview.py FILE.json --output NEW_FOLDER [--images DIR | --atlas FILE.atlas] [--anim CLIP]

Writes one 1x MP4 and one pose sheet per clip (add --gif for a GIF) and
preview.json. Frames are drawn by the official spine-webgl runtime in headless
Chrome or Edge, then encoded by FFmpeg. None of the three ships with this
repository; README.md says how to get them. The source file is only read.
"""
from __future__ import annotations

import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
BROWSERS = {
    "win32": [f"{{{root}}}/{name}" for root in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
              for name in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")],
    "darwin": ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
               "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
               "/Applications/Chromium.app/Contents/MacOS/Chromium"],
}


class PreviewError(Exception):
    pass


def png_size(path):
    with open(path, "rb") as handle:
        head = handle.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise PreviewError(f"not a PNG: {path}")
    return struct.unpack(">II", head[16:24])


def loose_atlas(images):
    """Describe a folder of separate PNG files as an atlas with one page per file."""
    pages = []
    for path in sorted(Path(images).rglob("*.png")):
        name = path.relative_to(images).as_posix()
        width, height = png_size(path)
        pages.append(f"{name}\nsize: {width}, {height}\nfilter: Linear, Linear\n{name[:-4]}\nbounds: 0, 0, {width}, {height}\n")
    if not pages:
        raise PreviewError(f"no PNG below {images}")
    return "\n".join(pages)


def find_art(source, skeleton, images=None, atlas=None):
    """(atlas file or None, folder with the images)."""
    if images:
        return None, images.resolve()
    atlas = atlas or next((p for p in (source.with_suffix(".atlas"), source.with_name(source.stem + ".atlas.txt")) if p.is_file()), None)
    if atlas:
        return atlas.resolve(), atlas.resolve().parent
    stored = (skeleton.get("skeleton") or {}).get("images")
    for folder in ([source.parent / stored] if stored else []) + [source.parent / "images"]:
        if folder.is_dir():
            return None, folder.resolve()
    raise PreviewError("no atlas or images folder beside the file; pass --images or --atlas")


def find_browser(explicit=None):
    explicit = explicit or os.environ.get("T3LAB_BROWSER")
    if explicit:
        return explicit
    for pattern in BROWSERS.get(sys.platform, ()):
        path = re.sub(r"\{(.+?)\}", lambda m: os.environ.get(m[1], "?"), pattern)
        if Path(path).is_file():
            return path
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        if shutil.which(name):
            return shutil.which(name)
    raise PreviewError("Chrome, Edge or Chromium not found; pass --browser or set T3LAB_BROWSER")


def find_runtime(explicit=None):
    path = explicit or os.environ.get("LAB_SPINE_RUNTIME")
    if not path:
        raise PreviewError("the Spine runtime is not bundled; download spine-webgl 4.2, then pass --runtime spine-webgl.js "
                           "or set LAB_SPINE_RUNTIME (see lab/tools/spine-preview/README.md)")
    if not Path(path).is_file():
        raise PreviewError(f"runtime not found: {path}")
    return Path(path)


def find_ffmpeg(explicit=None):
    path = shutil.which(explicit or "ffmpeg")
    if not path:
        raise PreviewError("FFmpeg not found; install it or pass --ffmpeg")
    return path


def under(base, name):
    """Resolve a request below base; anything else is refused."""
    parts = PurePosixPath(name).parts
    if not parts or any(part in ("..", "/") or ":" in part or "\\" in part for part in parts):
        return None
    path = Path(base).joinpath(*parts)
    return path if path.is_file() else None


def make_handler(job, files, images, frames, state):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def reply(self, body, kind="application/octet-stream", code=200):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path == "/job.json":
                return self.reply(json.dumps(job).encode(), "application/json")
            if path in files:
                return self.reply(*files[path])
            target = under(images, path[len("/data/"):]) if path.startswith("/data/") else None
            return self.reply(target.read_bytes(), "image/png") if target else self.reply(b"", code=404)

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            match = re.fullmatch(r"/frame/(\d+)/(\d+)", self.path)
            if match:
                folder = frames / match[1]
                folder.mkdir(exist_ok=True)
                (folder / f"{int(match[2]):05d}.png").write_bytes(body)
            elif self.path in ("/done", "/failed"):
                state["result" if self.path == "/done" else "error"] = body.decode("utf-8", "replace")
                state["event"].set()
            self.reply(b"")
    return Handler


class Server(ThreadingHTTPServer):
    request_queue_size = 64

    def handle_error(self, request, client_address):
        # The page retries a dropped connection; anything else is worth seeing.
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


def run_browser(browser, handler, state, profile, timeout):
    server = Server(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    process = subprocess.Popen(
        [browser, "--headless=new", f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
         "--disable-extensions", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         f"http://127.0.0.1:{server.server_port}/"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not state["event"].wait(timeout):
            raise PreviewError(f"the browser gave no result after {timeout}s")
    finally:
        process.terminate()
        try:
            process.wait(20)
        except subprocess.TimeoutExpired:
            process.kill()
        server.shutdown()
        server.server_close()
    if "error" in state:
        raise PreviewError("Spine runtime: " + state["error"][:600])
    return json.loads(state["result"])


def ffmpeg(tool, *args):
    done = subprocess.run([tool, "-hide_banner", "-loglevel", "error", "-nostdin", "-n", *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise PreviewError("FFmpeg: " + done.stderr.strip()[-600:])


def encode(tool, folder, output, stem, fps, count, size, gif):
    source = ("-framerate", fps, "-i", folder / "%05d.png")
    made = {"video": f"{stem}_1x.mp4", "sheet": f"{stem}_poses.png"}
    # A keyframe on every frame lets a review page step to any frame exactly.
    ffmpeg(tool, *source, "-c:v", "libx264", "-crf", 16, "-g", 1, "-pix_fmt", "yuv420p", "-movflags", "+faststart", output / made["video"])
    every = max(1, math.ceil(count / 16))
    shown = math.ceil(count / every)
    columns = min(4, shown)
    ffmpeg(tool, *source, "-vf", f"select='not(mod(n,{every}))',scale=320:-2,tile={columns}x{math.ceil(shown / columns)}",
           "-frames:v", 1, output / made["sheet"])
    if gif:
        made["gif"] = f"{stem}.gif"
        # A GIF delay is a whole number of 1/100 s, so 25 or 20 fps keep the speed exact.
        rate = next((r for r in (50, 25, 20) if r <= fps), 10)
        ffmpeg(tool, *source, "-vf", f"fps={rate},split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
               output / made["gif"])
        made["gifFps"] = rate
    made["sheetEveryFrames"] = every
    return made


def color(text):
    match = re.fullmatch(r"#?([0-9a-fA-F]{6})", text)
    if not match:
        raise argparse.ArgumentTypeError("use RRGGBB")
    return [int(match[1][i:i + 2], 16) / 255 for i in (0, 2, 4)]


def preview(args):
    source = args.source.resolve()
    payload = source.read_bytes()
    skeleton = json.loads(payload.decode("utf-8-sig"))
    version = str((skeleton.get("skeleton") or {}).get("spine", ""))
    if not version.startswith("4.2"):
        raise PreviewError(f"this tool reads Spine 4.2 exports; the file says {version or 'nothing'}")
    names = list(skeleton.get("animations") or {})
    clips = args.anim or names
    if not clips or set(clips) - set(names):
        raise PreviewError(f"clip not found; available: {', '.join(names) or 'none'}")
    atlas, images = find_art(source, skeleton, args.images, args.atlas)
    text = atlas.read_text(encoding="utf-8-sig") if atlas else loose_atlas(images)
    runtime, browser, tool = find_runtime(args.runtime), find_browser(args.browser), find_ffmpeg(args.ffmpeg)
    output = args.output.resolve()
    if output.exists():
        raise PreviewError(f"output already exists, choose a new folder: {output}")
    job = {"clips": clips, "fps": args.fps, "width": args.size[0], "height": args.size[1], "skin": args.skin,
           "camera": args.camera, "background": args.background}
    files = {"/": ((HERE / "page.html").read_bytes(), "text/html; charset=utf-8"),
             "/runtime.js": (runtime.read_bytes(), "text/javascript; charset=utf-8"),
             "/data/skeleton.json": (json.dumps(skeleton).encode(), "application/json"),
             "/data/skeleton.atlas": (text.encode("utf-8"), "text/plain; charset=utf-8")}
    # Chrome may still hold a profile file for a moment after it exits.
    with tempfile.TemporaryDirectory(prefix="spine-preview-", ignore_cleanup_errors=True) as temporary:
        frames = Path(temporary) / "frames"
        frames.mkdir()
        state = {"event": threading.Event()}
        result = run_browser(browser, make_handler(job, files, images, frames, state), state, Path(temporary) / "profile", args.timeout)
        for index, name in enumerate(clips):
            missing = [i for i in range(result["frames"][name]) if not (frames / str(index) / f"{i:05d}.png").is_file()]
            if missing:
                raise PreviewError(f"{name}: {len(missing)} frames missing, first {missing[0]}")
        output.mkdir(parents=True)
        media = {}
        for index, name in enumerate(clips):
            stem = f"{index:02d}-" + (re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_.") or "clip")
            media[name] = encode(tool, frames / str(index), output, stem, args.fps, result["frames"][name], args.size, args.gif)
    report = {"schema": "lab.spine-preview/1", "source": source.name, "sourceSha256": hashlib.sha256(payload).hexdigest(),
              "spine": version, "fps": args.fps, "size": args.size, "view": result["view"], "frames": result["frames"], "media": media,
              "notVerified": ["playback in the Spine editor", "playback in the game", "a person's review at 1x"]}
    (output / "preview.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="new folder; never overwritten")
    art = parser.add_mutually_exclusive_group()
    art.add_argument("--images", type=Path, help="folder of separate PNG files")
    art.add_argument("--atlas", type=Path)
    parser.add_argument("--anim", action="append", help="clip name; repeat for several; default is all")
    parser.add_argument("--skin")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--size", type=int, nargs=2, default=[720, 720], metavar=("W", "H"), help="even numbers")
    parser.add_argument("--camera", type=float, nargs=4, metavar=("X", "Y", "W", "H"), help="world box to frame; default fits every frame")
    parser.add_argument("--background", type=color, default=color("24262e"), metavar="RRGGBB")
    parser.add_argument("--gif", action="store_true", help="also write a GIF at 1x")
    parser.add_argument("--runtime", type=Path, help="spine-webgl.js 4.2; default LAB_SPINE_RUNTIME")
    parser.add_argument("--browser", help="default T3LAB_BROWSER, then the usual install folders")
    parser.add_argument("--ffmpeg")
    parser.add_argument("--timeout", type=int, default=300, help="seconds to wait for the browser")
    args = parser.parse_args(argv)
    if any(n <= 0 or n % 2 for n in args.size) or args.fps <= 0:
        parser.error("size must be positive even numbers and fps positive")
    if args.camera and not (all(map(math.isfinite, args.camera)) and args.camera[2] > 0 and args.camera[3] > 0):
        parser.error("--camera needs finite X Y and a positive W H")
    try:
        report = preview(args)
    except (PreviewError, OSError, ValueError) as error:
        print(f"preview: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
