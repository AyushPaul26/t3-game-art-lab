"""Pure helpers for numeric Spine 4.2 timelines; times are explicit seconds.

The numeric curve layout uses absolute times and values. This module adds the shape-preserving
pilot tangent policy and exact-key tail splicing without importing that domain.
"""
from copy import deepcopy
import math
from numbers import Real


def _number(value, label):
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    return value


def _fields(fields):
    if not isinstance(fields, (list, tuple)):
        raise ValueError("fields must be a sequence of distinct names")
    fields = tuple(fields)
    if (not fields or any(not isinstance(field, str) or not field for field in fields)
            or len(set(fields)) != len(fields) or set(fields) & {"time", "curve"}):
        raise ValueError("fields must be distinct numeric names, excluding time/curve")
    return fields


def _poses(poses, fields):
    result = []
    previous = -1
    for pose in poses:
        if not isinstance(pose, (list, tuple)) or len(pose) != len(fields) + 1:
            raise ValueError("pose must contain time and exactly one value per field")
        values = tuple(_number(value, "pose value") for value in pose)
        if values[0] < 0 or values[0] <= previous:
            raise ValueError("pose times must be nonnegative and strictly increase")
        previous = values[0]
        result.append(values)
    if not result:
        raise ValueError("poses cannot be empty")
    return result


def smooth_numeric(fields, poses, *, hold_times=()):
    """Build Spine keys from (seconds, *values) using harmonic tangents.

    fields may be ("value",), ("x", "y"), or another explicit numeric set.
    Handles are [absoluteTime1, absoluteValue1, absoluteTime2, absoluteValue2]
    repeated in field order. No rounding, time resampling, or angle wrapping.
    Each hold_time must exactly identify a nonfinal key whose values equal the
    next key. Its outgoing segment becomes stepped. Input data is not mutated.
    """
    fields = _fields(fields)
    poses = _poses(poses, fields)
    holds = set()
    indices = {pose[0]: index for index, pose in enumerate(poses)}
    for time in hold_times:
        _number(time, "hold time")
        index = indices.get(time)
        if index is None or index + 1 == len(poses):
            raise ValueError("hold time must identify a nonfinal pose")
        if poses[index][1:] != poses[index + 1][1:]:
            raise ValueError("hold segment must have equal values in every field")
        holds.add(time)
    rows = [dict(time=pose[0], **dict(zip(fields, pose[1:]))) for pose in poses]
    for dimension in range(len(fields)):
        slopes = []
        for left, right in zip(poses, poses[1:]):
            slope = (right[dimension + 1] - left[dimension + 1]) / (right[0] - left[0])
            slopes.append(_number(slope, "derived slope"))
        tangents = [0]
        for left, right in zip(slopes, slopes[1:]):
            if left == 0 or right == 0 or (left < 0) != (right < 0):
                tangents.append(0)
            else:
                # Equivalent harmonic mean without multiplying large slopes.
                small, large = sorted((abs(left), abs(right)))
                magnitude = small * (2 / (1 + small / large))
                tangents.append(math.copysign(magnitude, left))
        if len(poses) > 1:
            tangents.append(0)
        for index, (left, right) in enumerate(zip(poses, poses[1:])):
            third = (right[0] - left[0]) / 3
            handles = [left[0] + third,
                       left[dimension + 1] + tangents[index] * third,
                       right[0] - third,
                       right[dimension + 1] - tangents[index + 1] * third]
            for value in handles:
                _number(value, "derived handle")
            rows[index].setdefault("curve", []).extend(handles)
    for row in rows:
        if row["time"] in holds:
            row["curve"] = "stepped"
    return rows


def _numeric_rows(rows, fields, defaults):
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError("source timeline must be a nonempty sequence")
    times = []
    previous = -1
    for row in rows:
        if not isinstance(row, dict) or set(row) - {"time", "curve", *fields}:
            raise ValueError("source key has a field outside the numeric channel")
        time = _number(row.get("time", 0), "source time")
        if time < 0 or time <= previous:
            raise ValueError("source times must be nonnegative and strictly increase")
        times.append(time)
        previous = time
        for field in fields:
            _number(row.get(field, defaults[field]), "source value")
    for index, row in enumerate(rows):
        if "curve" not in row or row["curve"] == "stepped":
            continue
        curve = row["curve"]
        if not isinstance(curve, (list, tuple)) or len(curve) != 4 * len(fields):
            raise ValueError("source curve must have four handles per numeric field")
        for value in curve:
            _number(value, "source handle")
        if index + 1 < len(rows):
            end = times[index + 1]
            # Independent in-segment handles permit crossed cx1/cx2. They
            # still give a nondecreasing cubic time axis: after normalization
            # to [0,1], x'(u)/3 is affine in both handles. At their four corner
            # pairs it is u^2, (1-u)^2, 2u(1-u), or (1-2u)^2, all >= 0.
            if any(not times[index] <= curve[j + offset] <= end
                   for j in range(0, len(curve), 4) for offset in (0, 2)):
                raise ValueError("source absolute time handles must stay in their segment")


def splice_at_key(rows, fields, at_time, tail_poses, *, defaults=None, hold_times=()):
    """Replace only the outgoing tail at an exact existing native key time.

    tail_poses contains strictly later (seconds, *values) rows and excludes the
    splice key. Earlier keys/curves and the splice endpoint representation are
    copied exactly. Only that endpoint's outgoing curve is replaced, so the
    entire incoming trajectory is preserved, not just earlier sampled poses.
    The generated outgoing segment starts with zero velocity; an existing
    nonzero incoming velocity can jump at the splice. C1 continuity is not
    guaranteed. Callers must judge that transition in their motion context.
    Omitted source times mean0; omitted numeric fields mean0 unless defaults
    explicitly supplies another channel default, e.g. {"x":1, "y":1} for scale.
    No approximate time matching or insertion within a native Bezier segment.
    """
    fields = _fields(fields)
    _number(at_time, "splice time")
    defaults = {} if defaults is None else dict(defaults)
    if set(defaults) - set(fields):
        raise ValueError("defaults has a field outside the numeric channel")
    defaults = {field: _number(defaults.get(field, 0), "default value") for field in fields}
    _numeric_rows(rows, fields, defaults)
    index = next((i for i, row in enumerate(rows) if row.get("time", 0) == at_time), None)
    if index is None:
        raise ValueError("splice time must exactly match an existing key")
    tail_poses = _poses(tail_poses, fields)
    if tail_poses[0][0] <= at_time:
        raise ValueError("tail poses must be strictly later than the splice key")
    endpoint = rows[index]
    start = (at_time, *(endpoint.get(field, defaults[field]) for field in fields))
    tail = smooth_numeric(fields, [start, *tail_poses], hold_times=hold_times)
    preserved = deepcopy(endpoint)
    preserved["curve"] = deepcopy(tail[0]["curve"])
    return deepcopy(rows[:index]) + [preserved] + tail[1:]
