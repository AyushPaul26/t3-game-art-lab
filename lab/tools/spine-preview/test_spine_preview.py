import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import preview  # noqa: E402

LANTERN = HERE.parents[2] / "examples/lantern"


def missing_tool():
    """What stops a real render on this machine, or None."""
    for find in (preview.find_runtime, preview.find_browser, preview.find_ffmpeg):
        try:
            find()
        except preview.PreviewError as error:
            return str(error)
    return None


def fake_png(path, width, height):
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", width, height))


class PreviewTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)

    def run_preview(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = preview.main([str(arg) for arg in args])
        return code, out.getvalue(), err.getvalue()

    def test_loose_images_become_an_atlas(self):
        (self.home / "arm").mkdir()
        fake_png(self.home / "arm/hand.png", 12, 34)
        self.assertEqual(preview.loose_atlas(self.home).splitlines(),
                         ["arm/hand.png", "size: 12, 34", "filter: Linear, Linear", "arm/hand", "bounds: 0, 0, 12, 34"])
        (self.home / "bad.png").write_bytes(b"no")
        with self.assertRaises(preview.PreviewError):
            preview.loose_atlas(self.home)

    def test_requests_stay_inside_the_image_folder(self):
        images = self.home / "images"
        images.mkdir()
        fake_png(images / "a.png", 1, 1)
        (self.home / "secret.txt").write_text("x", encoding="utf-8")
        self.assertEqual(preview.under(images, "a.png"), images / "a.png")
        for name in ("../secret.txt", "/etc/passwd", "C:/Windows/win.ini", "..\\secret.txt", ""):
            self.assertIsNone(preview.under(images, name), name)

    def test_missing_runtime_says_how_to_get_it(self):
        with mock.patch.dict(os.environ, {"LAB_SPINE_RUNTIME": ""}):
            code, _, err = self.run_preview(LANTERN / "lantern-v2.json", "--output", self.home / "out")
        self.assertEqual(code, 1)
        self.assertIn("LAB_SPINE_RUNTIME", err)
        self.assertFalse((self.home / "out").exists())

    def test_wrong_version_and_clip(self):
        path = self.home / "old.json"
        path.write_text(json.dumps({"skeleton": {"spine": "4.1.0"}, "animations": {"a": {}}}), encoding="utf-8")
        self.assertIn("4.1.0", self.run_preview(path, "--output", self.home / "out")[2])
        self.assertIn("gust", self.run_preview(LANTERN / "lantern-v2.json", "--anim", "walk", "--output", self.home / "out")[2])

    def test_real_render(self):
        missing = missing_tool()
        if missing:
            self.skipTest(missing)
        out = self.home / "out"
        code, _, err = self.run_preview(LANTERN / "lantern-v2.json", "--output", out, "--size", 240, 360, "--gif", "--timeout", 90)
        self.assertEqual(code, 0, err)
        report = json.loads((out / "preview.json").read_text(encoding="utf-8"))
        self.assertEqual(report["frames"], {"gust": 97})
        media = report["media"]["gust"]
        self.assertTrue(all((out / media[name]).stat().st_size for name in ("video", "sheet", "gif")))
        if shutil.which("ffprobe"):
            probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out / media["video"])],
                                   capture_output=True, text=True)
            self.assertAlmostEqual(float(probe.stdout), 97 / 30, delta=0.02)


if __name__ == "__main__":
    unittest.main()
