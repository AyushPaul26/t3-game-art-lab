"""Read the motion in Spine JSON exports: how a clip is timed, led and settled.

  study.py scan FOLDER            features used by every Spine JSON below FOLDER
  study.py digest FILE [--anim]   a compact description of each clip, for learning

Input is the light JSON export only; no .spine, PSD, atlas or image is needed.
Numbers describe the authored keys. Check evaluated curves, physics and meshes
in the receiving runtime.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

FPS = 30
BONE_CHANNELS = {"rotate": ("value",), "translate": ("x", "y"), "scale": ("x", "y"), "shear": ("x", "y"),
                 "translatex": ("value",), "translatey": ("value",), "scalex": ("value",), "scaley": ("value",),
                 "shearx": ("value",), "sheary": ("value",)}
NEUTRAL = {"scale": 1.0, "scalex": 1.0, "scaley": 1.0}


def load(path):
    """Return a Spine skeleton dict, or None for any other JSON."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        return None
    if isinstance(data, dict) and isinstance(data.get("bones"), list) and isinstance(data.get("skeleton"), dict):
        return data
    return None


def skins(data):
    value = data.get("skins") or []
    if isinstance(value, dict):  # Spine 3.7 and older
        value = [{"name": name, "attachments": slots} for name, slots in value.items()]
    return value


def features(data):
    """Which Spine features a file uses, so a tool can refuse or accept it knowingly."""
    found = set()
    for kind in ("ik", "transform", "path", "physics"):
        if data.get(kind):
            found.add("constraint:" + kind)
    for item in data.get("constraints") or []:  # Spine 4.3 layout
        found.add("constraint:" + str(item.get("type")))
    for skin in skins(data):
        for slot in (skin.get("attachments") or {}).values():
            for attachment in slot.values():
                found.add("attachment:" + attachment.get("type", "region"))
                if attachment.get("sequence"):
                    found.add("sequence")
    for clip in (data.get("animations") or {}).values():
        for timelines in (clip.get("bones") or {}).values():
            found.update("bone:" + name for name in timelines)
        for timelines in (clip.get("slots") or {}).values():
            found.update("slot:" + name for name in timelines)
        for key in ("drawOrder", "draworder", "events", "deform", "ik", "transform", "path", "physics"):
            if clip.get(key):
                found.add("timeline:" + key.replace("draworder", "drawOrder"))
        for skin in (clip.get("attachments") or {}).values():
            for slot in skin.values():
                for attachment in slot.values():
                    found.update("timeline:" + name for name in attachment)
    return sorted(found)


def key_times(value):
    """Every key time below a timeline container."""
    if isinstance(value, list):
        for key in value:
            if isinstance(key, dict):
                yield float(key.get("time", 0))
    elif isinstance(value, dict):
        for child in value.values():
            yield from key_times(child)


def samples(keys, channel, fields):
    """[(time, (values...), curve)] with Spine's omitted defaults filled in."""
    neutral = NEUTRAL.get(channel, 0.0)
    rows = []
    for key in keys:
        values = tuple(float(key.get(name, key.get("angle", neutral) if name == "value" and channel == "rotate" else neutral))
                       for name in fields)
        curve = key.get("curve")
        rows.append((float(key.get("time", 0)), values, "stepped" if curve == "stepped" else "bezier" if curve else "linear"))
    return rows


def distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def describe_track(rows, channel):
    """Onset, range, overshoot, holds and seam of one track."""
    travel = [distance(a[1], b[1]) for a, b in zip(rows, rows[1:])]
    total = sum(travel)
    if total <= 1e-6:
        return None
    # A stepped key changes when it ends, so a parked value is not early motion.
    onset = next(b[0] if a[2] == "stepped" else a[0] for a, b, step in zip(rows, rows[1:], travel) if step > 1e-6)
    settle = max(b[0] for b, step in zip(rows[1:], travel) if step > 1e-6)
    still = sum(b[0] - a[0] for a, b, step in zip(rows, rows[1:], travel) if step <= total * 0.005 or a[2] == "stepped")
    fastest = max(range(len(travel)), key=lambda i: travel[i] / max(rows[i + 1][0] - rows[i][0], 1e-6))
    overshoot = []
    for axis in range(len(rows[0][1])):
        line = [row[1][axis] for row in rows]
        final, low, high = line[-1], min(line), max(line)
        start = line[0]
        # Past the resting value, measured against the move that ends there.
        past = (high - final) if final > start else (final - low) if final < start else 0.0
        if past > 1e-6 and abs(final - start) > 1e-6:
            overshoot.append(round(past / abs(final - start), 3))
    return {"channel": channel, "keys": len(rows), "onsetFrame": round(onset * FPS, 2), "settleFrame": round(settle * FPS, 2),
            "travel": round(total, 2), "fastest": [round(rows[fastest][0] * FPS, 2), round(rows[fastest + 1][0] * FPS, 2)],
            "holdFrames": round(still * FPS, 2), "overshoot": max(overshoot, default=0),
            "curves": {name: sum(row[2] == name for row in rows) for name in ("bezier", "linear", "stepped")},
            "closed": distance(rows[0][1], rows[-1][1]) < 1e-3}


def digest_clip(clip, limit=12):
    times = list(key_times({k: v for k, v in clip.items()}))
    duration = max(times, default=0.0)
    on_grid = sum(abs(t * FPS - round(t * FPS)) < 0.02 for t in times)
    bones, ranked = {}, []
    for bone, timelines in (clip.get("bones") or {}).items():
        tracks = []
        for channel, fields in BONE_CHANNELS.items():
            if timelines.get(channel):
                track = describe_track(samples(timelines[channel], channel, fields), channel)
                if track:
                    tracks.append(track)
        if tracks:
            bones[bone] = tracks
            ranked.append((min(t["onsetFrame"] for t in tracks), -sum(t["keys"] for t in tracks), bone))
    # Frames where many tracks have a key are the beats the artist actually staged.
    count = {}
    for t in times:
        frame = round(t * FPS)
        count[frame] = count.get(frame, 0) + 1
    beats = sorted(sorted(count, key=lambda f: (-count[f], f))[:8])
    busiest = sorted(bones, key=lambda b: -sum(t["keys"] for t in bones[b]))[:limit]
    return {"durationFrames": round(duration * FPS, 2), "keys": len(times),
            "onFrameGrid": round(on_grid / len(times), 3) if times else None,
            "movingBones": len(bones), "beats": [{"frame": f, "keys": count[f]} for f in beats],
            "order": [{"bone": b, "onsetFrame": o} for o, _, b in sorted(ranked)[:limit]],
            "bones": {b: bones[b] for b in busiest},
            "other": {k: len(v) for k, v in clip.items() if k not in ("bones",) and v}}


def digest(data, only=None):
    clips = {name: clip for name, clip in (data.get("animations") or {}).items() if not only or name in only}
    return {"spine": data["skeleton"].get("spine"), "fpsAssumed": FPS, "bones": len(data["bones"]),
            "slots": len(data.get("slots") or []), "features": features(data),
            "clips": {name: digest_clip(clip) for name, clip in clips.items()},
            "notEvaluated": ["curve shape", "physics", "mesh deform", "draw order", "final look"]}


def scan(folder):
    rows = []
    for path in sorted(Path(folder).rglob("*.json")):
        data = load(path)
        if data:
            rows.append({"file": path.relative_to(folder).as_posix(), "bytes": path.stat().st_size,
                         "spine": data["skeleton"].get("spine"), "bones": len(data["bones"]),
                         "clips": len(data.get("animations") or {}), "features": features(data)})
    totals = {}
    for row in rows:
        for name in row["features"]:
            totals[name] = totals.get(name, 0) + 1
    return {"files": len(rows), "featureFiles": dict(sorted(totals.items(), key=lambda kv: -kv[1])), "rows": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("scan")
    a.add_argument("folder", type=Path)
    b = sub.add_parser("digest")
    b.add_argument("file", type=Path)
    b.add_argument("--anim", action="append", help="clip name; repeat for several")
    args = parser.parse_args(argv)
    if args.command == "scan":
        result = scan(args.folder)
    else:
        data = load(args.file)
        if data is None:
            parser.error("not a Spine JSON export: " + ascii(str(args.file)))
        missing = set(args.anim or ()) - set(data.get("animations") or {})
        if missing:
            parser.error("no such clip: " + ascii(sorted(missing)))
        result = digest(data, set(args.anim or ()))
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
