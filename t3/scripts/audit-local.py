"""Read-only T3 hash inventory; unrelated local files receive metadata checks only."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys


# Do not resolve: the source checkout and its parents must pass the same link guard.
ROOT = Path(os.path.abspath(__file__)).parents[1]
REPARSE_POINT = getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)
PRIVATE_NAMES = {'auth', 'config', 'sessions', 'session', 'memory', 'memories',
                 'history', 'databases', 'credentials', 'secrets'}


def absolute(path: Path) -> Path:
    """Keep parent components visible so a link cannot disappear through '..'."""
    return path if path.is_absolute() else Path.cwd() / path


def private_content(path: Path) -> bool:
    for part in path.parts:
        name = part.lower()
        if (name in PRIVATE_NAMES or name.split('.')[0] in PRIVATE_NAMES
                or name == '.env' or name.startswith('.env.')
                or name.endswith(('.db', '.sqlite', '.sqlite3', '.db-wal', '.db-shm',
                                   '.sqlite-wal', '.sqlite-shm'))):
            return True
    return False


class Inventory:
    def __init__(self):
        self.issues = []
        self._reported = set()

    def issue(self, path, operation, state, reason, blocked_at=None):
        row = {'path': str(path), 'operation': operation, 'state': state, 'reason': reason}
        if blocked_at is not None:
            row['blockedAt'] = str(blocked_at)
        identity = tuple(row.items())
        if identity not in self._reported:
            self._reported.add(identity)
            self.issues.append(row)
        return state, None

    def inspect(self, path, operation, kind=None):
        """Use lstat on every ancestor, including broken links and Windows junctions."""
        path = absolute(path)
        current = Path(path.anchor)
        parts = path.parts[1:]
        for part in (None, *parts):
            if part is not None:
                if part == '..':
                    return self.issue(path, operation, 'blocked', 'parent-component', current)
                current /= part
            try:
                info = os.lstat(current)
            except FileNotFoundError:
                return 'missing', None
            except OSError as error:
                return self.issue(path, operation, 'unreadable', type(error).__name__, current)
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & REPARSE_POINT:
                return self.issue(path, operation, 'blocked', 'link-or-reparse-point', current)
            if current != path and not stat.S_ISDIR(info.st_mode):
                return self.issue(path, operation, 'unsupported', 'parent-not-directory', current)
        if kind == 'file' and not stat.S_ISREG(info.st_mode):
            return self.issue(path, operation, 'unsupported', 'not-regular-file')
        if kind == 'directory' and not stat.S_ISDIR(info.st_mode):
            return self.issue(path, operation, 'unsupported', 'not-directory')
        return 'ok', info

    def read(self, path, operation):
        state, expected = self.inspect(path, operation, 'file')
        if state != 'ok':
            return state, None
        descriptor = None
        try:
            flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
            descriptor = os.open(path, flags)
            opened = os.fstat(descriptor)
            # A second check and handle identity check reject replacement before reading.
            state, _ = self.inspect(path, operation, 'file')
            if state != 'ok':
                return state, None
            if (opened.st_dev, opened.st_ino) != (expected.st_dev, expected.st_ino):
                return self.issue(path, operation, 'blocked', 'changed-during-open')
            chunks = []
            while chunk := os.read(descriptor, 1024 * 1024):
                chunks.append(chunk)
            return 'ok', b''.join(chunks)
        except OSError as error:
            return self.issue(path, operation, 'unreadable', type(error).__name__)
        finally:
            if descriptor is not None:
                os.close(descriptor)

    def json_file(self, path, operation):
        state, content = self.read(path, operation)
        if state != 'ok':
            return state, {}
        try:
            value = json.loads(content.decode('utf-8-sig'))
            if not isinstance(value, dict):
                raise ValueError('Expected object')
            return 'ok', value
        except (ValueError, UnicodeError):
            self.issue(path, operation, 'unreadable', 'invalid-json-object')
            return 'unreadable', {}

    def children(self, directory, operation):
        state, _ = self.inspect(directory, operation, 'directory')
        if state != 'ok':
            return []
        try:
            with os.scandir(directory) as entries:
                return sorted((Path(entry.path) for entry in entries), key=lambda p: p.name)
        except OSError as error:
            self.issue(directory, operation, 'unreadable', type(error).__name__)
            return []

    def tree(self, directory, operation):
        """Yield leaf metadata, never recurse into a link or private/cache directory."""
        for path in self.children(directory, operation):
            relative = path.relative_to(directory)
            state, info = self.inspect(path, operation)
            # Report unsafe metadata even for excluded names, but never pair them
            # with (and accidentally read) a regular private file in the other tree.
            if path.name == '__pycache__' or path.suffix == '.pyc' or private_content(relative):
                continue
            if state != 'ok':
                yield path, state
            elif stat.S_ISDIR(info.st_mode):
                yield from self.tree(path, operation)
            else:
                yield path, 'ok'


def audit(home: Path, codex: Path, *, source_root: Path = ROOT):
    home, codex, source_root = map(absolute, (home, codex, source_root))
    inventory = Inventory()
    manifest_state, manifest = inventory.json_file(source_root / 't3-manifest.json', 'source-manifest')
    skills, roles = manifest.get('skills', []), manifest.get('roles', [])
    if (not isinstance(skills, list) or not isinstance(roles, list)
            or any(not isinstance(n, str) or not re.fullmatch(r't3-[a-z0-9-]+', n) for n in skills)
            or any(not isinstance(n, str) or not re.fullmatch(r'[a-z0-9_]+', n) for n in roles)):
        inventory.issue(source_root / 't3-manifest.json', 'source-manifest', 'blocked', 'invalid-identities')
        manifest_state, skills, roles = 'blocked', [], []
    pairs = []
    for name in skills:
        source = source_root / '.agents/skills' / name
        state, _ = inventory.inspect(source, 'source-inventory', 'directory')
        if state != 'ok':
            inventory.issue(source, 'source-inventory', state, 'unavailable-source-directory')
            continue
        for path, _ in inventory.tree(source, 'source-inventory'):
            relative = path.relative_to(source)
            pairs.append(('skills/' + name + '/' + relative.as_posix(), path,
                          home / '.agents/skills' / name / relative))
    for name in roles:
        pairs.append(('agents/t3_' + name + '.toml', source_root / '.codex/agents' / (name + '.toml'),
                      codex / 'agents' / ('t3_' + name + '.toml')))

    receipt_path = codex / 't3/installation.json'
    receipt_state, receipt = inventory.json_file(receipt_path, 'installed-receipt')
    receipt_files = receipt.get('files', {})
    if not isinstance(receipt_files, dict):
        inventory.issue(receipt_path, 'installed-receipt', 'unreadable', 'invalid-files-object')
        receipt_state, receipt, receipt_files = 'unreadable', {}, {}
    rows = []
    for key, source, target in pairs:
        source_state, source_bytes = inventory.read(source, 'source-hash')
        target_state, target_bytes = inventory.read(target, 'installed-hash')
        source_hash = hashlib.sha256(source_bytes).hexdigest() if source_state == 'ok' else None
        target_hash = hashlib.sha256(target_bytes).hexdigest() if target_state == 'ok' else None
        states = {source_state, target_state}
        if 'blocked' in states:
            status = 'blocked'
        elif 'unreadable' in states:
            status = 'unreadable'
        elif 'unsupported' in states:
            status = 'unsupported'
        elif source_state == 'missing':
            status = 'missing-source'
        elif target_state == 'missing':
            status = 'source-only'
        else:
            status = 'same' if source_hash == target_hash else 'different'
        ownership = 'recorded-install' if target_hash and receipt_files.get(key) == target_hash else 'unknown'
        rows.append({'key': key, 'status': status, 'ownership': ownership,
                     'sourceState': source_state, 'targetState': target_state,
                     'sourceHash': source_hash, 'targetHash': target_hash})

    known = {key for key, _, _ in pairs}
    extras = set()
    skill_root = home / '.agents/skills'
    for skill in inventory.children(skill_root, 'installed-inventory'):
        if not skill.name.startswith('t3-'):
            continue
        state, info = inventory.inspect(skill, 'installed-inventory')
        if state != 'ok':
            if skill.name not in skills:
                extras.add('skills/' + skill.name)
            continue
        if stat.S_ISDIR(info.st_mode):
            for path, _ in inventory.tree(skill, 'installed-inventory'):
                key = 'skills/' + path.relative_to(skill_root).as_posix()
                if key not in known and '.backup-' not in path.name:
                    extras.add(key)
        elif 'skills/' + skill.name not in known:
            extras.add('skills/' + skill.name)
    for path in inventory.children(codex / 'agents', 'installed-agent-inventory'):
        if path.match('t3_*.toml'):
            inventory.inspect(path, 'installed-agent-inventory', 'file')
            if 'agents/' + path.name not in known:
                extras.add('agents/' + path.name)

    metadata = []
    for path in inventory.children(codex, 'codex-metadata'):
        state, info = inventory.inspect(path, 'codex-metadata')
        kind = ('directory' if stat.S_ISDIR(info.st_mode) else 'file') if state == 'ok' else state
        metadata.append({'name': path.name, 'kind': kind,
                         'bytes': info.st_size if state == 'ok' and stat.S_ISREG(info.st_mode) else None})
    other_skills = []
    for directory in (home / '.codex/skills', skill_root):
        for path in inventory.children(directory, 'skill-directory-names'):
            state, info = inventory.inspect(path, 'skill-directory-names')
            if state == 'ok' and stat.S_ISDIR(info.st_mode):
                other_skills.append({'root': str(directory), 'name': path.name})
    version_state, version_bytes = inventory.read(source_root / 'VERSION', 'source-version')
    try:
        source_version = version_bytes.decode('utf-8-sig').strip() if version_state == 'ok' else 'unavailable'
    except UnicodeError:
        inventory.issue(source_root / 'VERSION', 'source-version', 'unreadable', 'invalid-utf8')
        source_version = 'unavailable'
    return {
        'observedUtc': datetime.now(timezone.utc).isoformat(), 'sourceRoot': str(source_root),
        'userHome': str(home), 'codexHome': str(codex), 'sourceVersion': source_version,
        'sourceManifestState': manifest_state, 'receiptState': receipt_state,
        'receiptVersion': receipt.get('version', 'none'), 'files': rows,
        'installedOnly': sorted(extras), 'pathIssues': inventory.issues,
        'skillDirectoryNamesOnly': other_skills, 'codexTopLevelMetadataOnly': metadata,
        'classification': {'portable': 'owned T3 source only',
                           'preserve': 'auth,config,history,memory,databases,sessions,worktrees and project outputs',
                           'reviewLater': 'unreferenced backups and cache only after identifying owner and supported cleanup method'},
        'notes': ['No config/auth/env/database/session/memory content was read.',
                  'Links, reparse points and their descendants are blocked, including broken links.',
                  'Missing, blocked and unreadable paths are separate states; see pathIssues.',
                  'This is a local snapshot, not an atomic audit of a concurrently changing filesystem.',
                  'Disk size does not prove context load, prompt injection or latency.',
                  'Different is not automatically wrong; unknown local edits require review.',
                  'No cleanup or file deletion performed.']}


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', type=Path, default=Path.home())
    parser.add_argument('--codex-home', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    codex = args.codex_home or (args.home / '.codex' if args.home != Path.home() else
                               Path(os.environ.get('CODEX_HOME', str(args.home / '.codex'))))
    report = audit(args.home, codex)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        # Output is an explicit user write, but must not traverse a link either.
        guard = Inventory()
        state, _ = guard.inspect(args.output, 'report-output')
        if state not in ('ok', 'missing'):
            raise SystemExit('Unsafe or unreadable report output path')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        state, _ = guard.inspect(args.output, 'report-output')
        if state not in ('ok', 'missing'):
            raise SystemExit('Unsafe or unreadable report output path')
        args.output.write_text(rendered, encoding='utf-8')
    statuses = ('same', 'source-only', 'different', 'blocked', 'unreadable', 'unsupported', 'missing-source')
    counts = {status: sum(row['status'] == status for row in report['files']) for status in statuses}
    print(json.dumps({'counts': counts, 'installedOnly': report['installedOnly'],
                      'receiptState': report['receiptState'], 'receiptVersion': report['receiptVersion'],
                      'pathIssueCount': len(report['pathIssues']),
                      'report': str(args.output) if args.output else report}, ensure_ascii=False))
