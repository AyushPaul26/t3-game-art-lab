"""Read-only Unity VFX review and Git preflight. Python 3.11+, standard library.

Native inventory comes from collect-vfx.cs, run in the intended Unity Editor.
This tool never packs textures, rewrites assets, installs hooks, or runs Git push.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys

SCHEMA = "t3-vfx-inventory/1"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def relative(value: str) -> str:
    p = PurePosixPath(value)
    if not value or p.is_absolute() or ".." in p.parts or "\\" in value or ":" in value:
        raise ValueError(f"Expected project-relative forward-slash path: {value}")
    return p.as_posix()


def safe_file(root: Path, value: str) -> Path:
    p = root / relative(value)
    current = p
    while current != root.parent:
        if current.is_symlink():
            raise ValueError(f"Symbolic link refused: {value}")
        if current.exists() and getattr(current.lstat(), "st_file_attributes", 0) & 1024:
            raise ValueError(f"Reparse path refused: {value}")
        current = current.parent
    if p.exists() and not stat.S_ISREG(p.stat().st_mode):
        raise ValueError(f"Expected ordinary file: {value}")
    return p


def within(path: str, scope: str) -> bool:
    return path in (scope, scope + ".meta") or path.startswith(scope.rstrip("/") + "/")


def scoped_files(root: Path, scopes: list[str]) -> set[str]:
    found = set()
    for scope in scopes:
        p = root / scope
        if (root / (scope + ".meta")).is_file():
            safe_file(root, scope + ".meta")
            found.add(scope + ".meta")
        if p.is_file():
            safe_file(root, scope)
            found.add(scope)
        elif p.is_dir():
            pending = [p]
            while pending:
                directory = pending.pop()
                if directory.is_symlink() or getattr(directory.lstat(), "st_file_attributes", 0) & 1024:
                    raise ValueError("Linked scope directory refused")
                with os.scandir(directory) as entries:
                    for entry in entries:
                        if entry.is_symlink() or getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0) & 1024:
                            raise ValueError("Linked scope entry refused")
                        if entry.is_dir(follow_symlinks=False):
                            pending.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            found.add(Path(entry.path).relative_to(root).as_posix())
    return found


def analyze(project: Path, inventory_path: Path, review_path: Path | None = None) -> dict:
    project = project.resolve()
    raw = inventory_path.read_bytes()
    data = load(inventory_path)
    if data.get("schema") != SCHEMA:
        raise ValueError("Unsupported/missing native inventory schema")
    if Path(data.get("projectRoot", "")).resolve() != project:
        raise ValueError("Inventory belongs to a different Unity project")
    scopes = [relative(s).rstrip("/") for s in data.get("scopes", [])]
    if not scopes or any(not within(s, "Assets") or s == "Assets" for s in scopes):
        raise ValueError("Explicit narrow Assets scopes required")
    for key in ("prefabs", "materials", "textures", "atlases", "fileHashes", "dirtyAssets", "errors"):
        if key not in data:
            raise ValueError(f"Incomplete native inventory: {key}")
    findings = []

    def add(code, severity, paths, message, evidence="native asset inspection"):
        paths = sorted(set(paths))
        identity = digest(json.dumps([code, paths], separators=(",", ":")).encode())[:16]
        findings.append(dict(id=identity, code=code, severity=severity, paths=paths,
                             message=message, evidence=evidence))

    hashes = data["fileHashes"]
    if not isinstance(hashes, dict) or not hashes:
        raise ValueError("Native file hashes are required")
    for name, expected in sorted(hashes.items()):
        package = next((key for key in data.get("packageRoots", {}) if within(name, key)), None)
        if package:
            package_root = Path(data["packageRoots"][package]).resolve()
            path = safe_file(package_root, relative(name)[len(package) + 1:])
        else:
            path = safe_file(project, name)
        if not path.is_file() or digest(path.read_bytes()) != expected:
            add("STALE_INPUT", "error", [name], "Asset/import/settings bytes changed; recollect in Unity.")
    current_files = scoped_files(project, scopes)
    captured_files = {p for p in hashes if any(within(p, s) for s in scopes)}
    if current_files != captured_files:
        add("SCOPE_FILES_CHANGED", "error", sorted(current_files ^ captured_files),
            "Files were added/removed under the scoped folders; recollect.")
    expected_prefabs = {p for p in current_files if p.lower().endswith(".prefab")}
    actual_prefabs = {p["path"] for p in data["prefabs"]}
    if actual_prefabs != expected_prefabs:
        add("SCOPE_CHANGED", "error", sorted(actual_prefabs ^ expected_prefabs),
            "Scoped prefab census changed or inventory is incomplete; recollect.")
    for name in actual_prefabs:
        if name not in hashes or name + ".meta" not in hashes:
            add("MISSING_HASH", "error", [name], "Prefab and .meta must be hash-bound.")
    for name in data["dirtyAssets"]:
        add("UNSAVED_ASSET", "error", [name], "Unity asset is dirty; native values may differ from disk.")
    for error in data["errors"]:
        add("NATIVE_COLLECTION_ERROR", "error", [], str(error))
    mats = {m["path"]: m for m in data["materials"]}
    textures = {t["path"]: t for t in data["textures"]}
    atlases = data["atlases"]
    current_atlases = {p.relative_to(project).as_posix() for p in (project / "Assets").rglob("*")
                       if p.suffix.lower() in (".spriteatlas", ".spriteatlasv2") and p.is_file()}
    if current_atlases != {a["path"] for a in atlases}:
        add("ATLAS_CENSUS_CHANGED", "error", sorted(current_atlases ^ {a["path"] for a in atlases}),
            "Project atlas set changed; recollect page/ownership candidates.")

    def memberships(sprite_path):
        return {a["path"] for a in atlases if any(within(sprite_path, p) for p in a.get("packables", []))}

    for table in (mats, textures):
        for name in table:
            if name not in hashes or name + ".meta" not in hashes:
                add("MISSING_HASH", "error", [name], "Referenced asset/importer must be hash-bound.")
    for atlas in atlases:
        if atlas["path"] not in hashes:
            add("MISSING_HASH", "error", [atlas["path"]], "Atlas must be hash-bound.")
    used_materials = set()
    sprite_uses = {}
    systems_count = 0
    trails_count = 0
    for prefab in data["prefabs"]:
        path = relative(prefab["path"])
        if not any(within(path, scope) for scope in scopes):
            raise ValueError("Inventory prefab outside requested scopes")
        groups = {}
        for system in prefab.get("systems", []):
            systems_count += 1
            required = {"id", "active", "rendererEnabled", "renderMode", "materialPaths", "trailsEnabled", "textureSheet"}
            if not required.issubset(system):
                raise ValueError(f"Incomplete native particle-system record: {path}")
            if not (system["rendererEnabled"] or system.get("uiReceiver", False)) or not system["active"]:
                continue
            material_paths = system.get("materialPaths", [])
            has_body = system["renderMode"] != "None"
            if has_body and (not material_paths or any(not m or m not in mats for m in material_paths)):
                add("MISSING_MATERIAL", "error", [path], f"Missing material on {system['id']}")
            if has_body:
                used_materials.update(m for m in material_paths if m)
            if system.get("trailsEnabled"):
                trails_count += 1
                trail = system.get("trailMaterialPath")
                if not trail or trail not in mats:
                    add("MISSING_TRAIL_MATERIAL", "error", [path], f"Missing trail material on {system['id']}")
                else:
                    used_materials.add(trail)
            sheet = system.get("textureSheet", {})
            if not has_body or not sheet.get("enabled") or sheet.get("mode") != "Sprites":
                continue  # Grid, direct UVs, mesh and trails need their own contract.
            sprites = sheet.get("sprites", [])
            if not sprites or any(not s or not s.get("path") for s in sprites):
                add("MISSING_SPRITE", "error", [path], f"Empty/missing Sprites entry on {system['id']}")
                continue
            source_textures = {s["path"] for s in sprites}
            common = None
            for s in sprites:
                sprite_uses.setdefault(s["path"], []).append(path)
                bound = memberships(s["path"])
                common = bound if common is None else common & bound
            if len(source_textures) > 1 and not common:
                add("MULTI_TEXTURE_SPRITE_LIST", "review", [path, *source_textures],
                    "One Sprites list uses several source textures without a declared common atlas. Verify actual page binding.")
            for material in material_paths:
                for texture in source_textures:
                    t = textures.get(texture)
                    if t is None:
                        add("MISSING_TEXTURE_IMPORT", "error", [path, texture], "Missing sprite texture/import evidence.")
                        continue
                    # Conservative partition; incompatible imports are not silently normalized.
                    contract = tuple(json.dumps(t.get(k), sort_keys=True) for k in
                                     ("sRGB", "mipmap", "filterMode", "wrapU", "wrapV", "textureType", "alphaIsTransparency", "compression", "platforms"))
                    groups.setdefault((material, contract), set()).add(texture)
        for (material, _), paths in groups.items():
            if len(paths) < 2:
                continue
            common = set.intersection(*(memberships(p) for p in paths))
            if not common:
                add("ATLAS_CO_USE_CANDIDATE", "review", [path, material, *paths],
                    "Compatible-import sprite sources share a material inside one effect. Prioritize an atlas experiment; check timing, residency and pages.",
                    "native same-prefab co-use; simultaneous visibility is inferred, not measured")
    signatures = {}
    for path in sorted(used_materials):
        material = mats.get(path, {})
        signature = material.get("stateSignature")
        if signature:
            identity = json.dumps(signature, sort_keys=True, separators=(",", ":"))
            signatures.setdefault(identity, []).append(path)
    for paths in signatures.values():
        if len(paths) > 1:
            add("EQUIVALENT_MATERIAL_CANDIDATE", "review", paths,
                "Native material-state signatures match. Review all consumers/animation/runtime writes before choosing a canonical asset; no automatic replacement.")
    for atlas in atlases:
        uses = [p for p in sprite_uses if atlas["path"] in memberships(p)]
        if uses and not atlas.get("includeInBuild", False):
            add("ATLAS_LOADING_REVIEW", "review", [atlas["path"], *uses],
                "Atlas is not included in build. Verify intentional runtime loading/binding; declared packables alone do not establish availability.")
        if uses and (atlas.get("allowRotation") or atlas.get("tightPacking")):
            add("ATLAS_UV_REVIEW", "review", [atlas["path"], *uses],
                "Particle sprite UV consumer needs rotation/tight-packing verification. Conservative default is both off; preserve an explicitly verified contract.")
    findings.sort(key=lambda f: (f["severity"] != "error", f["code"], f["id"]))
    review = load(review_path) if review_path else {}
    inventory_sha = digest(raw)
    if review_path and review.get("inventorySha256") != inventory_sha:
        add("STALE_REVIEW", "error", [], "Review is not bound to this inventory; re-review changed evidence.")
    decisions = {d.get("id"): d for d in review.get("decisions", [])}
    for finding in findings:
        decision = decisions.get(finding["id"], {})
        finding["disposition"] = None
        if finding["severity"] == "review" and decision.get("decision") in ("keep_separate", "defer"):
            if isinstance(decision.get("reason"), str) and decision["reason"].strip():
                finding["disposition"] = {"decision": decision["decision"], "reason": decision["reason"],
                                           "evidence": decision.get("evidence", [])}
    unresolved = [f for f in findings if f["severity"] == "error" or not f["disposition"]]
    return dict(schema="t3-vfx-audit/1", inventorySha256=inventory_sha,
                projectRoot=str(project), scopes=scopes, summary=dict(prefabs=len(actual_prefabs),
                systems=systems_count, usedMaterials=len(used_materials), spriteSources=len(sprite_uses),
                trailSystems=trails_count), findings=findings, unresolvedCount=len(unresolved),
                readyForReviewGate=not unresolved, performance="unverified; shared material/atlas is not batching proof",
                scope="Native asset audit and documented optimization decisions; no asset changes or runtime benchmark")


def git_preflight(project: Path, inventory: dict, report: dict, base: str) -> None:
    def git(*args, ok=(0,)):
        p = subprocess.run(["git", "-C", str(project), *args], capture_output=True)
        if p.returncode not in ok:
            raise ValueError("Git preflight failed: " + p.stderr.decode(errors="replace").strip())
        return p.stdout
    root = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
    prefix = project.resolve().relative_to(root).as_posix()
    prefix = "" if prefix == "." else prefix + "/"
    git("rev-parse", "--verify", base + "^{commit}")
    git("merge-base", "--is-ancestor", base, "HEAD")
    # Outgoing commits and local/index changes are independent sets. A worktree
    # restoring base bytes must not hide a different, already committed HEAD.
    changed = set(git("diff", "--name-only", "-z", base, "HEAD", "--").decode().strip("\0").split("\0"))
    changed.update(git("diff", "--name-only", "-z", "--").decode().strip("\0").split("\0"))
    changed.update(git("diff", "--cached", "--name-only", "-z", "--").decode().strip("\0").split("\0"))
    changed.update(git("ls-files", "--others", "--exclude-standard", "-z").decode().strip("\0").split("\0"))
    relevant = []
    for name in sorted(changed - {""}):
        if not name.startswith(prefix):
            continue
        path = name[len(prefix):]
        if path in inventory["fileHashes"] or any(within(path, s) for s in report["scopes"]):
            relevant.append(name)
            if (project / path).exists() and path not in inventory["fileHashes"]:
                raise ValueError(f"Changed file not covered by inventory: {path}")
    # A staged older version must not borrow a clean worktree's optimization result.
    status = git("status", "--porcelain=v1", "-z", "--", *relevant) if relevant else b""
    if status:
        raise ValueError("The audited assets have uncommitted changes; check requires a clean index and worktree for these paths.")
    report["git"] = dict(base=base, head=git("rev-parse", "HEAD").decode().strip(),
                         checkedChangedPaths=relevant, gate="pass", enforcement="explicit command only; no hook installed")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    code = sub.add_parser("collect-code", help="Generate a read-only method body for Unity execute_code")
    code.add_argument("--scope", action="append", required=True)
    code.add_argument("--out", type=Path, required=True)
    for name in ("audit", "check"):
        p = sub.add_parser(name)
        p.add_argument("--project", type=Path, required=True)
        p.add_argument("--inventory", type=Path, required=True)
        p.add_argument("--review", type=Path)
        p.add_argument("--out", type=Path)
        if name == "check":
            p.add_argument("--base", required=True, help="Explicit reviewed Git base/upstream commit")
    args = parser.parse_args(argv)
    try:
        if getattr(args, "out", None):
            out = args.out.resolve()
            if args.command != "collect-code":
                if out.suffix.lower() != ".json" or out in {args.inventory.resolve(), args.review.resolve() if args.review else None}:
                    raise ValueError("Report output must be a separate .json file")
                for part in ("Assets", "Packages", "ProjectSettings", ".git"):
                    if out.is_relative_to(args.project.resolve() / part):
                        raise ValueError("Reports belong outside Unity production/settings/Git folders")
            elif out == Path(__file__).with_name("collect-vfx.cs").resolve():
                raise ValueError("Generated code must not overwrite the bundled collector")
        if args.command == "collect-code":
            scopes = [relative(s).rstrip("/") for s in args.scope]
            if any(not within(s, "Assets") or s == "Assets" for s in scopes):
                raise ValueError("Use narrow Assets scopes")
            body = Path(__file__).with_name("collect-vfx.cs").read_text(encoding="utf-8-sig")
            args.out.write_text("string[] t3Scopes = new[]{" + ",".join(json.dumps(s) for s in scopes) + "};\n" + body, encoding="utf-8")
            print(json.dumps({"codePath": str(args.out), "scope": scopes, "assetWrites": 0}))
            return 0
        report = analyze(args.project, args.inventory, args.review)
        if args.command == "check":
            if not report["readyForReviewGate"]:
                raise ValueError(f"Optimization review has {report['unresolvedCount']} unresolved findings")
            git_preflight(args.project, load(args.inventory), report, args.base)
        text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.out:
            args.out.write_text(text, encoding="utf-8")
        print(text)
        return 0 if report["readyForReviewGate"] else 2
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failure = json.dumps({"passed": False, "error": str(exc)}, ensure_ascii=False) + "\n"
        # A failed check must not leave an older green report at a valid report path.
        if getattr(args, "out", None) and args.command != "collect-code":
            out = args.out.resolve()
            blocked = any(out.is_relative_to(args.project.resolve() / part) for part in ("Assets", "Packages", "ProjectSettings", ".git"))
            if not blocked and out.suffix.lower() == ".json" and out not in {args.inventory.resolve(), args.review.resolve() if args.review else None}:
                try:
                    out.write_text(failure, encoding="utf-8")
                except OSError:
                    pass
        print(failure)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
