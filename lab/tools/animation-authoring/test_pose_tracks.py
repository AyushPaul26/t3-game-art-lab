"""Observable contract checks for explicit coherent pose-plan authoring."""
from copy import deepcopy
import math
import unittest

from pose_tracks import compile_pose_tracks
from timelines import smooth_numeric


def plan():
    return [
        {"id": "ready", "time": 0.2,
         "values": {"hip.translate": [0, 10], "hand.rotate": [350]}},
        {"id": "contact", "time": 0.7,
         "values": {"hip.translate": [4, 2], "hand.rotate": [10]}},
        {"id": "hold", "time": 1.1,
         "values": {"hip.translate": [4, 2], "hand.rotate": [10]}},
        {"id": "recover", "time": 2.3,
         "values": {"hip.translate": [-1, 10], "hand.rotate": [30]}},
    ]


CHANNELS = {"hip.translate": ["x", "y"], "hand.rotate": ["value"]}


def sample_blocking_or_linear(rows, field, time):
    left_index = max(i for i, row in enumerate(rows) if row["time"] <= time)
    left = rows[left_index]
    if left_index == len(rows) - 1 or left.get("curve") == "stepped":
        return left[field]
    right = rows[left_index + 1]
    return left[field] + ((right[field] - left[field]) *
                          (time - left["time"]) / (right["time"] - left["time"]))


class CompilePoseTracksTests(unittest.TestCase):
    def test_default_blocking_keeps_whole_pose_until_next_landmark(self):
        tracks = compile_pose_tracks(CHANNELS, plan())
        self.assertEqual(list(tracks), list(CHANNELS))
        for time in (0.2, 0.3, 0.699999):
            self.assertEqual(sample_blocking_or_linear(tracks["hip.translate"], "x", time), 0)
            self.assertEqual(sample_blocking_or_linear(tracks["hip.translate"], "y", time), 10)
            self.assertEqual(sample_blocking_or_linear(tracks["hand.rotate"], "value", time), 350)
        self.assertEqual(sample_blocking_or_linear(tracks["hip.translate"], "y", 0.7), 2)
        self.assertEqual(sample_blocking_or_linear(tracks["hand.rotate"], "value", 0.7), 10)
        for rows in tracks.values():
            self.assertEqual([row["time"] for row in rows], [0.2, 0.7, 1.1, 2.3])
            self.assertTrue(all(row["curve"] == "stepped" for row in rows[:-1]))
            self.assertNotIn("curve", rows[-1])

    def test_repeated_pose_retains_explicit_hold_landmark(self):
        for mode in ("stepped", "linear", "smooth"):
            with self.subTest(mode=mode):
                tracks = compile_pose_tracks(CHANNELS, plan(), interpolation=mode)
                self.assertEqual(len(tracks["hip.translate"]), 4)
                self.assertEqual(tracks["hip.translate"][1]["x"], 4)
                self.assertEqual(tracks["hip.translate"][2]["x"], 4)
                self.assertEqual(tracks["hip.translate"][2]["time"], 1.1)
        stepped = compile_pose_tracks(CHANNELS, plan())
        self.assertEqual(stepped["hip.translate"][1]["curve"], "stepped")
        for time in (0.7, 0.9, 1.09999):
            self.assertEqual(sample_blocking_or_linear(stepped["hip.translate"], "y", time), 2)

    def test_modes_change_only_curves_not_poses_or_timing(self):
        results = [compile_pose_tracks(CHANNELS, plan(), interpolation=mode)
                   for mode in ("stepped", "linear", "smooth")]
        without_curves = [{channel: [{k: v for k, v in row.items() if k != "curve"}
                                     for row in rows]
                           for channel, rows in result.items()} for result in results]
        self.assertEqual(without_curves[0], without_curves[1])
        self.assertEqual(without_curves[1], without_curves[2])
        linear = results[1]
        self.assertTrue(all("curve" not in row for rows in linear.values() for row in rows))
        self.assertAlmostEqual(sample_blocking_or_linear(linear["hip.translate"], "x", 0.45), 2)
        # Angles are literal values: no shortest-path wrapping is inferred.
        self.assertAlmostEqual(sample_blocking_or_linear(linear["hand.rotate"], "value", 0.45), 180)

    def test_smooth_reuses_current_numeric_policy_exactly(self):
        poses = plan()
        tracks = compile_pose_tracks(CHANNELS, poses, interpolation="smooth")
        for channel, fields in CHANNELS.items():
            expected = smooth_numeric(fields, [(pose["time"], *pose["values"][channel])
                                                for pose in poses])
            self.assertEqual(tracks[channel], expected)
        self.assertIsInstance(tracks["hip.translate"][1]["curve"], list)

    def test_explicit_field_order_and_opaque_channel_ids(self):
        poses = [{"id": "a", "time": 0, "values": {"custom": [7, 3]}},
                 {"id": "b", "time": 1, "values": {"custom": [8, 4]}}]
        self.assertEqual(compile_pose_tracks({"custom": ["y", "x"]}, poses)["custom"],
                         [{"time": 0, "y": 7, "x": 3, "curve": "stepped"},
                          {"time": 1, "y": 8, "x": 4}])

    def test_exact_locks_accept_subset_or_all_without_mutation(self):
        poses, channels = plan(), deepcopy(CHANNELS)
        locks = {"contact": 0.7, "recover": 2.3}
        saved = deepcopy((poses, channels, locks))
        tracks = compile_pose_tracks(channels, poses, interpolation="smooth", locked_times=locks)
        self.assertEqual((poses, channels, locks), saved)
        tracks["hip.translate"][0]["curve"][1] = 999
        tracks["hip.translate"][0]["x"] = 999
        self.assertEqual((poses, channels, locks), saved)
        all_locks = {pose["id"]: pose["time"] for pose in poses}
        self.assertEqual(compile_pose_tracks(channels, poses, locked_times=all_locks),
                         compile_pose_tracks(channels, poses))

    def test_lock_drift_and_unknown_id_are_errors_in_every_mode(self):
        for mode in ("stepped", "linear", "smooth"):
            for locks in ({"contact": 0.7000000000000001}, {"missing": 0.7},
                          {"contact": 0.2}, {"contact": True},
                          {"contact": math.nan}, {"contact": math.inf}, [],
                          {"": 0.7}, {True: 0.7}):
                with self.subTest(mode=mode, locks=locks), self.assertRaises(ValueError):
                    compile_pose_tracks(CHANNELS, plan(), interpolation=mode, locked_times=locks)

    def test_omitted_or_extra_channel_cannot_produce_partial_pose(self):
        for values in ({"hip.translate": [0, 0]},
                       {"hip.translate": [0, 0], "hand.rotate": [0], "extra": [0]},
                       None, [0, 0]):
            poses = plan()
            poses[2]["values"] = values
            saved = deepcopy(poses)
            with self.subTest(values=values), self.assertRaises(ValueError):
                compile_pose_tracks(CHANNELS, poses)
            self.assertEqual(poses, saved)

    def test_rejects_missing_duplicate_or_empty_pose_ids_and_bad_schema(self):
        for change in ({"id": "ready"}, {"id": ""}, {"id": "  "},
                       {"id": 2}, {"id": True}, {"extra": 1}):
            poses = plan()
            poses[1].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                compile_pose_tracks(CHANNELS, poses)
        for key in ("id", "time", "values"):
            poses = plan()
            del poses[1][key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                compile_pose_tracks(CHANNELS, poses)

    def test_rejects_invalid_times_and_order_instead_of_sorting(self):
        for time in (-1, 0.2, 0.1, True, False, math.nan, math.inf, -math.inf, "0.7"):
            poses = plan()
            poses[1]["time"] = time
            with self.subTest(time=time), self.assertRaises(ValueError):
                compile_pose_tracks(CHANNELS, poses)
        poses = plan()
        poses[0]["time"] = -0.01
        with self.assertRaises(ValueError):
            compile_pose_tracks(CHANNELS, poses)

    def test_rejects_invalid_value_count_type_or_nonfinite_numbers(self):
        for values in ([], [1], [1, 2, 3], {"x": 1, "y": 2}, "12",
                       [True, 2], [1, False], [math.nan, 2], [1, math.inf],
                       [1, -math.inf], ["1", 2], [None, 2]):
            poses = plan()
            poses[1]["values"]["hip.translate"] = values
            with self.subTest(values=values), self.assertRaises(ValueError):
                compile_pose_tracks(CHANNELS, poses)

    def test_rejects_invalid_channels_or_numeric_fields(self):
        for channels in ({}, [], None, {"": ["x"]}, {" ": ["x"]}, {1: ["x"]},
                         {"hip.translate": []}, {"hip.translate": "xy"},
                         {"hip.translate": ["x", "x"]}, {"hip.translate": ["time"]},
                         {"hip.translate": ["curve"]}, {"hip.translate": [""]},
                         {"hip.translate": [" "]}, {"hip.translate": [True]}):
            with self.subTest(channels=channels), self.assertRaises(ValueError):
                compile_pose_tracks(channels, plan())

    def test_requires_two_complete_poses_and_valid_mode(self):
        for poses in ([], plan()[:1], None, {}, [None, None]):
            with self.subTest(poses=poses), self.assertRaises(ValueError):
                compile_pose_tracks(CHANNELS, poses)
        for mode in ("auto", "Stepped", "", None, True, []):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                compile_pose_tracks(CHANNELS, plan(), interpolation=mode)

    def test_smooth_derived_nonfinite_values_still_fail(self):
        poses = [{"id": "a", "time": 0, "values": {"n": [-1e308]}},
                 {"id": "b", "time": 1, "values": {"n": [1e308]}}]
        # Finite endpoints are valid blocking data; smoothing cannot emit infinity.
        self.assertEqual(compile_pose_tracks({"n": ["value"]}, poses)["n"][0]["value"], -1e308)
        with self.assertRaises(ValueError):
            compile_pose_tracks({"n": ["value"]}, poses, interpolation="smooth")


if __name__ == "__main__":
    unittest.main()
