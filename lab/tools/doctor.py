"""Check that the Lab tool manifest and the Python interpreter are usable."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "config/lab-capabilities.json"


def missing_files(workspace: Path, names: list[str]) -> list[str]:
    missing = []
    for name in names:
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
            raise ValueError("Manifest paths must be relative to Lab")
        target = (workspace / path).resolve()
        if not target.is_relative_to(workspace):
            raise ValueError("Manifest path points outside Lab")
        if not target.is_file():
            missing.append(name)
    return missing


def capability_report(workspace: Path) -> tuple[list[str], dict]:
    manifest = json.loads((workspace / MANIFEST).read_text(encoding="utf-8"))
    if manifest["schema"] != "lab.capabilities/1" or not manifest["capabilities"]:
        raise ValueError("Invalid Lab capability manifest")
    missing = missing_files(workspace, manifest["entryInstructions"])
    core = {"status": "ready"} if sys.version_info >= (3, 11) else {
        "status": "missing", "missing": ["Python 3.11+"],
    }
    report = {}
    for name, capability in manifest["capabilities"].items():
        absent = missing_files(workspace, [capability["workflow"], *capability["entrypoints"]])
        report[name] = {
            "dependenciesReady": not absent and core["status"] == "ready",
            "missingEntrypoints": absent,
            "profiles": {"core": core},
        }
    return missing, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=ROOT)
    parser.add_argument("--require", action="append", default=[], metavar="CAPABILITY",
                        help="fail if this capability is unavailable; repeatable")
    args = parser.parse_args(argv)
    workspace = args.workspace.resolve()
    try:
        missing, capabilities = capability_report(workspace)
        attention = [f"missing file: {name}" for name in missing]
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as error:
        capabilities = {}
        attention = [f"{MANIFEST} is unusable ({type(error).__name__})"]

    unavailable = [name for name, item in capabilities.items() if not item["dependenciesReady"]]
    unknown = sorted(set(args.require) - capabilities.keys())
    unmet = sorted(set(args.require) & set(unavailable))
    core_ready = bool(capabilities) and not attention and not unavailable
    report = {
        "workspace": str(workspace), "python": sys.version.split()[0],
        "coreTools": core_ready, "capabilities": capabilities, "attention": attention,
    }
    if args.require:
        report["required"] = {"unknown": unknown, "unmet": unmet}
    print(json.dumps(report, indent=2, ensure_ascii=True))
    if unknown:
        return 2
    return 0 if core_ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
