"""One entry point for the whole repository.

  t3lab doctor            what works on this machine, in plain words
  t3lab list [TEXT]       every Lab and T3 command, optionally filtered
  t3lab run NAME [ARGS]   run one of them with the right environment
  t3lab test [t3|lab]     run tests
  t3lab check             links, repository hygiene and script tests

Uses only the standard library. Opens no application and writes nothing itself.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lab_env import best_python, environment  # noqa: E402

GROUPS = {"lab": ROOT / "lab" / "tools", "t3": ROOT / "t3" / "scripts"}
SKIP_PARTS = {"vendor", "node_modules", "__pycache__", "tests"}


def has_main(tree: ast.Module) -> bool:
    for node in tree.body:
        if isinstance(node, ast.If):
            test = ast.unparse(node.test)
            if "__name__" in test and "__main__" in test:
                return True
    return False


def commands() -> dict[str, tuple[Path, str]]:
    """Discover runnable scripts, so this list cannot drift from the code."""
    found: dict[str, tuple[Path, str]] = {}
    for group, base in GROUPS.items():
        for path in sorted(base.rglob("*.py")):
            rel = path.relative_to(base)
            if SKIP_PARTS & set(rel.parts) or path.name.startswith(("test_", "test-")):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
            if has_main(tree):
                lines = (ast.get_docstring(tree) or "").strip().splitlines()
                found[f"{group}/{rel.with_suffix('').as_posix()}"] = (path, lines[0] if lines else "")
    return found


def resolve(name: str, table: dict[str, tuple[Path, str]]) -> str:
    """Accept the full name or any unambiguous ending of it."""
    name = name.replace("\\", "/").removesuffix(".py")
    if name in table:
        return name
    hits = [key for key in table if key.endswith("/" + name)]
    if len(hits) == 1:
        return hits[0]
    if hits:
        raise SystemExit(f"'{name}' trùng nhiều lệnh: {', '.join(hits)}")
    raise SystemExit(f"Không có lệnh '{name}'. Xem: t3lab list")


def relaunch() -> int | None:
    """Use the configured Python when it differs from the current one."""
    # A shim may report another path than the one it was started by; never loop.
    if os.environ.get("T3LAB_RELAUNCHED"):
        return None
    chosen = best_python()
    if Path(chosen).resolve() == Path(sys.executable).resolve():
        return None
    return subprocess.run([chosen, str(Path(__file__).resolve()), *sys.argv[1:]],
                          env=dict(os.environ, PYTHONUTF8="1", T3LAB_RELAUNCHED="1")).returncode


def run(arguments: list[str]) -> int:
    return subprocess.run([sys.executable, *arguments], cwd=ROOT, env=environment()).returncode


def cmd_list(text: str) -> int:
    table = {key: value for key, value in commands().items() if text.lower() in f"{key} {value[1]}".lower()}
    for key, (_, summary) in table.items():
        print(f"{key:<44} {summary}".rstrip())
    print(f"\n{len(table)} lệnh. Chạy: t3lab run <tên> --help")
    return 0 if table else 1


def cmd_run(name: str, rest: list[str]) -> int:
    table = commands()
    path, _ = table[resolve(name, table)]
    # The caller's folder is kept so relative paths mean what the user typed.
    return subprocess.run([sys.executable, str(path), *rest], env=environment()).returncode


def cmd_doctor(as_json: bool) -> int:
    doctor = subprocess.run([sys.executable, str(GROUPS["lab"] / "doctor.py")], cwd=ROOT, env=environment(),
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        report = json.loads(doctor.stdout)
    except ValueError:
        report = None
    if as_json or report is None:
        print(doctor.stdout, end="")
        print(doctor.stderr, end="", file=sys.stderr)
        return doctor.returncode
    print(f"Python {report.get('python')} · Lab {report.get('workspace')}\n")
    for name, item in report.get("capabilities", {}).items():
        gaps = []
        for profile, state in item.get("profiles", {}).items():
            status = state.get("status")
            if status not in ("ready", "not-probed"):
                detail = ", ".join(map(str, state.get("missing", []))) or str(status)
                gaps.append(f"{profile}: {detail}")
        gaps += [f"thiếu file: {entry}" for entry in item.get("missingEntrypoints", [])]
        ok = item.get("dependenciesReady") and not item.get("missingEntrypoints")
        print(f"[{'OK' if ok else '--'}] {name}")
        for line in gaps:
            print(f"       {line}")
    for issue in report["attention"]:
        print(f"[--] {issue}")
    print("\nChi tiết nằm trong t3lab doctor --json.")
    return doctor.returncode


def cmd_check() -> int:
    results = {
        "links": run(["scripts/check_links.py"]),
        "hygiene": run(["scripts/check_hygiene.py"]),
        "scripts": run(["-m", "unittest", "discover", "-s", "scripts/tests", "-p", "test_*.py"]),
    }
    bad = [name for name, code in results.items() if code]
    print("check: " + ("đạt" if not bad else "lỗi ở " + ", ".join(bad)))
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # Forward everything after these names untouched, including --help.
    if argv[:1] == ["run"] and len(argv) > 1 and argv[1] not in ("-h", "--help"):
        return cmd_run(argv[1], argv[2:])
    if argv[:1] == ["test"]:
        return run(["scripts/run_tests.py", *argv[1:]])
    parser = argparse.ArgumentParser(prog="t3lab", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    sub.add_parser("doctor").add_argument("--json", action="store_true")
    sub.add_parser("list").add_argument("text", nargs="?", default="")
    sub.add_parser("run").add_argument("name")
    sub.add_parser("test")
    sub.add_parser("check")
    args = parser.parse_args(argv)
    if args.command == "doctor":
        return cmd_doctor(args.json)
    if args.command == "list":
        return cmd_list(args.text)
    return cmd_check()


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    code = relaunch()
    raise SystemExit(main() if code is None else code)
