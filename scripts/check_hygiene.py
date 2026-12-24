"""Fail when something that must stay out of Git is tracked or about to be.

Errors: credentials, artist source files, local data folders, oversized files.
Personal absolute paths are reported separately for review.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 1_000_000
MAX_DEMO_BYTES = 3_000_000  # animated README demos: docs/assets/*.webp
ART = {".psd", ".psb", ".spine", ".skel", ".aep", ".blend", ".fbx", ".ai", ".mp4", ".mov", ".zip", ".7z", ".rar",
       ".unitypackage", ".ttf", ".otf"}
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tga", ".tif", ".tiff", ".exr", ".psb"}
# Small illustrations for the documentation, and the art of the runnable sample.
IMAGE_HOMES = ("docs/assets/", "examples/lantern/images/")
LOCAL_DATA = re.compile(r"^lab/(library|work|outputs|dist)/")
PRIVATE_FILE = re.compile(r"(^|/)(\.env(\..+)?|id_rsa|id_ed25519|credentials\.json|settings\.local\.json)$")
SECRET = re.compile(
    r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AIza[0-9A-Za-z_-]{35}"
    r"|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")
PERSONAL = re.compile(r"[A-Z]:[/\\]+(?:My Drive|Projects)\b|[A-Z]:[/\\]+Users[/\\]+(?!YOUR_USER|<|\{|\$|%)[^/\\\s\"'`)]+")


def candidates(root: Path) -> list[str]:
    out = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"],
                         capture_output=True, check=True).stdout
    return sorted({name for name in out.decode("utf-8").split("\0") if name})


def inspect(name: str, data: bytes) -> tuple[list[str], list[str]]:
    """Return (errors, notes) for one file."""
    errors: list[str] = []
    notes: list[str] = []
    if LOCAL_DATA.match(name):
        errors.append("local data folder")
    if Path(name).suffix.lower() in ART:
        errors.append("art, font or archive file")
    elif Path(name).suffix.lower() in IMAGES and not name.startswith(IMAGE_HOMES):
        errors.append("image outside docs/assets/ or the lantern sample (see lab/refs for reference catalogs)")
    if PRIVATE_FILE.search(name):
        errors.append("private configuration file")
    limit = MAX_DEMO_BYTES if name.startswith("docs/assets/") and name.endswith(".webp") else MAX_BYTES
    if len(data) > limit:
        errors.append(f"larger than {limit:,} bytes ({len(data):,})")
    if b"\0" in data[:8000]:
        return errors, notes
    for number, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), 1):
        if SECRET.search(line):
            # Never print the value itself.
            errors.append(f"line {number}: looks like a credential")
        if PERSONAL.search(line):
            notes.append(f"line {number}: personal absolute path")
    return errors, notes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--paths", action="store_true", help="list every personal path")
    args = parser.parse_args()
    failed = personal = files = 0
    for name in candidates(ROOT):
        path = ROOT / name
        if not path.is_file():
            continue
        errors, notes = inspect(name, path.read_bytes())
        for message in errors:
            print(f"{name}: {message}")
        failed += len(errors)
        if notes:
            files += 1
            personal += len(notes)
            if args.paths:
                for message in notes:
                    print(f"{name}: {message}")
    print(f"hygiene: {failed} errors; {personal} personal paths in {files} files (reported, not enforced)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
