"""Regression checks for the bounded numeric authoring helpers (stdlib only)."""
from copy import deepcopy
import math
import unittest

from timelines import smooth_numeric, splice_at_key


def cubic(a, b, c, d, u):
    return (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * b + 3 * (1 - u) * u ** 2 * c + u ** 3 * d


def sample(rows, field, time, dimension=0, default=0):
    """Test-only absolute-time evaluator, independent of authoring tangents."""
    index = max(i for i, row in enumerate(rows) if row.get("time", 0) <= time)
    left = rows[index]
    if index + 1 == len(rows) or left.get("curve") == "stepped":
        return left.get(field, default)
    right = rows[index + 1]
    start, end = left.get("time", 0), right.get("time", 0)
    curve = left.get("curve")
    a, b = left.get(field, default), right.get(field, default)
    if curve is None:
        return a + (b - a) * (time - start) / (end - start)
    h = curve[4 * dimension:4 * dimension + 4]
    lo, hi = 0, 1
    for _ in range(70):
        mid = (lo + hi) / 2
        if cubic(start, h[0], h[2], end, mid) < time:
            lo = mid
        else:
            hi = mid
    return cubic(a, h[1], h[3], b, (lo + hi) / 2)


class SmoothNumericTests(unittest.TestCase):
    def test_handles_use_absolute_seconds_and_values(self):
        rows = smooth_numeric(("value",), [(2, 10), (5, 40)])
        self.assertEqual(rows[0]["curve"], [3, 10, 4, 40])
        self.assertAlmostEqual(sample(rows, "value", 3.5), 25)
        self.assertNotIn("curve", rows[-1])

    def test_multiple_fields_are_independent_and_in_field_order(self):
        rows = smooth_numeric(("x", "y"), [(1, 0, 10), (2, 2, 20), (3, 4, 10)])
        self.assertEqual(len(rows[0]["curve"]), 8)
        # x continues at harmonic slope2; y turns and has zero tangent.
        self.assertAlmostEqual(rows[0]["curve"][3], 2 - 2 / 3)
        self.assertEqual(rows[0]["curve"][7], 20)
        self.assertAlmostEqual(rows[1]["curve"][1], 2 + 2 / 3)
        self.assertEqual(rows[1]["curve"][5], 20)

    def test_hold_boundary_has_no_drift_or_incoming_overshoot(self):
        rows = smooth_numeric(("x", "y"), [(2, 1, 3), (3, 5, 9), (4, 5, 9), (5, 0, 2)],
                              hold_times=[3])
        self.assertEqual(rows[1]["curve"], "stepped")
        self.assertEqual(rows[0]["curve"][3], 5)
        self.assertEqual(rows[0]["curve"][7], 9)
        for time in [3, 3.1, 3.5, 3.999999]:
            self.assertEqual(sample(rows, "x", time), 5)
            self.assertEqual(sample(rows, "y", time, 1), 9)
        self.assertEqual(sample(rows, "x", 4), 5)
        self.assertLess(sample(rows, "x", 4.1), 5)

    def test_single_static_key_and_inputs_are_not_mutated(self):
        poses = [[0.17, 6]]
        saved = deepcopy(poses)
        result = smooth_numeric(["value"], poses)
        self.assertEqual(result, [{"time": 0.17, "value": 6}])
        result[0]["value"] = 90
        self.assertEqual(poses, saved)

    def test_rejects_invalid_pose_fields_numbers_and_order(self):
        cases = [([], [(0, 1)]), (("x", "x"), [(0, 1, 2)]),
                 (("time",), [(0, 1)]), (("x",), []),
                 (("x", "y"), [(0, 1)]), (("value",), [(0, math.nan)]),
                 (("value",), [(0, math.inf)]), (("value",), [(0, True)]),
                 (("value",), [(-1, 0)]), (("value",), [(1, 0), (1, 2)]),
                 (("value",), [(1, 0), (0, 2)]), (("value",), [(math.inf, 0)])]
        for fields, poses in cases:
            with self.subTest(fields=fields, poses=poses), self.assertRaises(ValueError):
                smooth_numeric(fields, poses)

    def test_rejects_nonfinite_derived_curve(self):
        with self.assertRaises(ValueError):
            smooth_numeric(("value",), [(0, -1e308), (1, 1e308)])

    def test_rejects_nonexistent_final_or_unequal_hold(self):
        for holds in [[0.5], [2], [0], [math.nan]]:
            with self.subTest(holds=holds), self.assertRaises(ValueError):
                smooth_numeric(("value",), [(0, 1), (1, 2), (2, 2)], hold_times=holds)
        with self.assertRaises(ValueError):
            smooth_numeric(("x", "y"), [(0, 1, 1), (1, 1, 2)], hold_times=[0])


class SpliceAtKeyTests(unittest.TestCase):
    def test_exact_incoming_curve_and_endpoint_preserved(self):
        old = [{"value": 4, "curve": [0.2, 8, 0.7, -3]},
               {"time": 1, "value": 9, "curve": [1.3, 10, 1.8, 0]},
               {"time": 2, "value": 0}]
        new = splice_at_key(old, ("value",), 1, [(1.4, 12), (1.8, 12), (3, 0)], hold_times=[1.4])
        self.assertEqual(new[0], old[0])
        self.assertEqual({k: v for k, v in new[1].items() if k != "curve"},
                         {"time": 1, "value": 9})
        self.assertNotEqual(new[1]["curve"], old[1]["curve"])
        self.assertEqual(new[2]["curve"], "stepped")
        for time in [0, 0.05, 0.4, 0.9, 0.99999, 1]:
            self.assertEqual(sample(old, "value", time), sample(new, "value", time))
        self.assertEqual(new[-1], {"time": 3, "value": 0})

    def test_sparse_native_endpoint_and_scale_default_are_preserved(self):
        old = [{"curve": [0.2, 1, 0.7, 1, 0.2, 1, 0.7, 1]}, {"time": 1}, {"time": 2}]
        new = splice_at_key(old, ("x", "y"), 1, [(1.5, 1.2, 0.8), (2, 1, 1)],
                            defaults={"x": 1, "y": 1})
        self.assertEqual(new[0], old[0])
        self.assertNotIn("x", new[1])
        self.assertNotIn("y", new[1])
        self.assertEqual(new[1]["time"], 1)
        self.assertEqual(new[1]["curve"][1], 1)
        self.assertEqual(new[1]["curve"][5], 1)
        self.assertAlmostEqual(sample(new, "x", 0.6, default=1), 1)

    def test_source_step_and_inputs_not_mutated(self):
        old = [{"curve": "stepped"}, {"time": 1, "value": 4}, {"time": 2, "value": 0}]
        poses, holds, defaults = [[2.4, 7], [2.7, 7], [3, 0]], [2.4], {"value": 0}
        saved = deepcopy((old, poses, holds, defaults))
        new = splice_at_key(old, ("value",), 1, poses, hold_times=holds, defaults=defaults)
        self.assertEqual((old, poses, holds, defaults), saved)
        new[0]["curve"] = "changed"
        new[2]["value"] = 999
        self.assertEqual((old, poses, holds, defaults), saved)
        self.assertEqual(sample(old, "value", 0.9), 0)

    def test_splice_at_implicit_zero_and_final_key(self):
        zero = splice_at_key([{}], ("value",), 0, [(1, 2)])[0]["curve"]
        for actual, expected in zip(zero, [1 / 3, 0, 2 / 3, 2]):
            self.assertAlmostEqual(actual, expected)
        new = splice_at_key([{}, {"time": 0.75}], ("value",), 0.75, [(1.25, 4)])
        self.assertEqual(new[0], {})
        self.assertEqual(new[1]["time"], 0.75)

    def test_crossed_time_handles_preserve_exact_incoming_trajectory(self):
        old = [{"value": 0, "curve": [0.8, 0, 0.2, 1]},
               {"time": 1, "value": 1}, {"time": 2, "value": 0}]
        saved = deepcopy(old)
        new = splice_at_key(old, ("value",), 1, [(1.5, 2), (2, 0)])
        self.assertEqual(new[0], old[0])
        self.assertEqual(old, saved)
        for time in [0, 0.1, 0.49, 0.5, 0.51, 0.9, 0.99999, 1]:
            self.assertEqual(sample(old, "value", time), sample(new, "value", time))
        # Crossed does not mean time reversal: x'(u)/3 >= 0 throughout.
        a, b = 0.8, 0.2
        for i in range(101):
            u = i / 100
            derivative = a * (1 - u) ** 2 + 2 * (b - a) * (1 - u) * u + (1 - b) * u ** 2
            self.assertGreaterEqual(derivative, 0)

    def test_short_crossed_scale_handles_are_accepted(self):
        # Regression for crossed time handles in a short scale segment.
        old = [{"x": 0.8, "y": 0.9,
                "curve": [0.01, 0.8, 0.008, 1.1, 0.01, 0.9, 0.008, 1.2]},
               {"time": 0.02, "x": 1.1, "y": 1.2}]
        new = splice_at_key(old, ("x", "y"), 0.02, [(0.05, 1, 1)],
                            defaults={"x": 1, "y": 1})
        self.assertEqual(new[0], old[0])
        for time in [0, 0.005, 0.01, 0.015, 0.01999, 0.02]:
            for dimension, field in enumerate(("x", "y")):
                self.assertEqual(sample(old, field, time, dimension, 1),
                                 sample(new, field, time, dimension, 1))

    def test_splice_preserves_incoming_but_not_velocity_continuity(self):
        old = [{"value": 0, "curve": [0.25, 0, 0.75, 0.5]},
               {"time": 1, "value": 1}]
        new = splice_at_key(old, ("value",), 1, [(2, 3)])
        self.assertEqual(new[0], old[0])
        incoming_velocity = (1 - old[0]["curve"][3]) / (1 - old[0]["curve"][2])
        outgoing = new[1]["curve"]
        outgoing_velocity = (outgoing[1] - 1) / (outgoing[0] - 1)
        self.assertEqual(incoming_velocity, 2)
        self.assertEqual(outgoing_velocity, 0)

    def test_rejects_missing_or_approximate_key_and_bad_tail(self):
        old = [{}, {"time": 0.7333}]
        for time, poses in [(0.7, [(1, 0)]), (0.733333333, [(1, 0)]),
                            (0.7333, []), (0.7333, [(0.7333, 0)]),
                            (0.7333, [(0.6, 0)]), (0.7333, [(1, 0, 2)]),
                            (math.nan, [(1, 0)])]:
            with self.subTest(time=time, poses=poses), self.assertRaises(ValueError):
                splice_at_key(old, ("value",), time, poses)

    def test_rejects_invalid_source_rows_defaults_and_handles(self):
        cases = [([], None), ([{}, None], None), ([{}, {"time": 0}], None),
                 ([{}, {"time": 1, "other": 2}], None),
                 ([{}, {"time": 1, "value": math.inf}], None),
                 ([{"curve": [0, 0, 0.5, math.nan]}, {"time": 1}], None),
                 ([{"curve": [0, 0, 2, 1]}, {"time": 1}], None),
                 ([{"curve": [-0.1, 0, 0.2, 1]}, {"time": 1}], None),
                 ([{"curve": [0, 0, 1]}, {"time": 1}], None),
                 ([{}, {"time": 1}], {"other": 0}),
                 ([{}, {"time": 1}], {"value": math.inf})]
        for rows, defaults in cases:
            with self.subTest(rows=rows, defaults=defaults), self.assertRaises(ValueError):
                splice_at_key(rows, ("value",), 1, [(2, 0)], defaults=defaults)


if __name__ == "__main__":
    unittest.main()
