"""Pose a Spine 4.2 JSON export at any time, with the standard library only.

This is a sampler for checks and comparisons, not a renderer. It evaluates bone,
slot, deform and draw order timelines and returns world vertices per slot.
Constraints (IK, transform, path, physics), linked meshes and the less common
inherit modes are not evaluated; `Rig.limits` lists what a file uses of those.
"""
from __future__ import annotations

from bisect import bisect_right
import json
import math
from pathlib import Path

INHERIT = {"normal", "onlyTranslation"}
BONE = {"rotate": (("value", 0.0),), "translate": (("x", 0.0), ("y", 0.0)), "scale": (("x", 1.0), ("y", 1.0)),
        "shear": (("x", 0.0), ("y", 0.0)), "translatex": (("value", 0.0),), "translatey": (("value", 0.0),),
        "scalex": (("value", 1.0),), "scaley": (("value", 1.0),), "shearx": (("value", 0.0),), "sheary": (("value", 0.0),)}
SETUP = {"rotation": 0.0, "x": 0.0, "y": 0.0, "scaleX": 1.0, "scaleY": 1.0, "shearX": 0.0, "shearY": 0.0}
TARGET = {"rotate": ("rotation",), "translate": ("x", "y"), "scale": ("scaleX", "scaleY"), "shear": ("shearX", "shearY"),
          "translatex": ("x",), "translatey": ("y",), "scalex": ("scaleX",), "scaley": ("scaleY",),
          "shearx": ("shearX",), "sheary": ("shearY",)}


class RigError(ValueError):
    """The file cannot be read as a Spine 4.2 JSON export."""


def load(path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError) as error:
        raise RigError(f"cannot read {path}: {error}") from None
    if not isinstance(data, dict) or not isinstance(data.get("skeleton"), dict) or not isinstance(data.get("bones"), list):
        raise RigError(f"{path} is not a Spine JSON export")
    version = str(data["skeleton"].get("spine", ""))
    if not version.startswith("4.2"):
        raise RigError(f"{path} was exported by Spine {version or 'unknown'}; these tools read 4.2")
    return data


def bezier(t0, v0, handles, t1, v1, time):
    """Value at `time`, using the same ten straight segments as the Spine runtimes."""
    cx1, cy1, cx2, cy2 = handles
    last_t, last_v = t0, v0
    for step in range(1, 11):
        if step == 10:
            t, v = t1, v1
        else:
            u = step / 10
            a, b, c, d = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
            t, v = a * t0 + b * cx1 + c * cx2 + d * t1, a * v0 + b * cy1 + c * cy2 + d * v1
        if time <= t:
            return v if t <= last_t else last_v + (v - last_v) * (time - last_t) / (t - last_t)
        last_t, last_v = t, v
    return v1


def track(keys, fields, time):
    """Values of a numeric timeline at `time`, or None before its first key."""
    index = bisect_right([float(key.get("time", 0)) for key in keys], time) - 1
    if index < 0:
        return None
    key = keys[index]
    now = [float(key.get(name, default)) for name, default in fields]
    curve = key.get("curve")
    if index + 1 == len(keys) or curve == "stepped":
        return now
    after = keys[index + 1]
    t0, t1 = float(key.get("time", 0)), float(after.get("time", 0))
    if t1 <= t0:
        return now
    out = []
    for position, (name, default) in enumerate(fields):
        v1 = float(after.get(name, default))
        if curve:
            handles = curve[position * 4:position * 4 + 4]
            if len(handles) != 4:
                raise RigError(f"curve at {t0:g}s needs {4 * len(fields)} numbers")
            out.append(bezier(t0, now[position], handles, t1, v1, time))
        else:
            out.append(now[position] + (v1 - now[position]) * (time - t0) / (t1 - t0))
    return out


def held(keys, time):
    """The last key at or before `time`, or None."""
    index = bisect_right([float(key.get("time", 0)) for key in keys], time) - 1
    return keys[index] if index >= 0 else None


def draw_order(count, offsets, index):
    """Setup slot indices, bottom to top, with one drawOrder key applied."""
    order, targets = [-1] * count, set()
    for item in offsets or ():
        if item.get("slot") not in index:
            raise RigError(f"drawOrder names an unknown slot {item.get('slot')!r}")
        slot = index[item["slot"]]
        target = slot + int(item.get("offset", 0))
        if not 0 <= target < count or target in targets or slot in order:
            raise RigError(f"drawOrder offset for {item['slot']} is invalid")
        targets.add(target)
        order[target] = slot
    placed = set(order)
    rest = iter(i for i in range(count) if i not in placed)
    return [next(rest) if slot < 0 else slot for slot in order]


def triangles(attachment):
    flat = attachment.get("triangles") or []
    return [tuple(flat[i:i + 3]) for i in range(0, len(flat) - 2, 3)]


def influences(attachment):
    """Per vertex: [(bone index or None, x, y, weight)]. None means the slot's own bone."""
    values, count = attachment.get("vertices") or [], len(attachment.get("uvs") or []) // 2
    if len(values) == count * 2:
        return [[(None, values[i], values[i + 1], 1.0)] for i in range(0, len(values), 2)]
    out, cursor = [], 0
    while cursor < len(values):
        size = int(values[cursor])
        chunk = values[cursor + 1:cursor + 1 + size * 4]
        if size < 1 or len(chunk) != size * 4:
            raise RigError("weighted mesh vertices are cut short")
        out.append([(int(chunk[i]), chunk[i + 1], chunk[i + 2], chunk[i + 3]) for i in range(0, len(chunk), 4)])
        cursor += 1 + size * 4
    if len(out) != count:
        raise RigError(f"mesh has {count} UVs but {len(out)} vertices")
    return out


class Rig:
    def __init__(self, data: dict, skin: str | None = None):
        self.data = data
        self.bones = data["bones"]
        self.slots = data.get("slots") or []
        self.bone_index = {bone["name"]: i for i, bone in enumerate(self.bones)}
        self.slot_index = {slot["name"]: i for i, slot in enumerate(self.slots)}
        self.clips = data.get("animations") or {}
        self.skin = skin
        self.attachments: dict[str, dict] = {}
        for entry in data.get("skins") or []:
            if entry.get("name") in ("default", skin):
                for slot, items in (entry.get("attachments") or {}).items():
                    self.attachments.setdefault(slot, {}).update(items)
        self.parsed = {(slot, name): influences(item) for slot, items in self.attachments.items()
                       for name, item in items.items() if item.get("type") == "mesh"}
        self.limits = self._limits()

    def _limits(self):
        found = [f"{kind} constraint" for kind in ("ik", "transform", "path", "physics") if self.data.get(kind)]
        found += sorted({f"inherit {mode}" for bone in self.bones
                         for mode in [bone.get("inherit", bone.get("transform", "normal"))] if mode not in INHERIT})
        found += sorted({f"{item.get('type')} attachment" for items in self.attachments.values() for item in items.values()
                         if item.get("type", "region") not in ("region", "mesh", "clipping", "point", "boundingbox")})
        found += sorted({f"{name} timeline" for clip in self.clips.values() for lines in (clip.get("bones") or {}).values()
                         for name in lines if name not in BONE})
        return found

    def clip(self, name):
        if name not in self.clips:
            raise RigError(f"no clip {name!r}; available: {', '.join(self.clips) or 'none'}")
        return self.clips[name]

    def duration(self, name):
        def times(value):
            if isinstance(value, dict):
                for child in value.values():
                    yield from times(child)
            elif isinstance(value, list):
                yield from (float(key.get("time", 0)) for key in value if isinstance(key, dict))
        return max(times(self.clip(name)), default=0.0)

    def world(self, clip, time):
        """[(a, b, c, d, x, y)] for every bone."""
        out = []
        lines = clip.get("bones") or {}
        for bone in self.bones:
            pose = {key: float(bone.get(key, default)) for key, default in SETUP.items()}
            for channel, keys in (lines.get(bone["name"]) or {}).items():
                if channel not in BONE or not keys:
                    continue
                values = track(keys, BONE[channel], time)
                if values is None:
                    continue
                for target, value in zip(TARGET[channel], values):
                    pose[target] = pose[target] * value if channel.startswith("scale") else pose[target] + value
            rx = math.radians(pose["rotation"] + pose["shearX"])
            ry = math.radians(pose["rotation"] + 90 + pose["shearY"])
            a, c = math.cos(rx) * pose["scaleX"], math.sin(rx) * pose["scaleX"]
            b, d = math.cos(ry) * pose["scaleY"], math.sin(ry) * pose["scaleY"]
            if "parent" not in bone:
                out.append((a, b, c, d, pose["x"], pose["y"]))
                continue
            pa, pb, pc, pd, px, py = out[self.bone_index[bone["parent"]]]
            x, y = pa * pose["x"] + pb * pose["y"] + px, pc * pose["x"] + pd * pose["y"] + py
            if bone.get("inherit", bone.get("transform", "normal")) == "onlyTranslation":
                out.append((a, b, c, d, x, y))
            else:
                out.append((pa * a + pb * c, pa * b + pb * d, pc * a + pd * c, pc * b + pd * d, x, y))
        return out

    def order(self, clip, time):
        key = held(clip.get("drawOrder") or [], time)
        return draw_order(len(self.slots), key.get("offsets") if key else None, self.slot_index)

    def _deform(self, clip, slot, name, time):
        for skin in ("default", self.skin):
            keys = (((clip.get("attachments") or {}).get(skin) or {}).get(slot) or {}).get(name, {}).get("deform")
            if keys:
                break
        else:
            return None
        index = bisect_right([float(key.get("time", 0)) for key in keys], time) - 1
        if index < 0:
            return None
        mix, curve = 0.0, keys[index].get("curve")
        if index + 1 < len(keys) and curve != "stepped":
            t0, t1 = float(keys[index].get("time", 0)), float(keys[index + 1].get("time", 0))
            mix = bezier(t0, 0.0, curve, t1, 1.0, time) if curve else (time - t0) / (t1 - t0)

        def value(key, at):
            offset = at - int(key.get("offset", 0))
            values = key.get("vertices") or []
            return values[offset] if 0 <= offset < len(values) else 0.0
        now, after = keys[index], keys[min(index + 1, len(keys) - 1)]
        return lambda at: value(now, at) * (1 - mix) + value(after, at) * mix

    def frame(self, clip_name, time):
        """{slot: {attachment, points, alpha, color, rank}} for visible geometry at `time`."""
        clip = self.clip(clip_name)
        world = self.world(clip, time)
        rank = {slot: position for position, slot in enumerate(self.order(clip, time))}
        out = {}
        for number, slot in enumerate(self.slots):
            name = slot["name"]
            lines = (clip.get("slots") or {}).get(name) or {}
            key = held(lines.get("attachment") or [], time)
            shown = key.get("name") if key else slot.get("attachment")
            item = self.attachments.get(name, {}).get(shown) if shown else None
            color = slot_color(slot, lines, time)
            entry = {"attachment": shown, "color": color, "alpha": color[3], "rank": rank[number], "points": []}
            if item is not None:
                entry["points"] = self._points(clip, name, shown, item, world, slot["bone"], time)
            out[name] = entry
        return out

    def _points(self, clip, slot, name, item, world, bone, time):
        own = world[self.bone_index[bone]]

        def place(matrix, x, y):
            a, b, c, d, wx, wy = matrix
            return a * x + b * y + wx, c * x + d * y + wy
        kind = item.get("type", "region")
        if kind == "region":
            angle = math.radians(float(item.get("rotation", 0)))
            cos, sin = math.cos(angle), math.sin(angle)
            w = float(item.get("width", 0)) / 2 * float(item.get("scaleX", 1))
            h = float(item.get("height", 0)) / 2 * float(item.get("scaleY", 1))
            ox, oy = float(item.get("x", 0)), float(item.get("y", 0))
            return [place(own, ox + x * cos - y * sin, oy + x * sin + y * cos)
                    for x, y in ((-w, -h), (-w, h), (w, h), (w, -h))]
        if kind != "mesh":
            return []
        deform = self._deform(clip, slot, name, time)
        points, cursor = [], 0
        for vertex in self.parsed[slot, name]:
            px = py = 0.0
            for index, x, y, weight in vertex:
                if deform:
                    x, y = x + deform(cursor), y + deform(cursor + 1)
                cursor += 2
                wx, wy = place(own if index is None else world[index], x, y)
                px, py = px + wx * weight, py + wy * weight
            points.append((px, py))
        return points

    def frames(self, clip_name, fps=30):
        """Every frame of a clip, first and last included."""
        count = round(self.duration(clip_name) * fps) + 1
        # Exports round key times to four decimals, so frame 20 may be keyed at 0.6667 s.
        return [self.frame(clip_name, i / fps + 1e-4) for i in range(count)]

    def drivers(self, slot):
        """Names of the bones that move a slot, ancestors included, root first."""
        used = {self.bone_index[self.slots[self.slot_index[slot]]["bone"]]}
        for (owner, _), vertices in self.parsed.items():
            if owner == slot:
                used.update(index for vertex in vertices for index, *_ in vertex if index is not None)
        for index in list(used):
            parent = self.bones[index].get("parent")
            while parent is not None:
                used.add(self.bone_index[parent])
                parent = self.bones[self.bone_index[parent]].get("parent")
        return [self.bones[i]["name"] for i in sorted(used)]


def slot_color(slot, lines, time):
    text = slot.get("color", "ffffffff")
    color = [int(text[i:i + 2], 16) / 255 for i in range(0, 8, 2)]
    for channel, size in (("rgba", 4), ("rgb", 3)):
        keys = lines.get(channel)
        if keys:
            rows = [{**key, **{str(i): int(key.get("color", "ffffffff")[i * 2:i * 2 + 2], 16) / 255 for i in range(size)}} for key in keys]
            values = track(rows, tuple((str(i), 1.0) for i in range(size)), time)
            if values:
                color[:size] = values
    if lines.get("alpha"):
        values = track(lines["alpha"], (("value", 1.0),), time)
        if values:
            color[3] = values[0]
    return color


def bounds(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)
