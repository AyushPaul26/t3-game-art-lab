"""Check relative Markdown links in the repository.

Links into local-only folders (work, library, outputs, dist) are skipped because
those folders are not stored in Git. History pages are reported, not enforced.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\]\((<[^>\n]+>|[^)\s\n]+)(?:\s+\"[^\"]*\")?\)")
LOCAL_ONLY = re.compile(r"(^|/)(work|library|outputs|dist|\.tmp)(/|$)")


def tracked() -> list[str]:
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard", "-z", "--", "*.md"],
                         capture_output=True, check=True).stdout
    return [name for name in out.decode("utf-8").split("\0") if name]


def broken(name: str) -> list[str]:
    text = (ROOT / name).read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    bad = []
    for match in LINK.finditer(text):
        target = match.group(1).strip("<>")
        if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith(("#", "/", "../../actions/")):
            continue
        path = unquote(target.partition("#")[0])
        if LOCAL_ONLY.search(path):
            continue
        if not (ROOT / name).parent.joinpath(path).exists():
            bad.append(target)
    return bad


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--history", action="store_true", help="also fail on broken links inside docs/history")
    args = parser.parse_args()
    current, history = 0, 0
    for name in tracked():
        if not (ROOT / name).is_file():
            continue
        for target in broken(name):
            old = "docs/history/" in name
            history += old
            current += not old
            if not old or args.history:
                print(f"{name}: {target}")
    print(f"broken links: current {current}, history {history}")
    return 1 if current or (args.history and history) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
