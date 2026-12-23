from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study  # noqa: E402


def skeleton(**clip):
    return {"skeleton": {"spine": "4.2.43"}, "bones": [{"name": "root"}, {"name": "arm", "parent": "root"}],
            "slots": [{"name": "s", "bone": "arm"}], "physics": [{"name": "p", "bone": "arm"}],
            "skins": [{"name": "default", "attachments": {"s": {"a": {"type": "mesh"}, "b": {}}}}],
            "animations": {"hit": clip}}


POP = [{"value": 0}, {"time": 0.1, "value": 12, "curve": [0, 0, 1, 1]}, {"time": 0.2, "value": 10}, {"time": 1, "value": 10}]


class StudyTests(unittest.TestCase):
    def test_features(self):
        data = skeleton(bones={"arm": {"translatex": POP}}, drawOrder=[{"time": 0}],
                        attachments={"default": {"s": {"a": {"deform": [{"time": 0}]}}}})
        self.assertEqual(study.features(data), ["attachment:mesh", "attachment:region", "bone:translatex",
                                                "constraint:physics", "timeline:deform", "timeline:drawOrder"])

    def test_overshoot_hold_and_order(self):
        late = [{"time": 0.1}, {"time": 0.3, "x": 5}]
        clip = study.digest_clip({"bones": {"arm": {"rotate": POP}, "root": {"translate": late}}})
        track = clip["bones"]["arm"][0]
        self.assertEqual(track["overshoot"], 0.2)
        self.assertEqual(track["fastest"], [0.0, 3.0])
        self.assertEqual(track["holdFrames"], 24.0)
        self.assertEqual(track["settleFrame"], 6.0)
        self.assertFalse(track["closed"])
        self.assertEqual([row["bone"] for row in clip["order"]], ["arm", "root"])
        self.assertEqual(clip["durationFrames"], 30.0)

    def test_scale_defaults_to_one(self):
        rows = study.samples([{"time": 0}, {"time": 1, "x": 2}], "scale", ("x", "y"))
        self.assertEqual([row[1] for row in rows], [(1.0, 1.0), (2.0, 1.0)])

    def test_still_track_is_not_motion(self):
        self.assertEqual(study.digest_clip({"bones": {"arm": {"rotate": [{"value": 3}, {"time": 1, "value": 3}]}}})["movingBones"], 0)

    def test_stepped_key_starts_when_it_ends(self):
        rows = [{"value": 0, "curve": "stepped"}, {"time": 0.5, "value": 9}, {"time": 1, "value": 10}]
        self.assertEqual(study.digest_clip({"bones": {"arm": {"rotate": rows}}})["order"], [{"bone": "arm", "onsetFrame": 15.0}])

    def test_grid(self):
        clip = study.digest_clip({"bones": {"arm": {"rotate": [{"value": 0}, {"time": 0.0500, "value": 1}]}}})
        self.assertEqual(clip["onFrameGrid"], 0.5)

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            (base / "nhân vật.json").write_text(json.dumps(skeleton(bones={"arm": {"rotate": POP}})), encoding="utf-8")
            (base / "other.json").write_text("[1]", encoding="utf-8")
            (base / "broken.json").write_text("{", encoding="utf-8")
            tool = str(Path(study.__file__))
            out = subprocess.run([sys.executable, tool, "scan", folder], capture_output=True, check=True)
            self.assertEqual(json.loads(out.stdout)["files"], 1)
            out = subprocess.run([sys.executable, tool, "digest", str(base / "nhân vật.json")], capture_output=True, check=True)
            self.assertIn("hit", json.loads(out.stdout)["clips"])
            for bad in ([str(base / "other.json")], [str(base / "nhân vật.json"), "--anim", "không"]):
                self.assertEqual(subprocess.run([sys.executable, tool, "digest", *bad], capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
