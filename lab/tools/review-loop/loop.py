"""Review loop for a Spine 4.2 clip: check, mark, change only what was marked, hand off.

  loop.py check   FILE.json --clip CLIP [--loop]          numeric checks before a person looks
  loop.py page    FILE.json --clip CLIP --preview FOLDER  review page: step to a frame, mark it, or approve
  loop.py brief   FILE.json MARKS.json                    what to change, with the bones and keys behind it
  loop.py compare BEFORE.json AFTER.json MARKS.json       prove that nothing outside the marks moved
  loop.py handoff FILE.json --clip CLIP --approval APPROVAL.json --images DIR --output NEW_FOLDER

Everything here uses the Python standard library. `page` needs the folder that
spine-preview writes. Input files are only read.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks  # noqa: E402
import layers  # noqa: E402
import pose  # noqa: E402

HERE = Path(__file__).resolve().parent
MARKS = "t3.review-marks/1"
MOVED = 0.05      # world units
TINT = 1 / 255
# Read by games but not by the sampler, so compared as plain data.
UNSAMPLED = ("events", "ik", "transform", "path", "physics")


class LoopError(ValueError):
    pass


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frame_text(frames) -> str:
    first, last = frames
    return f"frame {first}" if first == last else f"frames {first}-{last}"


def new_folder(path: Path) -> Path:
    if path.exists():
        raise LoopError(f"{path} already exists; choose a new folder")
    path.mkdir(parents=True)
    return path


def read_marks(path, source: Path, rig: pose.Rig, *, decision=None) -> dict:
    """Marks are only valid for the exact file the person looked at."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise LoopError(f"cannot read {path}: {error}") from None
    if not isinstance(data, dict) or data.get("schema") != MARKS:
        raise LoopError(f"{path} was not saved by the review page")
    if data.get("sourceSha256") != sha256(source):
        raise LoopError(f"{path} was made for another version of {source.name}; review this version again")
    if decision and data.get("decision") != decision:
        raise LoopError(f"{path} says {data.get('decision')!r}, not {decision!r}")
    last = len(rig.frames(data.get("clip"), data.get("fps", 30))) - 1
    for mark in data.get("marks") or []:
        first, end = mark["frames"]
        if not 0 <= first <= end <= last:
            raise LoopError(f"mark {mark['frames']} is outside the clip (0-{last})")
        if not mark.get("parts") or set(mark["parts"]) - set(rig.slot_index):
            raise LoopError(f"mark at {frame_text(mark['frames'])} names no part of this skeleton")
    return data


def report_checks(rig, args) -> list[dict]:
    overrides = []
    for item in args.role:
        pattern, _, role = item.partition("=")
        if role not in layers.ROLES:
            raise LoopError(f"--role needs PART=role, one of {', '.join(layers.ROLES)}: {item}")
        overrides.append((pattern, role))
    return checks.run(rig, args.clip, fps=args.fps, loop=args.loop, body=args.body, overrides=overrides)


def show_checks(findings, rig) -> None:
    for item in findings:
        print(f"{item['level'].upper():5} {item['kind']:<22} {frame_text(item['frames'])}, {', '.join(item['parts'])}: {item['message']}")
    if rig.limits:
        print("NOT CHECKED: " + ", ".join(rig.limits))
    errors = sum(item["level"] == "error" for item in findings)
    print(f"check: {errors} error(s), {len(findings) - errors} warning(s)")


def do_check(args) -> int:
    rig = pose.Rig(pose.load(args.source), args.skin)
    findings = report_checks(rig, args)
    if args.json:
        args.json.write_text(json.dumps({"source": args.source.name, "sourceSha256": sha256(args.source), "clip": args.clip,
                                         "findings": findings, "notChecked": rig.limits}, indent=1) + "\n", encoding="utf-8")
    show_checks(findings, rig)
    return 1 if findings else 0


def do_page(args) -> int:
    rig = pose.Rig(pose.load(args.source), args.skin)
    try:
        report = json.loads((args.preview / "preview.json").read_text(encoding="utf-8"))
        video = report["media"][args.clip]["video"]
    except (OSError, ValueError, KeyError) as error:
        raise LoopError(f"{args.preview} has no preview of {args.clip!r}: {error}") from None
    if report["sourceSha256"] != sha256(args.source):
        raise LoopError(f"{args.preview} shows another version of {args.source.name}; make the preview again")
    args.fps = report["fps"]
    findings = report_checks(rig, args)
    errors = [item for item in findings if item["level"] == "error"]
    if errors and not args.with_errors:
        show_checks(findings, rig)
        raise LoopError("fix the errors before asking a person to look, or pass --with-errors")
    frames = rig.frames(args.clip, report["fps"])
    parts = [slot["name"] for slot in rig.slots if any(frame[slot["name"]]["points"] for frame in frames)]
    boxes = [[[round(v, 1) for v in pose.bounds(frame[name]["points"])]
              if frame[name]["points"] and frame[name]["alpha"] >= checks.VISIBLE else None for name in parts] for frame in frames]
    data = {"schema": MARKS, "source": args.source.name, "sourceSha256": report["sourceSha256"], "clip": args.clip, "fps": report["fps"],
            "frames": len(frames), "size": report["size"], "view": report["view"], "video": video, "parts": parts, "boxes": boxes,
            "findings": findings, "lang": args.lang}
    # "</" would close the script element early.
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = (HERE / "review.html").read_text(encoding="utf-8").replace("/*DATA*/null", payload)
    out = args.preview / "review.html"
    out.write_text(page, encoding="utf-8")
    print(out)
    return 0


def keys_in(rig, clip, bone, frames, fps):
    out = {}
    for channel, keys in ((rig.clip(clip).get("bones") or {}).get(bone) or {}).items():
        inside = [round(float(key.get("time", 0)) * fps, 2) for key in keys]
        inside = [int(f) if f == int(f) else f for f in inside if frames[0] <= f <= frames[1]]
        if inside:
            out[channel] = inside
    return out


def do_brief(args) -> int:
    rig = pose.Rig(pose.load(args.source))
    data = read_marks(args.marks, args.source, rig)
    if not data["marks"]:
        print("Nothing is marked: this version was approved." if data["decision"] == "approved" else "Nothing is marked.")
        return 0
    print(f"# Edit brief: {data['source']}, clip {data['clip']}, {data['fps']} fps\n")
    for number, mark in enumerate(data["marks"], 1):
        print(f"## Mark {number}: {', '.join(mark['parts'])}, {frame_text(mark['frames'])}\n\n> {mark['note'] or '(no note)'}\n")
        others = [name for name in rig.slot_index if name not in mark["parts"]]
        for part in mark["parts"]:
            for bone in rig.drivers(part):
                keys = keys_in(rig, data["clip"], bone, mark["frames"], data["fps"])
                shared = [name for name in others if bone in rig.drivers(name)]
                if keys:
                    lines = "; ".join(f"{channel} keys at {', '.join(map(str, at))}" for channel, at in keys.items())
                    print(f"- `{bone}`: {lines}" + (f". Also moves {', '.join(shared)}: leave it alone." if shared else ""))
        print()
    print("Keep everything else exactly as it is, including the same parts outside the marked frames.\n"
          "Save the change as a new file, then run `compare`.")
    return 0


def differs(a, b) -> bool:
    if a["attachment"] != b["attachment"] or len(a["points"]) != len(b["points"]):
        return True
    if max(a["alpha"], b["alpha"]) < checks.VISIBLE:
        return False
    return checks.travel(a["points"], b["points"]) > MOVED or any(abs(x - y) > TINT for x, y in zip(a["color"], b["color"]))


def compare(before: pose.Rig, after: pose.Rig, data: dict) -> dict:
    """{'outside': [...], 'inside': {part: [ranges]}, 'untouched': [mark numbers]}"""
    outside, inside, untouched = [], {}, []
    for key in UNSAMPLED:
        if before.data.get(key) != after.data.get(key):
            outside.append(f"{key} data changed")
    gone = set(before.slot_index) ^ set(after.slot_index)
    if gone:
        outside.append(f"parts added or removed: {', '.join(sorted(gone))}")
    for name in sorted(set(after.clips) - set(before.clips)):
        outside.append(f"clip {name} was added")
    names = [name for name in before.slot_index if name not in gone]
    for clip, source in before.clips.items():
        if clip not in after.clips:
            outside.append(f"clip {clip} was removed")
            continue
        for key in UNSAMPLED:
            if source.get(key) != after.clips[clip].get(key):
                outside.append(f"clip {clip}: {key} keys changed")
        old, new = before.frames(clip, data["fps"]), after.frames(clip, data["fps"])
        if len(old) != len(new):
            outside.append(f"clip {clip}: length changed from {len(old) - 1} to {len(new) - 1} frames")
        marks = data["marks"] if clip == data["clip"] else []
        wrong: dict[str, set] = {}
        right: dict[str, set] = {}
        for number, (a, b) in enumerate(zip(old, new)):
            allowed = {part for mark in marks if mark["frames"][0] <= number <= mark["frames"][1] for part in mark["parts"]}
            for name in names:
                if differs(a[name], b[name]):
                    (right if name in allowed else wrong).setdefault(name, set()).add(number)
            order = [[n for n in sorted(names, key=lambda n: frame[n]["rank"]) if n not in allowed] for frame in (a, b)]
            if order[0] != order[1]:
                wrong.setdefault("draw order", set()).add(number)
            elif sorted(names, key=lambda n: a[n]["rank"]) != sorted(names, key=lambda n: b[n]["rank"]):
                for name in allowed:
                    right.setdefault(name, set()).add(number)
        for name, numbers in wrong.items():
            outside.append(f"clip {clip}: {name} changed at " + ", ".join(frame_text(run) for run in checks.runs(numbers)))
        if marks:
            inside = {name: checks.runs(numbers) for name, numbers in right.items()}
            untouched = [i for i, mark in enumerate(marks, 1)
                         if not any(mark["frames"][0] <= n <= mark["frames"][1] for part in mark["parts"] for n in right.get(part, ()))]
    return {"outside": outside, "inside": inside, "untouched": untouched}


def do_compare(args) -> int:
    before, after = pose.Rig(pose.load(args.before)), pose.Rig(pose.load(args.after))
    result = compare(before, after, read_marks(args.marks, args.before, before, decision="changes"))
    for name, ranges in result["inside"].items():
        print(f"CHANGED  {name}: " + ", ".join(frame_text(run) for run in ranges) + " (marked)")
    for line in result["outside"]:
        print("OUTSIDE  " + line)
    for number in result["untouched"]:
        print(f"MISSED   mark {number} did not change")
    limits = sorted(set(before.limits + after.limits))
    if limits:
        print("NOT COMPARED: motion from " + ", ".join(limits))
    good = not result["outside"] and not result["untouched"]
    print("compare: only the marked parts and frames changed" if good else "compare: does not match the marks")
    return 0 if good else 1


def do_handoff(args) -> int:
    rig = pose.Rig(pose.load(args.source))
    approval = read_marks(args.approval, args.source, rig, decision="approved")
    if approval["clip"] != args.clip:
        raise LoopError(f"the approval is for clip {approval['clip']!r}")
    args.fps = approval["fps"]
    findings = report_checks(rig, args)
    if any(item["level"] == "error" for item in findings):
        show_checks(findings, rig)
        raise LoopError("the file still has errors")
    images = sorted(path for path in args.images.rglob("*") if path.is_file())
    if not images:
        raise LoopError(f"no images in {args.images}")
    out = new_folder(args.output)
    rows = [(args.source, args.source.name)] + [(path, f"images/{path.relative_to(args.images).as_posix()}") for path in images]
    rows.append((args.approval, "approval.json"))
    if args.preview:
        rows += [(path, f"review/{path.name}") for path in sorted(args.preview.iterdir()) if path.suffix in (".mp4", ".gif")]
    for path, name in rows:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out / name)
    warnings = [f"- {item['kind']}, {frame_text(item['frames'])}, {', '.join(item['parts'])}: {item['message']}" for item in findings]
    text = [f"# Handoff: {args.source.stem}", "", f"Spine {rig.data['skeleton']['spine']}, clip `{args.clip}`, "
            f"{len(rig.frames(args.clip, args.fps)) - 1} frames at {args.fps} fps{', loops' if args.loop else ''}.", "",
            "## Checked", "", "- The approval file from the review page matches this exact JSON.", "- Mesh, draw order and motion checks: no errors."]
    text += ["", "Warnings still open at approval:", "", *warnings] if warnings else []
    text += ["", "## Not checked", "", "- Import and playback in the game engine", "- Mixing with other clips", "- Performance on a device"]
    text += [f"- {limit}" for limit in rig.limits]
    text += ["", "## Files", "", "| File | SHA-256 |", "| --- | --- |", *(f"| {name} | `{sha256(out / name)}` |" for _, name in rows), ""]
    (out / "HANDOFF.md").write_text("\n".join(text), encoding="utf-8", newline="\n")
    print(out / "HANDOFF.md")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    options = argparse.ArgumentParser(add_help=False)
    options.add_argument("source", type=Path)
    options.add_argument("--clip", required=True)
    options.add_argument("--loop", action="store_true", help="the clip repeats: also check the seam")
    options.add_argument("--body", action="append", default=[], metavar="PART", help="part that effects must stay behind; globs allowed")
    options.add_argument("--role", action="append", default=[], metavar="PART=ROLE", help=f"correct a guess: {', '.join(layers.ROLES)}")

    check = sub.add_parser("check", parents=[options])
    check.add_argument("--fps", type=int, default=30)
    check.add_argument("--skin")
    check.add_argument("--json", type=Path, help="also write the findings to this file")
    page = sub.add_parser("page", parents=[options])
    page.add_argument("--preview", type=Path, required=True, help="folder written by spine-preview")
    page.add_argument("--skin")
    page.add_argument("--lang", choices=("vi", "en"), default="vi")
    page.add_argument("--with-errors", action="store_true", help="make the page although a check failed")
    brief = sub.add_parser("brief")
    brief.add_argument("source", type=Path)
    brief.add_argument("marks", type=Path)
    versus = sub.add_parser("compare")
    versus.add_argument("before", type=Path)
    versus.add_argument("after", type=Path)
    versus.add_argument("marks", type=Path)
    handoff = sub.add_parser("handoff", parents=[options])
    handoff.add_argument("--approval", type=Path, required=True, help="saved with the Approve button")
    handoff.add_argument("--images", type=Path, required=True)
    handoff.add_argument("--preview", type=Path, help="also copy its videos")
    handoff.add_argument("--output", type=Path, required=True, help="new folder; never overwritten")
    args = parser.parse_args(argv)
    try:
        return globals()[f"do_{args.command}"](args)
    except (LoopError, pose.RigError, OSError, KeyError, TypeError) as error:
        print(f"loop: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
