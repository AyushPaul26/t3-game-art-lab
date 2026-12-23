"""Validate portable T3 source structure. This is not an application/runtime test."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "t3-manifest.json").read_text(encoding="utf-8"))
SKILLS = set(MANIFEST["skills"])


def fail(message: str) -> None:
    raise ValueError(message)


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        fail(f"Missing YAML frontmatter: {path}")
    parts = text.split("---\n", 2)
    if len(parts) != 3 or not parts[2].strip():
        fail(f"Missing frontmatter close or instructions: {path}")
    fields: dict[str, str] = {}
    for line in parts[1].splitlines():
        if ":" not in line:
            fail(f"Invalid frontmatter line in {path}: {line}")
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip().strip('"\'')
    return fields


def main() -> int:
    if MANIFEST.get("schema") != 1 or not SKILLS or len(SKILLS) != len(MANIFEST["skills"]):
        fail("Invalid manifest schema or duplicate identities")
    version = (ROOT / MANIFEST["version_file"]).read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        fail("Invalid version")
    skill_root = ROOT / ".agents/skills"
    actual = {path.parent.name for path in skill_root.glob("*/SKILL.md") if path.is_file()}
    if actual != SKILLS:
        fail(f"Skill set differs. Missing={SKILLS - actual}; extra={actual - SKILLS}")
    # Naming rule (t3/docs/skill-naming.md): lowercase words joined by hyphens after
    # `t3-`. The Lab and router names belong to the host installer, not to T3 skills.
    host_names = {"t3-lab", "t3-work-assistant"}
    for name in SKILLS:
        if not re.fullmatch(r"t3-[a-z0-9]+(?:-[a-z0-9]+)*", name) or name in host_names:
            fail(f"Skill name breaks the naming rule: {name}")
        fields = parse_frontmatter(skill_root / name / "SKILL.md")
        if fields.get("name") != name or not fields.get("description"):
            fail(f"Bad skill identity/description: {name}")

    index = (ROOT / "README.md").read_text(encoding="utf-8")
    listed = re.findall(r"\]\(\.agents/skills/(t3-[a-z0-9-]+)/SKILL\.md\)", index)
    if set(listed) != SKILLS or len(listed) != len(SKILLS):
        fail("README skill index differs from the manifest")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = re.search(r"^## (\d+\.\d+\.\d+)\b", changelog, flags=re.M)
    if entry is None or entry[1] != version:
        fail("Latest changelog entry differs from VERSION")
    print(f"PASS: {len(SKILLS)} skills; index and version match")
    print("NOTE: This validates structure only. Application behavior requires live tests.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
