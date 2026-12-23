"""Team art references: files live on a shared drive, the catalog lives in Git.

  refs root                         where the shared drive is on this machine
  refs add FILE --teaches TEXT      hash a file on the shared drive and list it
  refs list [TEXT]                  find references by path, game, tag or lesson
  refs where PATH                   absolute path of one catalogued reference
  refs verify                       every listed file is present and unchanged

The shared root comes from --root, T3LAB_REFS, or the `art-refs` entry of the
machine-local registry (T3_LIBRARIES or ~/.t3/libraries.json). The catalog only
stores paths relative to that root, so it never carries a machine path.
Standard library only; writes nothing but the catalog, and only on `add`.
"""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys

CATALOG = Path(__file__).resolve().parents[2] / "refs" / "catalog.json"


def shared_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    if os.environ.get("T3LAB_REFS"):
        return Path(os.environ["T3LAB_REFS"]).expanduser().resolve()
    registry = Path(os.environ["T3_LIBRARIES"]) if os.environ.get("T3_LIBRARIES") else Path.home() / ".t3" / "libraries.json"
    if registry.is_file():
        for lib in json.loads(registry.read_text(encoding="utf-8-sig")).get("libraries", []):
            if isinstance(lib, dict) and lib.get("kind") == "art-refs" and lib.get("project"):
                return Path(lib["project"]).expanduser().resolve()
    raise SystemExit("Chưa biết ổ chung ở đâu trên máy này: dùng --root, đặt T3LAB_REFS, "
                     "hoặc thêm mục kind \"art-refs\" vào ~/.t3/libraries.json (xem lab/refs/README.md).")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load(catalog: Path) -> dict:
    if not catalog.is_file():
        return {"schema": 1, "refs": []}
    return json.loads(catalog.read_text(encoding="utf-8-sig"))


def save(catalog: Path, data: dict) -> None:
    data["refs"].sort(key=lambda r: r["path"].lower())
    catalog.parent.mkdir(parents=True, exist_ok=True)
    temp = catalog.with_name(catalog.name + ".tmp")
    temp.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    os.replace(temp, catalog)  # never leave a half-written catalog


def relative(root: Path, file: Path) -> str:
    """Path inside the shared root, POSIX style; refuse anything outside it."""
    try:
        rel = file.resolve().relative_to(root)
    except ValueError:
        raise SystemExit(f"File không nằm trong ổ chung {root}. Chép vào ổ chung trước rồi mới thêm.")
    return PurePosixPath(*rel.parts).as_posix()


def inside(root: Path, text: str) -> Path:
    """Catalog path -> file under root. The catalog arrives through pull requests, so refuse
    backslashes, drive letters, UNC/absolute paths and '..' before touching the disk."""
    rel = PurePosixPath(text)
    if not text or "\\" in text or ":" in text or rel.is_absolute() or ".." in rel.parts:
        raise SystemExit(f"Đường dẫn trong danh mục phải tương đối với ổ chung, dùng '/': {text!r}")
    path = root.joinpath(*rel.parts)
    if not path.resolve().is_relative_to(root.resolve()):
        raise SystemExit(f"Đường dẫn trong danh mục thoát khỏi ổ chung: {text!r}")
    return path


def add(args) -> int:
    root, catalog = shared_root(args.root), Path(args.catalog)
    file = Path(args.file).expanduser()
    if not file.is_file():
        raise SystemExit(f"Không thấy file: {file}")
    rel = relative(root, file)
    data = load(catalog)
    entry = {"path": rel, "sha256": sha256(file), "bytes": file.stat().st_size,
             "kind": file.suffix.lower().lstrip(".") or "file", "game": args.game or "",
             "teaches": args.teaches, "tags": sorted({t.strip() for t in (args.tags or "").split(",") if t.strip()}),
             "addedBy": args.by or "", "added": date.today().isoformat()}
    old = next((r for r in data["refs"] if r["path"] == rel), None)
    if old and old["sha256"] != entry["sha256"] and not args.update:
        raise SystemExit(f"{rel} đã có trong danh mục với nội dung khác. Đổi tên file mới, hoặc dùng --update nếu cố ý thay.")
    if old:
        data["refs"].remove(old)
    data["refs"].append(entry)
    save(catalog, data)
    print(f"{'cập nhật' if old else 'thêm'}: {rel} ({entry['bytes']:,} bytes)")
    return 0


def list_refs(args) -> int:
    text = (args.text or "").lower()
    hits = [r for r in load(Path(args.catalog))["refs"]
            if not text or text in " ".join([r["path"], r.get("game", ""), r.get("teaches", ""), *r.get("tags", [])]).lower()]
    for r in hits:
        tags = f" [{', '.join(r['tags'])}]" if r.get("tags") else ""
        print(f"{r['path']}{tags}\n    {r.get('game') or '-'}: {r.get('teaches', '')}")
    print(f"{len(hits)} ref")
    return 0


def where(args) -> int:
    wanted = args.path.replace("\\", "/").casefold()
    hit = next((r for r in load(Path(args.catalog))["refs"] if r["path"].casefold() == wanted), None)
    if not hit:
        raise SystemExit(f"{args.path} không có trong danh mục.")
    print(inside(shared_root(args.root), hit["path"]))
    return 0


def verify(args) -> int:
    root, refs = shared_root(args.root), load(Path(args.catalog))["refs"]
    bad = 0
    for r in refs:
        path = inside(root, r["path"])
        if not path.is_file():
            print(f"thiếu: {r['path']} (chưa đồng bộ ổ chung, hoặc file đã bị xóa/đổi tên)")
            bad += 1
        elif path.stat().st_size != r["bytes"] or (not args.quick and sha256(path) != r["sha256"]):
            print(f"đã đổi: {r['path']} (nội dung khác lúc đưa vào danh mục)")
            bad += 1
    print(f"verify{' --quick' if args.quick else ''}: {len(refs) - bad}/{len(refs)} đúng")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", help="shared drive folder; overrides T3LAB_REFS and the registry")
    parser.add_argument("--catalog", default=str(CATALOG))
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("root")
    p = sub.add_parser("add")
    p.add_argument("file")
    p.add_argument("--teaches", required=True, help="what this reference shows, in one sentence")
    p.add_argument("--game")
    p.add_argument("--tags", help="comma separated, e.g. rig,leg-ik")
    p.add_argument("--by", help="who added it")
    p.add_argument("--update", action="store_true", help="replace an entry whose file changed on purpose")
    sub.add_parser("list").add_argument("text", nargs="?")
    sub.add_parser("where").add_argument("path")
    sub.add_parser("verify").add_argument("--quick", action="store_true",
                                          help="presence and size only; do not download content to hash it")
    args = parser.parse_args(argv)
    if args.cmd == "root":
        print(shared_root(args.root))
        return 0
    return {"add": add, "list": list_refs, "where": where, "verify": verify}[args.cmd](args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
