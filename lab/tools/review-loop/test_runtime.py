"""Compare the sampler with the official Spine runtime. Skipped when Node or the runtime is missing."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pose  # noqa: E402
from sample_rig import skeleton  # noqa: E402

RUNTIME = os.environ.get("LAB_SPINE_RUNTIME", "")


@unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
@unittest.skipUnless(Path(RUNTIME).is_file() if RUNTIME else False, "LAB_SPINE_RUNTIME does not point to spine-webgl.js")
class RuntimeTests(unittest.TestCase):
    def check(self, path, clip):
        done = subprocess.run(["node", str(HERE / "runtime_pose.cjs"), RUNTIME, str(path), clip, "30"],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        expected, frames = json.loads(done.stdout), pose.Rig(pose.load(path)).frames(clip)
        self.assertEqual(len(expected), len(frames))
        for number, (want, got) in enumerate(zip(expected, frames)):
            for name, slot in want.items():
                with self.subTest(frame=number, slot=name):
                    self.assertEqual(slot["rank"], got[name]["rank"])
                    wanted = list(zip(slot["points"][::2], slot["points"][1::2]))
                    self.assertEqual(len(wanted), len(got[name]["points"]))
                    # The runtimes start a region at another corner, so compare its corners in any order.
                    for x, y in wanted:
                        self.assertLess(min(abs(x - a) + abs(y - b) for a, b in got[name]["points"]), 0.01)
                    for a, b in zip(slot["color"], got[name]["color"]):
                        self.assertAlmostEqual(a, b, places=3)

    def test_synthetic_rig(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rig.json"
            path.write_text(json.dumps(skeleton()), encoding="utf-8")
            self.check(path, "wave")

    def test_lantern_sample(self):
        self.check(HERE.parents[2] / "examples/lantern/lantern-v1.json", "gust")


if __name__ == "__main__":
    unittest.main()
