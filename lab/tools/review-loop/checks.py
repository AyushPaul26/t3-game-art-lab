"""Numeric checks that run before a person is asked to look: mesh, draw order, motion.

An `error` is wrong whatever the style. A `warn` is a place to look at: a fast
accent can trip `pop` and still be the intended hit. No check here judges whether
the motion is good.
"""
from __future__ import annotations

from statistics import median

import layers
import pose

VISIBLE = 0.02
POP_SHARE = 0.05   # of the part's own diagonal, moved in one frame
POP_RATIO = 3.0    # against the frames around it
SEAM_SHARE = 0.01
SHORT_ORDER = 2    # frames


def finding(level, kind, parts, frames, message):
    parts = [parts] if isinstance(parts, str) else list(parts)
    return {"level": level, "kind": kind, "parts": parts, "frames": list(frames), "message": message}


def runs(frames):
    """[3, 4, 5, 9] -> [(3, 5), (9, 9)]"""
    out = []
    for frame in sorted(frames):
        if out and frame == out[-1][1] + 1:
            out[-1][1] = frame
        else:
            out.append([frame, frame])
    return [tuple(run) for run in out]


def area(points, triangle):
    (ax, ay), (bx, by), (cx, cy) = (points[i] for i in triangle)
    return ((bx - ax) * (cy - ay) - (cx - ax) * (by - ay)) / 2


def diagonal(points):
    x0, y0, x1, y1 = pose.bounds(points)
    return max(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5, 1e-6)


def travel(a, b):
    return max((((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 for (x0, y0), (x1, y1) in zip(a, b)), default=0.0)


def mesh_structure(rig):
    out = []
    for (slot, name), vertices in rig.parsed.items():
        item = rig.attachments[slot][name]
        used = set()
        for triangle in pose.triangles(item):
            if len(triangle) != 3 or not all(0 <= i < len(vertices) for i in triangle):
                raise pose.RigError(f"{slot}/{name}: triangle {triangle} points outside the vertex list")
            used.update(triangle)
        loose = sorted(set(range(len(vertices))) - used)
        if loose:
            out.append(finding("warn", "mesh-unused-vertex", slot, (0, 0), f"{name}: vertices {loose[:8]} belong to no triangle"))
        wrong = [i for i, vertex in enumerate(vertices) if abs(sum(w for *_, w in vertex) - 1) > 0.01]
        if wrong:
            out.append(finding("error", "mesh-weight-sum", slot, (0, 0), f"{name}: weights do not add up to 1 at vertices {wrong[:8]}"))
    return out


def mesh_folds(rig, frames):
    """Triangles that turn over while the clip plays."""
    out = []
    base = {slot: entry for slot, entry in setup_frame(rig).items()}
    for slot in {slot for slot, _ in rig.parsed}:
        bad: dict[int, set] = {}
        for number, frame in enumerate(frames):
            entry = frame[slot]
            if (slot, entry["attachment"]) not in rig.parsed or entry["alpha"] < VISIBLE:
                continue
            rest = base[slot] if base[slot]["attachment"] == entry["attachment"] else None
            faces = pose.triangles(rig.attachments[slot][entry["attachment"]])
            now = [area(entry["points"], t) for t in faces]
            was = [area(rest["points"], t) for t in faces] if rest else [1.0] * len(faces)
            side = [a * b for a, b in zip(now, was)]
            # A part mirrored on purpose turns every triangle; a fold turns a few.
            sign = 1 if sum(1 if s > 0 else -1 for s in side) >= 0 else -1
            floor = sum(abs(a) for a in now) / max(len(now), 1) * 0.02
            for index, value in enumerate(side):
                if value * sign < 0 and abs(now[index]) > floor:
                    bad.setdefault(number, set()).add(index)
        for first, last in runs(bad):
            count = len(set().union(*(bad[f] for f in range(first, last + 1))))
            out.append(finding("error", "mesh-fold", slot, (first, last), f"{count} triangle(s) turn over, so the texture folds on itself"))
    return out


def setup_frame(rig):
    blank = pose.Rig({**rig.data, "animations": {"setup": {}}}, rig.skin)
    return blank.frame("setup", 0.0)


def draw_order(rig, clip, frames, body, overrides):
    out = []
    roles = layers.classify(rig, body, overrides)
    hits: dict[tuple, set] = {}
    for number, frame in enumerate(frames):
        # Hidden parts cannot cover anything.
        seen = {name: role for name, role in roles.items() if frame[name]["points"] and frame[name]["alpha"] >= VISIBLE}
        for effect, below in layers.covered(seen, {name: entry["rank"] for name, entry in frame.items()}).items():
            hits.setdefault((effect, tuple(below)), set()).add(number)
    for (effect, below), numbers in hits.items():
        for run in runs(numbers):
            out.append(finding("warn", "order-effect-over-body", effect, run,
                               f"looks like a {roles[effect]} effect by name but is drawn over {', '.join(below)}"))
    orders = [tuple(sorted(frame, key=lambda name: frame[name]["rank"])) for frame in frames]
    start = 0
    for number in range(1, len(orders) + 1):
        if number == len(orders) or orders[number] != orders[start]:
            length = number - start
            if 0 < start and number < len(orders) and length <= SHORT_ORDER and orders[start - 1] == orders[number]:
                moved = [n for n in frames[start] if frames[start][n]["rank"] != frames[start - 1][n]["rank"]]
                out.append(finding("warn", "order-flicker", moved, (start, number - 1), f"draw order changes for {length} frame(s) and returns"))
            start = number
    return out


def pops(rig, frames):
    """One-frame jumps, grouped when several parts jump together."""
    hits: dict[tuple, list] = {}
    for slot in rig.slot_index:
        steps = [None]
        for before, after in zip(frames, frames[1:]):
            a, b = before[slot], after[slot]
            same = a["attachment"] == b["attachment"] and a["points"] and min(a["alpha"], b["alpha"]) >= VISIBLE
            steps.append(travel(a["points"], b["points"]) if same else None)
        found = set()
        for number, step in enumerate(steps):
            if step is None or step <= POP_SHARE * diagonal(frames[number][slot]["points"]):
                continue
            near = [steps[i] for i in range(max(1, number - 4), min(len(steps), number + 5))
                    if abs(i - number) > 1 and steps[i] is not None]
            if near and step > POP_RATIO * max(median(near), 1e-6) and step > 1.5 * max(near):
                found.add(number)
        for run in runs(found):
            hits.setdefault(run, []).append(slot)
    return [finding("warn", "pop", slots, run, "moves much further in this frame than in the frames around it")
            for run, slots in sorted(hits.items())]


def seam(rig, frames):
    out, last = [], len(frames) - 1
    if last < 2:
        return out
    first, final = frames[0], frames[-1]
    for slot in rig.slot_index:
        a, b = first[slot], final[slot]
        if max(a["alpha"], b["alpha"]) < VISIBLE or not (a["points"] or b["points"]):
            continue
        if a["attachment"] != b["attachment"] or a["rank"] != b["rank"] or max(abs(x - y) for x, y in zip(a["color"], b["color"])) > 0.02:
            out.append(finding("error", "loop-seam", slot, (last, last), "image, color or draw order differs between the last and first frame"))
            continue
        size = diagonal(a["points"])
        gap = travel(a["points"], b["points"])
        if gap > SEAM_SHARE * size:
            out.append(finding("error", "loop-seam", slot, (last, last), f"last frame is {gap:.1f} units away from the first"))
            continue
        leaving = [(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(a["points"], frames[1][slot]["points"])]
        arriving = [(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(frames[-2][slot]["points"], b["points"])]
        change = travel(leaving, arriving)
        if change > 2 * SEAM_SHARE * size:
            out.append(finding("warn", "loop-speed", slot, (last, last), f"speed jumps by {change:.1f} units per frame across the loop"))
    return out


def run(rig, clip, *, fps=30, loop=False, body=(), overrides=(), frames=None) -> list[dict]:
    frames = rig.frames(clip, fps) if frames is None else frames
    out = mesh_structure(rig) + mesh_folds(rig, frames) + draw_order(rig, clip, frames, body, overrides) + pops(rig, frames)
    if loop:
        out += seam(rig, frames)
    return sorted(out, key=lambda item: ({"error": 0, "warn": 1}[item["level"]], item["frames"], item["kind"]))
