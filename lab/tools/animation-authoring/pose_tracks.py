"""Compile an explicit, coherent numeric pose plan into Spine-style tracks.

This is optional pose authoring, not a rig reader, retimer, choreographer or
runtime/contact validator. Channel IDs are opaque caller-owned labels.
"""
from collections.abc import Mapping

from timelines import _fields, _number, smooth_numeric


def _name(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a nonempty string")
    return value


def compile_pose_tracks(channels, poses, *, interpolation="stepped", locked_times=None):
    """Return {channel_id: [numeric keys]} for a selected coherent pose group.

    channels maps explicit IDs to ordered numeric field names, for example
    {"hip.translate": ["x", "y"], "hand.rotate": ["value"]}. Each pose is
    {"id": str, "time": seconds, "values": {channel_id: [field values]}}.
    At least two poses are required. IDs are unique, times finite, nonnegative
    and strictly increasing, and every pose supplies exactly all channels.
    Booleans are not numbers. time/curve cannot be numeric field names.

    stepped (default) marks every nonfinal outgoing segment, including repeated
    values. linear omits curves. smooth uses timelines.smooth_numeric
    without changing its policy. All modes retain identical key times/values.
    locked_times optionally maps existing pose IDs to exact seconds; a missing
    ID or any drift is an error, never an instruction to rescale or move a key.

    No channel inference, angle wrapping, existing-curve/event/attachment/
    physics processing, file I/O or input mutation is performed. Pose IDs are
    validation landmarks and are not emitted into the numeric tracks.
    """
    if not isinstance(interpolation, str) or interpolation not in ("stepped", "linear", "smooth"):
        raise ValueError("interpolation must be stepped, linear or smooth")
    if not isinstance(channels, Mapping) or not channels:
        raise ValueError("channels must be a nonempty mapping")
    selected = {}
    for channel, fields in channels.items():
        _name(channel, "channel ID")
        fields = _fields(fields)
        for field in fields:
            _name(field, "numeric field")
        selected[channel] = fields
    if not isinstance(poses, (list, tuple)) or len(poses) < 2:
        raise ValueError("poses must be a sequence of at least two complete poses")

    numeric = {channel: [] for channel in selected}
    times_by_id = {}
    previous = -1
    for pose in poses:
        if not isinstance(pose, Mapping) or set(pose) != {"id", "time", "values"}:
            raise ValueError("each pose must contain exactly id, time and values")
        pose_id = _name(pose["id"], "pose ID")
        if pose_id in times_by_id:
            raise ValueError("pose IDs must be unique")
        time = _number(pose["time"], "pose time")
        if time < 0 or time <= previous:
            raise ValueError("pose times must be nonnegative and strictly increase")
        previous = time
        times_by_id[pose_id] = time
        values = pose["values"]
        if not isinstance(values, Mapping) or set(values) != set(selected):
            raise ValueError("every pose must supply exactly all selected channels")
        for channel, fields in selected.items():
            row = values[channel]
            if not isinstance(row, (list, tuple)) or len(row) != len(fields):
                raise ValueError("channel values must match its ordered numeric fields")
            numeric[channel].append((time, *(_number(value, "pose value") for value in row)))

    if locked_times is not None:
        if not isinstance(locked_times, Mapping):
            raise ValueError("locked_times must map existing pose IDs to exact seconds")
        for pose_id, time in locked_times.items():
            _name(pose_id, "locked pose ID")
            _number(time, "locked time")
            if pose_id not in times_by_id or time != times_by_id[pose_id]:
                raise ValueError("locked time must exactly match an existing pose ID and time")

    tracks = {}
    for channel, fields in selected.items():
        rows = numeric[channel]
        if interpolation == "smooth":
            tracks[channel] = smooth_numeric(fields, rows)
        else:
            keys = [dict(time=row[0], **dict(zip(fields, row[1:]))) for row in rows]
            if interpolation == "stepped":
                for key in keys[:-1]:
                    key["curve"] = "stepped"
            tracks[channel] = keys
    return tracks
