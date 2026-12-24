"""Register thin Lab/T3 skills for local Codex and Claude Code (Python 3.11+).

No dependencies, native execution, host settings, accounts or MCP grants are changed.
The default command is a read-only plan. Receipts describe only fixed skill paths and,
for Claude with T3, one marked block in ~/.claude/CLAUDE.md; text outside the markers
is never rewritten.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile


# Do not resolve before checking: resolve() would hide a symlink in the script path.
ROOT = Path(os.path.abspath(__file__)).parents[1]
SCHEMA = "lab.host-install/1"
RECEIPT = Path(".animation-vfx-lab/host-install/receipt.json")
HOSTS = {"codex": ".agents/skills", "claude": ".claude/skills"}
T3_SKILLS = (
    "t3-help", "t3-review-loop",
    "t3-animation-fundamentals", "t3-unity-animation", "t3-spine-unity-runtime",
    "t3-after-effects-basics", "t3-after-effects-scripting", "t3-git-lfs-assets",
    "t3-unity-mobile-textures", "t3-unity-asset-organization",
    "t3-unity-vfx-shaders", "t3-2d-art-prep", "t3-photoshop-assets",
    "t3-cross-app-handoff",
)
# Match only known retired registration identities when reading an old receipt.
RETIRED_T3_DIGESTS = frozenset({
    "bb7cd0d05b5a7cc881649252c2659acfee45d8a392829fee2b59685b3a07b781",
    "4323ec3fccf130e736c2bc9cac7dd7e1cdec65e50934e39edf4fe504f3a56078",
    "8f2516dac54f5d76c48177e56e3ff36ecfc7b5fad00cd43d12aaf0dc255079ed",
    "8d9fe2baca65de222cfa40e29f053be81d20ff433f947f56727293d1e7b2cdee",
    "981e4c90596ec9d6dbf67e1ed95a4f19a7f745dcb35ab412edfa7e8edfa740a1",
    "6d77ce15c9741b8a6a68aebfba72187351299259e76fb7bbd129bc8845e7e59d",
    "bd6bcbba76c5c387a03974835adb0d012bbbc97a8d157792d68a469535d7ad38",
    "7e529b66e22b60c09a16971d32ad34fcc023e38067e66a4882d44a2fe7669d3d",
})
HEX = re.compile(r"[0-9a-f]{64}\Z")
# Installed pointers tell agents to read these documents live; their content is
# never rendered into a payload. An edit is reported, not a broken registration.
LIVE_DOCUMENTS = frozenset({"AGENTS.md", "README.md", "STATE.md", "PLAN.md"})
# Claude Code reads ~/.claude/CLAUDE.md in every session. T3 owns one marked block
# there. The user owns everything outside the markers.
CLAUDE_INSTRUCTIONS = ".claude/CLAUDE.md"
BLOCK_BEGIN = "<!-- T3_CLAUDE_BEGIN -->"
BLOCK_END = "<!-- T3_CLAUDE_END -->"
BLOCK_TEMPLATE = "templates/claude-instructions.md"


class Refusal(ValueError):
    """An unsafe or ambiguous operation; preflight must not mutate anything."""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def absolute(value: str | Path, label: str) -> Path:
    path = Path(value)
    if not path.is_absolute() or ".." in path.parts:
        raise Refusal(f"{label} must be an absolute path without '..': {value}")
    return path


def safe_path(path: Path) -> None:
    """Reject links, junctions/reparse points and non-directory ancestors."""
    for item in reversed((path, *path.parents)):
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise Refusal(f"symlink/junction/reparse point is not allowed: {item}")
        if item != path and not stat.S_ISDIR(info.st_mode):
            raise Refusal(f"non-directory ancestor: {item}")


@contextmanager
def mutation_lock(home: Path):
    """Serialize the entire receipt read/modify/commit, including rollback.

    Windows uses a named kernel mutex (no lock file or stale-owner deletion).
    POSIX uses flock on a persistent, private per-user temp file; never unlink
    it, since unlinking a live lock inode would allow two independent owners.
    Both locks are released by the OS if the process exits or crashes. This is
    installer serialization only, independent of all native-host guards.
    """
    safe_path(home)
    canonical = os.path.normcase(str(home.resolve()))
    key = digest(canonical.encode("utf-8"))
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        kernel.CreateMutexW.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.WaitForSingleObject.restype = wintypes.DWORD
        kernel.ReleaseMutex.argtypes = [wintypes.HANDLE]
        kernel.ReleaseMutex.restype = wintypes.BOOL
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.CloseHandle.restype = wintypes.BOOL
        # Global names also serialize this user's other Windows sessions that
        # address the same home; creating a mutex needs no global mapping grant.
        handle = kernel.CreateMutexW(None, False, "Global\\AnimationVfxLab-HostInstall-" + key)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        acquired = False
        try:
            result = kernel.WaitForSingleObject(handle, 30000)
            # WAIT_ABANDONED still grants this process the kernel mutex. No
            # receipt/payload is assumed valid; normal preflight runs next.
            if result not in (0, 0x80):
                if result == 0x102:
                    raise Refusal(f"another installer is busy for this home; retry: {home}")
                raise ctypes.WinError(ctypes.get_last_error())
            acquired = True
            yield
        finally:
            if acquired:
                kernel.ReleaseMutex(handle)
            kernel.CloseHandle(handle)
    else:
        import fcntl
        import time
        # macOS temp lives under /var, a system symlink to /private/var. Resolve only the
        # OS temp root; the lock file itself is still checked and opened with O_NOFOLLOW.
        temp_root = Path(os.path.realpath(tempfile.gettempdir()))
        lock_path = temp_root / f"animation-vfx-lab-host-{os.getuid()}-{key}.lock"
        safe_path(lock_path)
        descriptor = os.open(lock_path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            info = os.fstat(descriptor)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or info.st_nlink != 1 or info.st_size != 0 or info.st_mode & 0o077):
                raise Refusal(f"unsafe installer lock file; preserved: {lock_path}")
            deadline = time.monotonic() + 30
            while True:
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise Refusal(f"another installer is busy for this home; retry: {home}")
                    time.sleep(0.05)
            yield
        finally:
            os.close(descriptor)


def regular_bytes(path: Path) -> bytes:
    safe_path(path)
    if not path.is_file():
        raise Refusal(f"required regular file is missing: {path}")
    return path.read_bytes()


def parse_json(raw: bytes, label: object) -> dict:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise Refusal(f"duplicate JSON key in {label}: {key}")
            result[key] = value
        return result
    try:
        value = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise Refusal(f"invalid JSON in {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise Refusal(f"expected JSON object: {label}")
    return value


def allowed(host: str, component: str, *, retired: bool = False) -> set[str]:
    names = ["t3-lab"] if component == "lab" else ["t3-work-assistant"]
    if host == "claude" and component == "t3":
        names += list(T3_SKILLS)
    if retired and component == "lab":
        names.append("animation-vfx-lab")
    return {f"{HOSTS[host]}/{name}/SKILL.md" for name in names}


def retired_t3_pointer(host: str, component: str, key: str) -> bool:
    if (host, component) != ("claude", "t3"):
        return False
    match = re.fullmatch(r"\.claude/skills/(t3-[a-z0-9]+(?:-[a-z0-9]+)*)/SKILL\.md", key)
    return match is not None and digest(match[1].encode("ascii")) in RETIRED_T3_DIGESTS


def allowed_blocks(host: str, component: str) -> set[str]:
    return {CLAUDE_INSTRUCTIONS} if (host, component) == ("claude", "t3") else set()


def relative_key(key: object) -> str:
    if not isinstance(key, str) or "\\" in key or ":" in key:
        raise Refusal(f"unsafe relative path in receipt: {key!r}")
    path = PurePosixPath(key)
    if path.is_absolute() or not path.parts or any(p in ("", ".", "..") for p in key.split("/")):
        raise Refusal(f"unsafe relative path in receipt: {key!r}")
    return key


def source_stamp(files: dict[str, str]) -> str:
    return digest(encoded(files))


def load_receipt(home: Path) -> tuple[dict, bytes | None]:
    path = home / RECEIPT
    safe_path(path)
    if not path.exists():
        return {"schema": SCHEMA, "hosts": {}}, None
    raw = regular_bytes(path)
    value = parse_json(raw, path)
    if set(value) != {"schema", "hosts"} or value["schema"] != SCHEMA or not isinstance(value["hosts"], dict):
        raise Refusal("unsupported or malformed receipt")
    for host, components in value["hosts"].items():
        if host not in HOSTS or not isinstance(components, dict) or not components:
            raise Refusal("unsafe host in receipt")
        for component, entry in components.items():
            if component not in ("lab", "t3") or not isinstance(entry, dict):
                raise Refusal("unsafe component in receipt")
            base = {"root", "sourceHash", "sources", "files", "python"}
            # "blocks" is optional: receipts written before the CLAUDE.md block still load.
            if set(entry) not in (base, base | {"blocks"}):
                raise Refusal("malformed component receipt")
            if "blocks" in entry:
                blocks = entry["blocks"]
                if not isinstance(blocks, dict) or not blocks or not set(blocks) <= allowed_blocks(host, component):
                    raise Refusal("receipt contains a managed block outside the fixed allowlist")
                for key, sha in blocks.items():
                    relative_key(key)
                    if not isinstance(sha, str) or not HEX.fullmatch(sha):
                        raise Refusal("invalid managed block hash in receipt")
            absolute(entry["root"], "receipt root")
            absolute(entry["python"], "receipt python")
            if not isinstance(entry["sources"], dict) or not entry["sources"]:
                raise Refusal("missing source hashes in receipt")
            for key, sha in entry["sources"].items():
                relative_key(key)
                if not isinstance(sha, str) or not HEX.fullmatch(sha):
                    raise Refusal("invalid source hash in receipt")
            if entry["sourceHash"] != source_stamp(entry["sources"]):
                raise Refusal("sourceHash does not match receipt sources")
            if not isinstance(entry["files"], dict) or not entry["files"]:
                raise Refusal("missing owned files in receipt")
            permitted = allowed(host, component, retired=True)
            for key, sha in entry["files"].items():
                relative_key(key)
                if key not in permitted and not retired_t3_pointer(host, component, key):
                    raise Refusal("receipt contains a destination outside the fixed allowlist")
                if not isinstance(sha, str) or not HEX.fullmatch(sha):
                    raise Refusal("invalid payload hash in receipt")
    return value, raw


def overlap(a: Path, b: Path) -> bool:
    return a.is_relative_to(b) or b.is_relative_to(a)


def boundaries(home: Path, roots: list[Path], hosts: list[str], extra: tuple[Path, ...] = ()) -> None:
    """`extra` holds CLAUDE.md only when this run writes or removes its block."""
    safe_path(home)
    if home.exists() and not home.is_dir():
        raise Refusal(f"home is not a directory: {home}")
    targets = [home / RECEIPT.parent] + [home / HOSTS[host] for host in hosts] + list(extra)
    for target in targets:
        safe_path(target)
        for root in roots:
            if overlap(target, root):
                raise Refusal(f"source/target overlap: {root} and {target}")
    for root in roots:
        safe_path(root)


def frontmatter(raw: bytes, path: Path) -> tuple[str, str]:
    """Read only the canonical single-line name/description YAML subset."""
    try:
        lines = raw.decode("utf-8-sig").splitlines()
    except UnicodeError as exc:
        raise Refusal(f"invalid UTF-8 skill: {path}") from exc
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise Refusal(f"missing skill frontmatter: {path}")
    fields = {}
    try:
        closing = lines.index("---", 1)
    except ValueError as exc:
        raise Refusal(f"missing skill frontmatter terminator: {path}") from exc
    for line in lines[1:closing]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, value = line.partition(":")
        if not separator or key not in ("name", "description") or key in fields:
            raise Refusal(f"unsupported/duplicate skill frontmatter: {path}")
        value = value.strip()
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except json.JSONDecodeError as exc:
                raise Refusal(f"unsupported quoted frontmatter: {path}") from exc
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1].replace("''", "'")
        elif value.startswith(("|", ">", "[", "{")):
            raise Refusal(f"multiline/structured skill frontmatter is unsupported: {path}")
        if not isinstance(value, str) or not value or any(ord(c) < 32 for c in value):
            raise Refusal(f"invalid skill frontmatter value: {path}")
        fields[key] = value
    if set(fields) != {"name", "description"}:
        raise Refusal(f"skill name/description required: {path}")
    return fields["name"], fields["description"]


def skill(name: str, description: str, body: str) -> bytes:
    return (f"---\nname: {name}\ndescription: {json.dumps(description, ensure_ascii=False)}\n---\n\n" + body).encode("utf-8")


def collect(root: Path, paths: list[str]) -> dict[str, str]:
    return {key: digest(regular_bytes(root / key)) for key in paths}


def read_instructions(path: Path) -> tuple[bytes | None, str]:
    """Current bytes (None when absent) and UTF-8 text of a shared instructions file."""
    safe_path(path)
    if not path.exists():
        return None, ""
    raw = regular_bytes(path)
    try:
        text = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Refusal(f"instructions file must be UTF-8; preserved: {path}") from exc
    if "\x00" in text:
        raise Refusal(f"instructions file must be UTF-8 text; preserved: {path}")
    return raw, text


def block_span(text: str, path: Path) -> tuple[int, int] | None:
    """Start/end of the one managed block, None when absent; refuse anything ambiguous."""
    starts, ends = text.count(BLOCK_BEGIN), text.count(BLOCK_END)
    if starts != ends or starts > 1:
        raise Refusal(f"malformed or duplicate T3 block markers; preserved: {path}")
    if not starts:
        return None
    first, last = text.index(BLOCK_BEGIN), text.index(BLOCK_END)
    if last < first:
        raise Refusal(f"malformed T3 block markers; preserved: {path}")
    return first, last + len(BLOCK_END)


def block_hash(block: str) -> str:
    """Line-ending independent, so a file's CRLF/LF style does not count as an edit."""
    return digest(block.replace("\r\n", "\n").encode("utf-8"))


def with_block(text: str, block: str, path: Path) -> str:
    """Insert or replace the block in the file's own line ending style."""
    newline = "\r\n" if "\r\n" in text else "\n"
    block = block.replace("\r\n", "\n").replace("\n", newline)
    span = block_span(text, path)
    if span:
        return text[:span[0]] + block + text[span[1]:]
    if not text.lstrip("﻿"):
        # Empty, or only a byte order mark: no separator, so uninstall restores it exactly.
        return text + block + newline
    # One blank line between the user's text and the block. A file without a final
    # line break gets one; uninstall cannot tell it was missing and keeps it.
    separator = newline if text.endswith("\n") else newline * 2
    return text + separator + block + newline


TRAILING_BLANK = re.compile(r"\r?\n(\r?\n)\Z")


def without_block(text: str, span: tuple[int, int]) -> str:
    """Remove the block, the line break after it and the blank line apply put before it.

    Each break is matched in its own style, so a file with mixed endings comes back as it was.
    """
    before, after = text[:span[0]], text[span[1]:]
    if after.startswith("\r\n"):
        after = after[2:]
    elif after.startswith("\n"):
        after = after[1:]
    blank = TRAILING_BLANK.search(before)
    if blank:
        before = before[:blank.start(1)]
    return before + after


def render_block(root: Path, python: Path, t3: Path) -> tuple[str, str]:
    """The Claude instructions block and the digest of the template it came from."""
    template_path = t3 / BLOCK_TEMPLATE
    raw = regular_bytes(template_path)
    try:
        text = raw.decode("utf-8-sig").replace("\r\n", "\n").strip("\n")
    except UnicodeError as exc:
        raise Refusal(f"invalid UTF-8 template: {template_path}") from exc
    if (not text.startswith(BLOCK_BEGIN) or not text.endswith(BLOCK_END)
            or text.count(BLOCK_BEGIN) != 1 or text.count(BLOCK_END) != 1):
        raise Refusal(f"template must be exactly one marked block: {template_path}")
    values = {"{PYTHON}": python, "{LAB_ROOT}": root}
    for token, value in values.items():
        if token not in text:
            raise Refusal(f"template lacks {token}: {template_path}")
        text = text.replace(token, str(value))
    return text, digest(raw)


def prepare(root: Path, python: Path, hosts: list[str], t3: Path | None) -> tuple[dict, dict[str, bytes], dict[str, str]]:
    """Render only pointers and the Claude block. Every source used in rendering is pinned for commit."""
    manifest_path = root / "config/lab-capabilities.json"
    manifest_raw = regular_bytes(manifest_path)
    manifest = parse_json(manifest_raw, manifest_path)
    if manifest.get("schema") != "lab.capabilities/1":
        raise Refusal("unsupported Lab capability manifest schema")
    sources = collect(root, ["AGENTS.md", "config/lab-capabilities.json", "tools/host_setup.py"])
    if sources["config/lab-capabilities.json"] != digest(manifest_raw):
        raise Refusal("Lab source manifest changed while preparing")
    lab = skill("t3-lab", "Use the Lab tools to inspect animation timelines and verify a reference catalog.", f"""# Lab tools

Read `{root / 'AGENTS.md'}`, then `{manifest_path}` and the relevant guide in
`{root / 'workflows/README.md'}`. The Lab guide is `{root / 'README.md'}`.
Run the commands from the source checkout with Python `{python}`.
Set PYTHONUTF8=1 for direct Python calls on Windows.
Use explicit input paths and retain the calling project's instructions.
Verify animation results in the editor or runtime when available.
""")
    components = {}
    payloads = {}
    for host in hosts:
        key = next(iter(allowed(host, "lab")))
        components.setdefault(host, {})["lab"] = {"root": str(root), "sourceHash": source_stamp(sources),
            "sources": sources, "files": {key: digest(lab)}, "python": str(python)}
        payloads[key] = lab
    blocks = {}
    if t3 is None:
        return components, payloads, blocks
    t3_manifest_raw = regular_bytes(t3 / "t3-manifest.json")
    t3_manifest = parse_json(t3_manifest_raw, t3 / "t3-manifest.json")
    names = t3_manifest.get("skills")
    if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
        raise Refusal("T3 manifest skills must be a nonempty list of names")
    if len(set(names)) != len(names) or not set(names) <= set(T3_SKILLS):
        raise Refusal("T3 manifest skills exceed the fixed domain allowlist or repeat")
    t3_sources = collect(t3, ["AGENTS.md", "README.md", "STATE.md", "PLAN.md", "t3-manifest.json"])
    if t3_sources["t3-manifest.json"] != digest(t3_manifest_raw):
        raise Refusal("T3 source manifest changed while preparing")
    domains = {}
    for name in names:
        relative = f".agents/skills/{name}/SKILL.md"
        path = t3 / relative
        raw = regular_bytes(path)
        canonical_name, description = frontmatter(raw, path)
        if canonical_name != name:
            raise Refusal(f"T3 skill name disagrees with manifest: {path}")
        t3_sources[relative] = digest(raw)
        domains[name] = skill(name, description, f"""# Canonical T3 domain pointer

Read `{t3 / 'AGENTS.md'}` and the caller's project instructions first.
Then read and follow the canonical skill: `{path}`.
Resolve every relative reference, script and resource against its canonical skill
directory `{path.parent}`, never against this installed pointer directory.
Use canonical T3 `{t3 / 'README.md'}`, `{t3 / 'STATE.md'}` and `{t3 / 'PLAN.md'}`
as needed. Preserve the calling project's authorization and source ownership.
If this source is missing, report unavailable; never fall back to an installed copy.
""")
    router = skill("t3-work-assistant", "Explicit T3 Work Assistant router: read shared canonical T3 workflow and select its domain skills for art, animation, VFX and technical work.", f"""# Shared canonical T3 router

Canonical T3 root: `{t3}`
Read `{t3 / 'AGENTS.md'}`, `{t3 / 'README.md'}`, `{t3 / 'STATE.md'}` and
`{t3 / 'PLAN.md'}`; inspect `{t3 / 't3-manifest.json'}` for domain skills.
Choose the relevant canonical skill under `{t3 / '.agents/skills'}` and read its
SKILL.md. Resolve its relative references/scripts from that canonical directory.
Use the calling project's instructions and the Lab tools for asset processing.
If the source is unavailable, report that limitation.
""")
    for host in hosts:
        files = {f"{HOSTS[host]}/t3-work-assistant/SKILL.md": router}
        sources = t3_sources
        entry_blocks = {}
        if host == "claude":
            files.update({f"{HOSTS[host]}/{name}/SKILL.md": data for name, data in domains.items()})
            # Only Claude renders the template, so only its receipt pins it.
            text, template_sha = render_block(root, python, t3)
            sources = dict(t3_sources, **{BLOCK_TEMPLATE: template_sha})
            blocks[CLAUDE_INSTRUCTIONS] = text
            entry_blocks = {CLAUDE_INSTRUCTIONS: block_hash(text)}
        components[host]["t3"] = {"root": str(t3), "sourceHash": source_stamp(sources),
            "sources": sources, "files": {key: digest(data) for key, data in files.items()}, "python": str(python)}
        if entry_blocks:
            components[host]["t3"]["blocks"] = entry_blocks
        payloads.update(files)
    return components, payloads, blocks


def readable_document(data: bytes) -> bool:
    try:
        return bool(data.decode("utf-8-sig").strip())
    except UnicodeError:
        return False


def verify_sources(components: dict, notices: list[str] | None = None) -> list[str]:
    """Apply passes no notices list: there every changed source is a finding."""
    findings = []
    for host, entries in components.items():
        for name, entry in entries.items():
            root = Path(entry["root"])
            for key, sha in entry["sources"].items():
                try:
                    data = regular_bytes(root / key)
                    if digest(data) != sha:
                        if notices is not None and key in LIVE_DOCUMENTS and readable_document(data):
                            notices.append(f"live document edited since registration: {host}/{name}: {root / key}")
                        else:
                            findings.append(f"source drift: {host}/{name}: {root / key}")
                except (OSError, Refusal) as exc:
                    findings.append(f"source unavailable: {host}/{name}: {exc}")
    return findings


def registration_differs(previous: dict | None, entry: dict) -> bool:
    """Ignore only content of live documents; source identity must still match."""
    if previous is None or any(previous[key] != entry[key] for key in ("root", "files", "python")):
        return True
    if previous.get("blocks") != entry.get("blocks"):
        return True
    before, now = previous["sources"], entry["sources"]
    return set(before) != set(now) or any(before[key] != now[key] for key in now if key not in LIVE_DOCUMENTS)


def prune_empty(home: Path, selected: dict, receipt_removed: bool) -> list[str]:
    """After a committed uninstall, drop only now-empty folders named by it.

    rmdir refuses a folder with any remaining content. Host skill roots stay.
    """
    folders = {(home / key).parent for entries in selected.values()
               for entry in entries.values() for key in entry["files"]}
    ordered = sorted(folders)
    if receipt_removed:
        ordered += [(home / RECEIPT).parent, (home / RECEIPT).parent.parent]
    removed = []
    for folder in ordered:
        try:
            safe_path(folder)
            folder.rmdir()
        except (OSError, Refusal):
            continue
        removed.append(str(folder))
    return removed


def owned_preflight(home: Path, selected: dict, *, missing_ok: bool) -> None:
    for entries in selected.values():
        for entry in entries.values():
            for key, sha in entry["files"].items():
                path = home / key
                safe_path(path)
                if not path.exists() and missing_ok:
                    continue
                if not path.is_file() or digest(regular_bytes(path)) != sha:
                    raise Refusal(f"owned payload missing or modified; preserved: {path}")
            # Apply may repair a missing block and decides edits against the new block itself,
            # so it does not read CLAUDE.md here (a Lab-only run never opens it).
            if missing_ok:
                continue
            for key, sha in entry.get("blocks", {}).items():
                path = home / key
                _, text = read_instructions(path)
                span = block_span(text, path)
                if span is None or block_hash(text[span[0]:span[1]]) != sha:
                    raise Refusal(f"owned T3 block missing or modified; preserved: {path}")


def mkdirs(path: Path, created: list[Path]) -> None:
    safe_path(path)
    if path.exists():
        if not path.is_dir():
            raise Refusal(f"expected directory: {path}")
        return
    mkdirs(path.parent, created)
    path.mkdir()
    created.append(path)


def atomic_write(path: Path, data: bytes) -> None:
    """Temporary file stays beside its destination; no cross-volume rename."""
    safe_path(path)
    descriptor, name = tempfile.mkstemp(prefix=".lab-install-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists():
            # mkstemp creates 0600; keep the mode a user file such as CLAUDE.md already had.
            os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def transaction(changes: list[tuple[Path, bytes | None, bytes | None]], validate, source_check) -> int:
    """Rollback only this transaction's writes; never overwrite a concurrent edit."""
    created = []
    applied = []
    try:
        validate()
        for path, before, after in changes:
            source_check()
            safe_path(path)
            current = regular_bytes(path) if path.exists() else None
            if current != before:
                raise Refusal(f"destination changed after preflight: {path}")
            applied.append((path, before, after))
            if after is None:
                path.unlink()
            else:
                mkdirs(path.parent, created)
                atomic_write(path, after)
        source_check()
        return len(changes)
    except Exception as exc:
        failed = []
        for path, before, after in reversed(applied):
            try:
                safe_path(path)
                current = regular_bytes(path) if path.exists() else None
                if current == before:
                    continue
                if current != after:
                    raise Refusal("concurrent edit; not overwritten")
                if before is None:
                    path.unlink(missing_ok=True)
                else:
                    atomic_write(path, before)
            except Exception as rollback_exc:
                failed.append({"path": str(path), "error": str(rollback_exc)})
        for directory in reversed(created):
            try:
                safe_path(directory)
                directory.rmdir()
            except Exception as rollback_exc:
                failed.append({"path": str(directory), "error": str(rollback_exc)})
        raise Refusal(json.dumps({"operationError": str(exc), "rollback": "partial" if failed else "complete",
                                  "rollbackFailures": failed}, ensure_ascii=False)) from exc


def run(args: argparse.Namespace) -> dict:
    if args.command in ("apply", "uninstall"):
        with mutation_lock(absolute(args.home, "home")):
            return run_locked(args)
    # Read-only commands neither acquire a mutex nor create a POSIX lock file.
    return run_locked(args)


def run_locked(args: argparse.Namespace) -> dict:
    home = absolute(args.home, "home")
    root = absolute(ROOT, "Lab root")
    python = absolute(args.python, "python")
    hosts = list(HOSTS) if args.host == "both" else [args.host]
    t3 = absolute(args.t3_source, "T3 source") if args.t3_source else None
    receipt, receipt_raw = load_receipt(home)
    selected = {host: receipt["hosts"][host] for host in hosts if host in receipt["hosts"]}
    roots = [root] + ([t3] if t3 else []) + [Path(e["root"]) for entries in selected.values() for e in entries.values()]
    # CLAUDE.md is checked only by runs that write, remove or verify its block, so a
    # Lab-only or Codex-only run is never refused over a user's CLAUDE.md.
    recorded_block = any(entry.get("blocks") for entries in selected.values() for entry in entries.values())
    renders_block = t3 is not None and "claude" in hosts and args.command != "uninstall"
    touches_block = renders_block or (recorded_block and args.command in ("uninstall", "check"))
    extra = (home / CLAUDE_INSTRUCTIONS,) if touches_block else ()
    boundaries(home, roots, hosts, extra)
    updated = copy.deepcopy(receipt)
    changes = []
    preserved = []
    issues = []
    notices = []
    pruned = []
    if args.command == "uninstall":
        owned_preflight(home, selected, missing_ok=False)
        for host, entries in selected.items():
            for entry in entries.values():
                for key in entry["files"]:
                    path = home / key
                    changes.append((path, regular_bytes(path), None))
                for key in entry.get("blocks", {}):
                    path = home / key
                    before, text = read_instructions(path)
                    rest = without_block(text, block_span(text, path))
                    # Nothing left at all: the file held only the block. Any byte left, kept.
                    changes.append((path, before, rest.encode("utf-8") if rest else None))
            del updated["hosts"][host]
        desired = {}
    else:
        if not python.is_file():
            raise Refusal(f"Python executable is missing: {python}")
        safe_path(python)
        desired, payloads, blocks = prepare(root, python, hosts, t3)
        owned_preflight(home, selected, missing_ok=args.command != "check")
        for host in hosts:
            existing = receipt["hosts"].get(host, {})
            for name, entry in desired[host].items():
                previous = existing.get(name)
                if previous:
                    stale = set(previous["files"]) - set(entry["files"])
                    stale |= set(previous.get("blocks", {})) - set(entry.get("blocks", {}))
                    unexpected = sorted(key for key in stale if not retired_t3_pointer(host, name, key))
                    if unexpected:
                        raise Refusal(f"stale owned paths; uninstall the selected host before shrinking {host}/{name}: {unexpected}")
                    if previous["root"] != entry["root"] and (not args.rebind or args.command == "check"):
                        raise Refusal(f"root changed for {host}/{name}; explicit --rebind required")
                    for key in sorted(stale):
                        path = home / key
                        if path.exists():
                            before = regular_bytes(path)
                            if digest(before) != previous["files"][key]:
                                raise Refusal(f"owned payload modified; preserved: {path}")
                            changes.append((path, before, None))
                            if args.command == "check":
                                issues.append(f"retired payload still present: {path}")
                    # The CLAUDE.md block names the Lab root and Python; it moves only with T3.
                    moved = previous["root"] != entry["root"] or previous["python"] != entry["python"]
                    if (name == "lab" and moved and t3 is None and args.command != "check"
                            and existing.get("t3", {}).get("blocks")):
                        raise Refusal(f"the {CLAUDE_INSTRUCTIONS} block names the old Lab root or Python; "
                                      "pass --t3-source so it is updated in the same run")
                if args.command == "check" and registration_differs(previous, entry):
                    issues.append(f"registration/source metadata drift or missing: {host}/{name}")
                for key in entry["files"]:
                    path = home / key
                    safe_path(path)
                    before = regular_bytes(path) if path.exists() else None
                    owned = previous and key in previous["files"]
                    if before is not None and not owned:
                        raise Refusal(f"unowned destination exists; no adoption/overwrite: {path}")
                    if before != payloads[key]:
                        changes.append((path, before, payloads[key]))
                        if args.command == "check":
                            issues.append(f"payload missing or drift: {path}")
                recorded = (previous or {}).get("blocks", {})
                for key, sha in entry.get("blocks", {}).items():
                    path = home / key
                    before, text = read_instructions(path)
                    span = block_span(text, path)
                    current = block_hash(text[span[0]:span[1]]) if span else None
                    if current == sha:
                        continue  # Already current; the file's line endings stay the user's.
                    # Replace only a block this installer wrote.
                    if span and current != recorded.get(key):
                        raise Refusal(f"managed T3 block has local edits; preserved: {path}")
                    after = with_block(text, blocks[key], path).encode("utf-8")
                    if after != before:
                        changes.append((path, before, after))
                        if args.command == "check":
                            issues.append(f"managed block missing or drift: {path}")
                updated["hosts"].setdefault(host, {})[name] = entry
            if "t3" in existing and not t3:
                preserved.append(f"{host}/t3")
        if args.command == "check":
            issues += verify_sources(selected, notices)
    payload_count = len(changes)
    payload_removals = sum(after is None for _, _, after in changes)
    after_receipt = encoded(updated) if updated["hosts"] else None
    if after_receipt != receipt_raw:
        changes.append((home / RECEIPT, receipt_raw, after_receipt))
    if args.command in ("apply", "uninstall"):
        def source_check():
            findings = verify_sources(desired)
            if findings:
                raise Refusal("source changed during apply; " + "; ".join(findings))
        def validate():
            boundaries(home, roots, hosts, extra)
            source_check()
            # All preimages are rechecked together before the first payload write.
            for path, before, _ in changes:
                safe_path(path)
                if (regular_bytes(path) if path.exists() else None) != before:
                    raise Refusal(f"destination changed during preflight: {path}")
        transaction(changes, validate, source_check)
        if args.command == "uninstall":
            pruned = prune_empty(home, selected, after_receipt is None and receipt_raw is not None)
    return {"ok": not issues, "command": args.command, "hosts": hosts, "home": str(home),
        "receipt": str(home / RECEIPT),
        "payloadWrites": payload_count - payload_removals if args.command == "apply" else 0,
        "payloadRemovals": payload_removals if args.command in ("apply", "uninstall") else 0,
        "plannedPayloadChanges": payload_count, "receiptChange": after_receipt != receipt_raw,
        "preservedComponents": preserved, "issues": issues, "notices": notices,
        "removedEmptyFolders": pruned,
        "changes": [{"path": str(p), "action": "remove" if after is None else "write"} for p, _, after in changes],
        "limits": "File registration and one marked CLAUDE.md block. Verify skill discovery in a new host session."}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", default="plan", choices=("plan", "apply", "check", "uninstall"))
    parser.add_argument("--host", choices=("codex", "claude", "both"), default="both")
    parser.add_argument("--home", default=str(Path.home()), help="absolute target home; plan/check never write")
    parser.add_argument("--python", default=sys.executable, help="absolute existing Python executable for the pointer")
    parser.add_argument("--t3-source", help="optional absolute canonical T3 root; omission preserves installed T3")
    parser.add_argument("--rebind", action="store_true", help="explicitly permit canonical root retargeting")
    args = parser.parse_args(argv)
    try:
        if sys.version_info < (3, 11):
            raise Refusal("Python 3.11+ is required")
        result = run(args)
        # ASCII JSON is portable even when Windows redirects stdout using an
        # ANSI code page; Unicode paths round-trip without a post-commit error.
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0 if result["ok"] else 1
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({"ok": False, "command": args.command, "error": str(exc)}, ensure_ascii=True, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
