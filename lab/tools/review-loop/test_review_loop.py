import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checks  # noqa: E402
import layers  # noqa: E402
import loop  # noqa: E402
import pose  # noqa: E402
from sample_rig import skeleton  # noqa: E402

LANTERN = HERE.parents[2] / "examples/lantern"


def kinds(data, **options):
    return {item["kind"] for item in checks.run(pose.Rig(data), "wave", **options)}


class PoseTests(unittest.TestCase):
    def test_world_position_of_a_child_bone(self):
        data = skeleton()
        data["bones"] = [{"name": "root"}, {"name": "arm", "parent": "root", "rotation": 90, "x": 10}, {"name": "hand", "parent": "arm", "x": 100}]
        data.update(slots=[], skins=[], animations={"wave": {}})
        x, y = pose.Rig(data).world({}, 0)[2][4:]
        self.assertAlmostEqual(x, 10)
        self.assertAlmostEqual(y, 100)

    def test_interpolation(self):
        keys = [{"value": 0}, {"time": 1, "value": 10, "curve": "stepped"}, {"time": 2, "value": 20}]
        at = lambda time: pose.track(keys, (("value", 0.0),), time)  # noqa: E731
        self.assertEqual([at(0.5), at(1.5), at(2), at(9)], [[5], [10], [20], [20]])
        self.assertIsNone(pose.track([{"time": 1}], (("value", 0.0),), 0.5))
        self.assertAlmostEqual(pose.bezier(0, 0, [1 / 3, 1 / 3, 2 / 3, 2 / 3], 1, 1, 0.37), 0.37)

    def test_draw_order_keeps_the_other_slots_in_sequence(self):
        index = {"a": 0, "b": 1, "c": 2, "d": 3}
        self.assertEqual(pose.draw_order(4, [{"slot": "a", "offset": 2}], index), [1, 2, 0, 3])
        self.assertEqual(pose.draw_order(4, None, index), [0, 1, 2, 3])
        with self.assertRaises(pose.RigError):
            pose.draw_order(4, [{"slot": "a", "offset": 9}], index)

    def test_other_versions_and_unread_features(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "old.json"
            path.write_text(json.dumps({"skeleton": {"spine": "3.8.99"}, "bones": []}), encoding="utf-8")
            with self.assertRaisesRegex(pose.RigError, "3.8.99"):
                pose.load(path)
        data = skeleton()
        data["ik"] = [{"name": "reach"}]
        self.assertIn("ik constraint", pose.Rig(data).limits)


class CheckTests(unittest.TestCase):
    def test_clean_clip_has_no_findings(self):
        self.assertEqual(kinds(skeleton()), set())

    def test_weight_sum_and_unused_vertex(self):
        data = skeleton()
        mesh = data["skins"][0]["attachments"]["body"]["body"]
        mesh["vertices"][4] = 0.7
        mesh["uvs"] += [0.5, 0.5]
        mesh["vertices"] += [1, 1, 50, 0, 1]
        self.assertEqual(kinds(data), {"mesh-weight-sum", "mesh-unused-vertex"})

    def test_fold(self):
        data = skeleton()
        deform = data["animations"]["wave"]["attachments"]["default"]["body"]["body"]["deform"]
        deform[1]["vertices"] = [0, 90, 0, 90]
        self.assertIn("mesh-fold", kinds(data))

    def test_mirroring_a_whole_part_is_not_a_fold(self):
        data = skeleton()
        data["bones"][1]["scaleX"] = 1
        data["animations"]["wave"]["bones"]["arm"] = {"scale": [{"x": -1}]}
        self.assertNotIn("mesh-fold", kinds(data))

    def test_effect_over_body_uses_names_and_can_be_corrected(self):
        data = skeleton()
        data["animations"]["wave"]["drawOrder"] = [{"time": 0.5, "offsets": [{"slot": "glow", "offset": 1}]}]
        found = checks.run(pose.Rig(data), "wave")
        self.assertEqual([(f["kind"], f["parts"], f["frames"]) for f in found], [("order-effect-over-body", ["glow"], [15, 30])])
        self.assertEqual(kinds(data, overrides=[("glow", "surface")]), set())
        self.assertEqual(layers.guess(["rim_glow"]), "surface")

    def test_order_flicker(self):
        data = skeleton()
        data["animations"]["wave"]["drawOrder"] = [{"time": 0.5, "offsets": [{"slot": "tag", "offset": -1}]}, {"time": 0.5333}]
        self.assertEqual(kinds(data), {"order-flicker"})

    def test_pop(self):
        data = skeleton()
        data["animations"]["wave"]["bones"]["hand"]["rotate"] = [{"time": 0.6667}, {"time": 0.7, "value": 60}, {"time": 0.7333}]
        self.assertIn("pop", kinds(data))

    def test_loop_seam_and_speed(self):
        data = skeleton()
        arm = data["animations"]["wave"]["bones"]["arm"]
        data["animations"]["wave"]["slots"] = {}
        arm["rotate"] = [{}, {"time": 1, "value": 30}]
        self.assertIn("loop-seam", kinds(data, loop=True))
        self.assertNotIn("loop-seam", kinds(data))
        arm["rotate"] = [{}, {"time": 0.5, "value": 60}, {"time": 1}]
        self.assertIn("loop-speed", kinds(data, loop=True))


class CompareTests(unittest.TestCase):
    marks = {"clip": "wave", "fps": 30, "marks": [{"frames": [15, 30], "parts": ["tag"], "note": ""}]}

    def compare(self, change, marks=None):
        before, after = skeleton(), skeleton()
        change(after["animations"]["wave"], after)
        return loop.compare(pose.Rig(before), pose.Rig(after), marks or self.marks)

    @staticmethod
    def turn_tag(clip, _):
        clip["bones"]["tag"] = {"rotate": [{"time": 0.5}, {"time": 0.7, "value": 30}, {"time": 1}]}

    def test_marked_change_passes(self):
        result = self.compare(self.turn_tag)
        self.assertEqual((result["outside"], result["untouched"]), ([], []))
        self.assertEqual(result["inside"], {"tag": [(16, 29)]})

    def test_change_before_the_mark_is_reported(self):
        def early(clip, data):
            clip["bones"]["tag"] = {"rotate": [{"time": 0.2}, {"time": 0.7, "value": 30}, {"time": 1}]}
        self.assertEqual(self.compare(early)["outside"], ["clip wave: tag changed at frames 7-14"])

    def test_other_part_and_missing_change_are_reported(self):
        def other(clip, data):
            data["slots"][1]["color"] = "ff0000ff"
        result = self.compare(other)
        self.assertEqual(result["outside"], ["clip wave: body changed at frames 0-30"])
        self.assertEqual(result["untouched"], [1])

    def test_data_the_sampler_does_not_read_is_compared(self):
        def event(clip, data):
            self.turn_tag(clip, data)
            clip["events"] = [{"time": 0.5, "name": "hit"}]
        self.assertEqual(self.compare(event)["outside"], ["clip wave: events keys changed"])

    def test_length_and_other_clips(self):
        def longer(clip, data):
            self.turn_tag(clip, data)
            clip["bones"]["tag"]["rotate"].append({"time": 2})
            data["animations"]["idle"] = {}
        self.assertEqual(self.compare(longer)["outside"], ["clip idle was added", "clip wave: length changed from 30 to 60 frames"])

    def test_moving_a_marked_part_in_the_order_is_allowed(self):
        def order(clip, data):
            clip["drawOrder"] = clip["drawOrder"][:1] + [{"time": 0.6667}, {"time": 0.8, "offsets": [{"slot": "tag", "offset": -2}]}]
        self.assertEqual(self.compare(order)["outside"], [])


class CommandTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)

    def run_loop(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = loop.main([str(arg) for arg in args])
        return code, out.getvalue(), err.getvalue()

    def saved(self, source, decision, marks=()):
        path = self.home / f"{decision}.json"
        path.write_text(json.dumps({"schema": loop.MARKS, "source": source.name, "sourceSha256": loop.sha256(source), "clip": "gust",
                                    "fps": 30, "decision": decision, "marks": list(marks)}), encoding="utf-8")
        return path

    def test_lantern_versions(self):
        code, out, _ = self.run_loop("check", LANTERN / "lantern-v1.json", "--clip", "gust", "--loop")
        self.assertEqual(code, 1)
        for kind in ("mesh-fold", "loop-seam", "order-effect-over-body", "pop"):
            self.assertIn(kind, out)
        self.assertIn("2 error(s), 2 warning(s)", out)
        for name in ("lantern-v2.json", "lantern-v3.json"):
            self.assertEqual(self.run_loop("check", LANTERN / name, "--clip", "gust", "--loop")[0], 0, name)

    def test_lantern_brief_and_compare(self):
        v1, v2, v3 = (LANTERN / f"lantern-v{n}.json" for n in (1, 2, 3))
        marks = LANTERN / "lantern-v2-marks.json"
        code, out, _ = self.run_loop("brief", v2, marks)
        self.assertEqual(code, 0)
        self.assertIn("- `tassel-4`: rotate keys at 34, 43, 65, 79, 91, 96\n", out)
        self.assertRegex(out, r"`swing`.*leave it alone")
        self.assertEqual(self.run_loop("compare", v2, v3, marks)[0], 0)
        self.assertEqual(self.run_loop("compare", v2, v1, marks)[0], 1)
        code, _, err = self.run_loop("compare", v3, v2, marks)
        self.assertEqual(code, 2)
        self.assertIn("another version", err)

    def preview(self, source):
        folder = self.home / "preview"
        folder.mkdir()
        (folder / "clip.mp4").write_bytes(b"video")
        (folder / "preview.json").write_text(json.dumps({
            "sourceSha256": loop.sha256(source), "fps": 30, "size": [480, 720], "view": [-330, -910, 660, 990],
            "media": {"gust": {"video": "clip.mp4"}}}), encoding="utf-8")
        return folder

    def test_page_embeds_the_clip(self):
        source = LANTERN / "lantern-v2.json"
        folder = self.preview(source)
        code, _, err = self.run_loop("page", source, "--clip", "gust", "--loop", "--preview", folder, "--lang", "en")
        self.assertEqual(code, 0, err)
        html = (folder / "review.html").read_text(encoding="utf-8")
        self.assertIn(loop.sha256(source), html)
        self.assertNotIn("/*DATA*/", html)

    def test_page_refuses_errors_and_old_previews(self):
        broken = LANTERN / "lantern-v1.json"
        folder = self.preview(broken)
        self.assertEqual(self.run_loop("page", broken, "--clip", "gust", "--loop", "--preview", folder)[0], 2)
        self.assertEqual(self.run_loop("page", broken, "--clip", "gust", "--loop", "--preview", folder, "--with-errors")[0], 0)
        code, _, err = self.run_loop("page", LANTERN / "lantern-v2.json", "--clip", "gust", "--preview", folder)
        self.assertEqual(code, 2)
        self.assertIn("another version", err)

    def test_handoff_needs_an_approval_of_this_file(self):
        source, images, out = LANTERN / "lantern-v3.json", LANTERN / "images", self.home / "out"
        base = ("handoff", source, "--clip", "gust", "--loop", "--images", images, "--output", out, "--approval")
        self.assertEqual(self.run_loop(*base, self.saved(source, "changes"))[0], 2)
        self.assertEqual(self.run_loop(*base, self.saved(LANTERN / "lantern-v2.json", "approved"))[0], 2)
        self.assertFalse(out.exists())
        code, _, err = self.run_loop(*base, self.saved(source, "approved"))
        self.assertEqual(code, 0, err)
        text = (out / "HANDOFF.md").read_text(encoding="utf-8")
        self.assertIn(loop.sha256(source), text)
        self.assertIn("Import and playback in the game engine", text)
        self.assertEqual(len(list((out / "images").iterdir())), 5)
        self.assertEqual(self.run_loop(*base, self.saved(source, "approved"))[0], 2)

    def test_commands_preserve_spaces_and_accents_in_paths(self):
        original = LANTERN / "lantern-v3.json"
        folder = self.home / "dự án đèn"
        folder.mkdir()
        source = folder / "đèn lồng 2.json"
        source.write_bytes(original.read_bytes())
        digest = loop.sha256(source)

        report = folder / "kết quả.json"
        code, _, err = self.run_loop("check", source, "--clip", "gust", "--loop", "--json", report)
        self.assertEqual(code, 0, err)
        result = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(result["source"], source.name)
        self.assertEqual(result["sourceSha256"], digest)
        self.assertEqual(result["findings"], [])

        preview = self.preview(source)
        named_preview = folder / "xem trước"
        preview.rename(named_preview)
        code, _, err = self.run_loop("page", source, "--clip", "gust", "--loop", "--preview", named_preview, "--lang", "en")
        self.assertEqual(code, 0, err)
        html = (named_preview / "review.html").read_text(encoding="utf-8")
        self.assertIn(json.dumps(source.name, ensure_ascii=False), html)
        self.assertIn(digest, html)

        out = folder / "bàn giao"
        approval = self.saved(source, "approved")
        code, _, err = self.run_loop("handoff", source, "--clip", "gust", "--loop",
                                     "--images", LANTERN / "images", "--output", out, "--approval", approval,
                                     "--preview", named_preview)
        self.assertEqual(code, 0, err)
        self.assertEqual((out / source.name).read_bytes(), original.read_bytes())
        self.assertEqual((out / "review" / "clip.mp4").read_bytes(), b"video")
        self.assertIn(f"| {source.name} | `{digest}` |", (out / "HANDOFF.md").read_text(encoding="utf-8"))
        self.assertEqual(source.read_bytes(), original.read_bytes())

    def test_marks_must_fit_the_clip(self):
        source = LANTERN / "lantern-v2.json"
        for mark in ({"frames": [90, 200], "parts": ["tassel"], "note": ""}, {"frames": [1, 2], "parts": ["door"], "note": ""}):
            self.assertEqual(self.run_loop("brief", source, self.saved(source, "changes", [mark]))[0], 2)

    def test_inputs_are_not_changed(self):
        data = skeleton()
        before = copy.deepcopy(data)
        checks.run(pose.Rig(data), "wave", loop=True)
        self.assertEqual(data, before)


if __name__ == "__main__":
    unittest.main()
