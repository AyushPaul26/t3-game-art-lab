"""Guess what each slot is for, then find background effects drawn over the body.

Names are hints. Pass body slots or role overrides when a guess is wrong.
"""
from __future__ import annotations

from fnmatch import fnmatchcase
import re

WORDS = {
    "particle": {"particle", "particles", "spark", "sparks", "splash", "drop", "drops", "droplet", "droplets",
                 "splatter", "debris", "bubble", "bubbles", "spray", "shard", "shards", "chip", "chips"},
    "surface": {"sheen", "shine", "glint", "gloss", "highlight", "rim", "specular", "sparkle", "twinkle", "flash"},
    "back": {"ring", "rings", "shockwave", "wave", "waves", "ripple", "ripples", "glow", "halo", "aura", "ray", "rays",
             "smoke", "mist", "fog", "haze", "steam", "bg", "backdrop", "shadow"},
    "body": {"body", "torso", "main", "base", "character", "symbol", "icon", "object"},
}
ROLES = ("back", "surface", "particle", "body", "ignore", "art")
SPLIT = re.compile(r"[^0-9a-zA-Z]+|(?<=[a-z])(?=[A-Z])|(?<=[A-Za-z])(?=[0-9])|(?<=[0-9])(?=[A-Za-z])")


def guess(names) -> str:
    found = {word.lower() for name in names for word in SPLIT.split(name or "") if word}
    return next((role for role, words in WORDS.items() if found & words), "art")


def classify(rig, body=(), overrides=()) -> dict[str, str]:
    """{slot: role}. `body` and `overrides` accept globs; overrides are (glob, role) pairs."""
    roles = {}
    for slot in rig.slots:
        name = slot["name"]
        items = rig.attachments.get(name, {})
        role = guess([name, *items])
        if items and all(item.get("type") == "clipping" for item in items.values()):
            role = "ignore"
        if any(fnmatchcase(name, pattern) for pattern in body):
            role = "body"
        for pattern, forced in overrides:
            if fnmatchcase(name, pattern):
                role = forced
        roles[name] = role
    # Art without a role is part of the object, so an effect may not cover it either.
    return {name: "body" if role == "art" else role for name, role in roles.items()}


def covered(roles: dict[str, str], ranks: dict[str, int]) -> dict[str, list[str]]:
    """{effect slot: body slots drawn below it} for effects that belong behind the body."""
    out = {}
    for name, role in roles.items():
        if role in ("back", "particle"):
            below = [other for other, kind in roles.items() if kind == "body" and ranks[other] < ranks[name]]
            if below:
                out[name] = below
    return out
