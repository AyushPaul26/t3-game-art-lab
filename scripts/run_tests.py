"""Run the repository tests: python scripts/run_tests.py [t3|lab|all] [--filter TEXT] [--jobs N].

Each test file runs in its own process. The PowerShell installer suite runs
on Windows. On other systems the T3 and Lab suites use Python and Git.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lab_env import environment  # noqa: E402

def t3_jobs() -> list[tuple[str, list[str], Path]]:
    base = ROOT / "t3"
    names = ["validate.py", "check-portable.py"] + sorted(p.name for p in (base / "scripts").glob("test-*.py"))
    return [(f"t3/scripts/{n}", [sys.executable, "-B", f"scripts/{n}"], base)
            for n in names if n != "test-system.py" or sys.platform == "win32"]


def lab_jobs() -> list[tuple[str, list[str], Path]]:
    base = ROOT / "lab"
    jobs = []
    for path in sorted((base / "tools").rglob("test_*.py")):
        rel = path.relative_to(base).as_posix()
        if "vendor" in path.parts or "node_modules" in path.parts:
            continue
        command = [sys.executable, "-B", "-m", "unittest", "discover",
                   "-s", str(path.parent), "-p", path.name, "-v"]
        jobs.append((f"lab/{rel}", command, base))
    return jobs


def execute(job: tuple[str, list[str], Path]) -> tuple[str, int, str]:
    label, command, cwd = job
    done = subprocess.run(command, cwd=cwd, env=environment(), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    return label, done.returncode, done.stdout + done.stderr


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("part", nargs="?", choices=["t3", "lab", "all"], default="all")
    parser.add_argument("--filter", default="", help="run only files whose path contains this text")
    parser.add_argument("--jobs", type=int, default=1, help="test files to run at the same time (default 1)")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    jobs = (t3_jobs() if args.part in ("t3", "all") else []) + (lab_jobs() if args.part in ("lab", "all") else [])
    jobs = [job for job in jobs if args.filter in job[0]]
    if not jobs:
        parser.error("no matching test files on this platform")
    failed, tests, skipped, start = [], 0, 0, time.monotonic()

    def record(result: tuple[str, int, str]) -> None:
        nonlocal tests, skipped
        label, code, text = result
        found = re.search(r"Ran (\d+) tests?", text)
        tests += int(found.group(1)) if found else 0
        skipped += sum(int(count) for count in re.findall(r"\bskipped=(\d+)\b", text))
        reasons = Counter(re.findall(r"\.\.\. skipped (.+)", text))
        for reason, count in reasons.items():
            print(f"SKIP {label} ({count}): {reason.strip()[1:-1]}", flush=True)
        if code:
            failed.append(label)
            print(f"FAIL {label}\n{text[-3000:]}\n", flush=True)

    if args.jobs > 1:
        with ThreadPoolExecutor(args.jobs) as pool:
            for result in pool.map(execute, jobs):
                record(result)
    else:
        for job in jobs:
            record(execute(job))

    print(f"{len(jobs)} files, {tests} unittest tests, {skipped} skipped, {len(failed)} failed files, "
          f"{time.monotonic() - start:.0f}s")
    return int(bool(failed))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
