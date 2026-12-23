"""Focused audit checks in disposable temp fixtures; writes evidence to ignored .tmp."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).absolute().parents[1]
# macOS temp paths can start under the system symlink /var.
RUN = Path(tempfile.mkdtemp(prefix='t3-audit-tests-')).resolve()
spec = importlib.util.spec_from_file_location('t3_audit_local', ROOT / 'scripts/audit-local.py')
audit_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8', newline='\n')
    return path


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.fixture = RUN / self.id().rsplit('.', 1)[-1]
        self.source, self.home, self.outside = (self.fixture / name for name in ('source', 'home', 'outside'))
        self.codex = self.home / '.codex'
        self.skill = self.source / '.agents/skills/t3-demo'
        self.installed = self.home / '.agents/skills/t3-demo'
        self.receipt = self.codex / 't3/installation.json'
        self.sentinel = write(self.outside / 'sentinel.txt', 'OUTSIDE: DO NOT READ OR HASH\n')
        write(self.source / 't3-manifest.json', json.dumps({'skills': ['t3-demo'], 'roles': ['qa']}))
        write(self.source / 'VERSION', '1.0.0\n')
        write(self.skill / 'SKILL.md', 'Same authored skill\n')
        write(self.skill / 'different.txt', 'Source version\n')
        write(self.skill / 'source-only.txt', 'Missing locally\n')
        write(self.source / '.codex/agents/qa.toml', 'name = "t3_qa"\n')
        write(self.installed / 'SKILL.md', 'Same authored skill\n')
        write(self.installed / 'different.txt', 'Local change\n')
        write(self.codex / 'agents/t3_qa.toml', 'name = "t3_qa"\n')
        write(self.installed / 'extra.txt', 'Unknown local file\n')
        digest = hashlib.sha256(b'Same authored skill\n').hexdigest()
        write(self.receipt, json.dumps({'version': '1.0.0', 'files': {'skills/t3-demo/SKILL.md': digest}}))
        self.private_files = []
        for relative in ('auth.json', 'config.toml', '.env', 'state.db', 'sessions/a.jsonl', 'memory/a.md'):
            self.private_files.append(write(self.codex / relative, 'PRIVATE: DO NOT READ\n'))
        for relative in ('.env', '.env.local', 'auth.json', 'config.toml', 'state.sqlite', 'sessions/a.jsonl', 'memory/a.md'):
            self.private_files.append(write(self.skill / relative, 'PRIVATE SOURCE: DO NOT READ\n'))
            self.private_files.append(write(self.installed / relative, 'PRIVATE LOCAL: DO NOT READ\n'))
        self.opened, self.scanned = [], []

    def directory_link(self, link, target):
        link.parent.mkdir(parents=True, exist_ok=True)
        if os.name == 'nt':
            result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)],
                                    capture_output=True, timeout=15)
            if result.returncode:
                self.skipTest('Host could not create a Windows directory junction')
        else:
            link.symlink_to(target, target_is_directory=True)

    def file_link(self, link, target):
        link.parent.mkdir(parents=True, exist_ok=True)
        try:
            link.symlink_to(target)
        except OSError as error:
            self.skipTest('File symlink unavailable on this host: ' + type(error).__name__
                          + ' winerror=' + str(getattr(error, 'winerror', None)))

    @contextmanager
    def protected_reads(self):
        original_open, original_scandir = os.open, os.scandir
        private = {os.path.normcase(os.path.realpath(path)) for path in self.private_files}
        outside = os.path.normcase(os.path.realpath(self.outside))

        def guarded_open(path, *args, **kwargs):
            resolved = os.path.normcase(os.path.realpath(path))
            self.assertFalse(resolved == outside or resolved.startswith(outside + os.sep),
                             'Audit attempted to open an outside sentinel through ' + str(path))
            self.assertNotIn(resolved, private, 'Audit attempted to read private content')
            self.opened.append(str(path))
            return original_open(path, *args, **kwargs)

        def guarded_scandir(path):
            resolved = os.path.normcase(os.path.realpath(path))
            self.assertFalse(resolved == outside or resolved.startswith(outside + os.sep),
                             'Audit attempted to traverse an outside directory through ' + str(path))
            self.scanned.append(str(path))
            return original_scandir(path)

        with patch.object(audit_module.os, 'open', guarded_open), patch.object(audit_module.os, 'scandir', guarded_scandir):
            yield

    def audit(self, source=None, home=None, codex=None):
        with self.protected_reads():
            report = audit_module.audit(home or self.home, codex or self.codex, source_root=source or self.source)
        write(self.fixture / 'audit-report.json', json.dumps(report, ensure_ascii=False, indent=2))
        return report

    def row(self, report, key):
        return next(row for row in report['files'] if row['key'] == key)

    def assert_blocked(self, report, blocked_path):
        self.assertTrue(any(issue['state'] == 'blocked' and issue.get('blockedAt') == str(blocked_path)
                            for issue in report['pathIssues']), 'Missing blocked-path evidence: ' + str(blocked_path))

    def test_regular_comparisons_and_private_content(self):
        report = self.audit()
        self.assertEqual(self.row(report, 'skills/t3-demo/SKILL.md')['status'], 'same')
        self.assertEqual(self.row(report, 'skills/t3-demo/SKILL.md')['ownership'], 'recorded-install')
        self.assertEqual(self.row(report, 'skills/t3-demo/different.txt')['status'], 'different')
        self.assertEqual(self.row(report, 'skills/t3-demo/different.txt')['ownership'], 'unknown')
        self.assertEqual(self.row(report, 'skills/t3-demo/source-only.txt')['status'], 'source-only')
        self.assertEqual(report['installedOnly'], ['skills/t3-demo/extra.txt'])
        self.assertEqual(report['pathIssues'], [])
        self.assertTrue(self.opened, 'Read trap must observe ordinary authored files')

    def test_receipt_file_symlink_is_blocked(self):
        self.receipt.unlink()
        self.file_link(self.receipt, self.sentinel)
        report = self.audit()
        self.assertEqual(report['receiptState'], 'blocked')
        self.assertTrue(all(row['ownership'] == 'unknown' for row in report['files']))
        self.assert_blocked(report, self.receipt)

    def test_receipt_parent_junction_is_blocked(self):
        self.directory_link(self.codex / 'linked-receipts', self.outside)
        self.receipt.unlink()
        self.receipt.parent.rmdir()
        self.directory_link(self.receipt.parent, self.outside)
        write(self.outside / 'installation.json', '{"version":"OUTSIDE","files":{}}')
        report = self.audit()
        self.assertEqual(report['receiptState'], 'blocked')
        self.assert_blocked(report, self.receipt.parent)
        self.assertEqual(next(row for row in report['codexTopLevelMetadataOnly'] if row['name'] == 'linked-receipts')['kind'], 'blocked')

    def test_installed_skill_junction_is_blocked(self):
        target = self.home / '.agents/skills/t3-linked'
        self.directory_link(target, self.outside)
        # A second known manifest skill is a junction locally, a regular source directory.
        write(self.source / 't3-manifest.json', json.dumps({'skills': ['t3-demo', 't3-linked'], 'roles': ['qa']}))
        write(self.source / '.agents/skills/t3-linked/SKILL.md', 'Known skill\n')
        write(self.outside / 'SKILL.md', 'OUTSIDE skill\n')
        report = self.audit()
        row = self.row(report, 'skills/t3-linked/SKILL.md')
        self.assertEqual((row['status'], row['targetState'], row['targetHash']), ('blocked', 'blocked', None))
        self.assert_blocked(report, target)

    def test_installed_file_symlink_is_blocked(self):
        target = self.installed / 'SKILL.md'
        target.unlink()
        self.file_link(target, self.sentinel)
        report = self.audit()
        self.assertEqual(self.row(report, 'skills/t3-demo/SKILL.md')['status'], 'blocked')
        self.assert_blocked(report, target)

    def test_source_file_symlink_is_blocked(self):
        source = self.skill / 'SKILL.md'
        source.unlink()
        self.file_link(source, self.sentinel)
        report = self.audit()
        row = self.row(report, 'skills/t3-demo/SKILL.md')
        self.assertEqual((row['status'], row['sourceHash']), ('blocked', None))
        self.assert_blocked(report, source)

    def test_source_directory_junction_is_blocked(self):
        source = self.source / '.agents/skills/t3-linked'
        self.directory_link(source, self.outside)
        write(self.source / 't3-manifest.json', json.dumps({'skills': ['t3-demo', 't3-linked'], 'roles': ['qa']}))
        report = self.audit()
        self.assert_blocked(report, source)
        self.assertFalse(any(row['key'].startswith('skills/t3-linked/') for row in report['files']))

    def test_parent_home_junction_is_blocked(self):
        linked_home = self.fixture / 'linked-home'
        self.directory_link(linked_home, self.outside)
        report = self.audit(home=linked_home, codex=linked_home / '.codex')
        self.assertTrue(all(row['status'] == 'blocked' for row in report['files']))
        self.assertEqual(report['receiptState'], 'blocked')
        self.assert_blocked(report, linked_home)

    def test_source_parent_junction_is_blocked(self):
        linked_source = self.fixture / 'linked-source'
        self.directory_link(linked_source, self.outside)
        report = self.audit(source=linked_source)
        self.assertEqual(report['sourceManifestState'], 'blocked')
        self.assertEqual(report['sourceVersion'], 'unavailable')
        self.assert_blocked(report, linked_source)

    def test_unknown_installed_junction_is_reported_without_traversal(self):
        link = self.home / '.agents/skills/t3-unknown'
        self.directory_link(link, self.outside)
        report = self.audit()
        self.assertIn('skills/t3-unknown', report['installedOnly'])
        self.assert_blocked(report, link)

    def test_unknown_broken_file_symlink_is_reported(self):
        link = self.installed / 'unknown.txt'
        self.file_link(link, self.outside / 'missing.txt')
        report = self.audit()
        self.assertIn('skills/t3-demo/unknown.txt', report['installedOnly'])
        self.assert_blocked(report, link)

    def test_broken_known_symlink_is_not_source_only(self):
        target = self.installed / 'SKILL.md'
        target.unlink()
        self.file_link(target, self.outside / 'missing.txt')
        report = self.audit()
        self.assertEqual(self.row(report, 'skills/t3-demo/SKILL.md')['status'], 'blocked')
        self.assert_blocked(report, target)

    def test_broken_directory_link_is_not_source_only(self):
        destination = self.outside / 'removed-directory'
        destination.mkdir()
        link = self.home / '.agents/skills/t3-broken'
        self.directory_link(link, destination)
        destination.rmdir()
        write(self.source / 't3-manifest.json', json.dumps({'skills': ['t3-demo', 't3-broken'], 'roles': ['qa']}))
        write(self.source / '.agents/skills/t3-broken/SKILL.md', 'Known source\n')
        report = self.audit()
        self.assertEqual(self.row(report, 'skills/t3-broken/SKILL.md')['status'], 'blocked')
        self.assert_blocked(report, link)

    def test_receipt_reparse_metadata_is_blocked_before_open(self):
        # Exercises file reparse handling even on Windows without symlink privilege.
        original_lstat = os.lstat
        self.private_files.append(self.receipt)

        def reparse(path, *args, **kwargs):
            info = original_lstat(path, *args, **kwargs)
            if Path(path) == self.receipt:
                return SimpleNamespace(st_mode=info.st_mode,
                                       st_file_attributes=audit_module.REPARSE_POINT)
            return info

        with patch.object(audit_module.os, 'lstat', reparse):
            report = self.audit()
        self.assertEqual(report['receiptState'], 'blocked')
        self.assert_blocked(report, self.receipt)

    def test_source_manifest_reparse_metadata_is_blocked_before_open(self):
        manifest = self.source / 't3-manifest.json'
        original_lstat = os.lstat
        self.private_files.append(manifest)

        def reparse(path, *args, **kwargs):
            info = original_lstat(path, *args, **kwargs)
            if Path(path) == manifest:
                return SimpleNamespace(st_mode=info.st_mode,
                                       st_file_attributes=audit_module.REPARSE_POINT)
            return info

        with patch.object(audit_module.os, 'lstat', reparse):
            report = self.audit()
        self.assertEqual(report['sourceManifestState'], 'blocked')
        self.assert_blocked(report, manifest)

    def test_private_source_reparse_does_not_trigger_private_target_read(self):
        private_source = self.skill / '.env'
        original_lstat = os.lstat

        def reparse(path, *args, **kwargs):
            info = original_lstat(path, *args, **kwargs)
            if Path(path) == private_source:
                return SimpleNamespace(st_mode=info.st_mode,
                                       st_file_attributes=audit_module.REPARSE_POINT)
            return info

        with patch.object(audit_module.os, 'lstat', reparse):
            report = self.audit()
        self.assert_blocked(report, private_source)
        self.assertFalse(any(row['key'].endswith('/.env') for row in report['files']))

    def test_invalid_receipt_is_unreadable_without_crash(self):
        write(self.receipt, '{invalid json')
        report = self.audit()
        self.assertEqual(report['receiptState'], 'unreadable')
        self.assertTrue(any(issue['reason'] == 'invalid-json-object' for issue in report['pathIssues']))
        self.assertEqual(self.row(report, 'skills/t3-demo/SKILL.md')['status'], 'same')

    def test_permission_error_is_not_source_only(self):
        target = self.installed / 'SKILL.md'
        original_lstat = os.lstat

        def denied(path, *args, **kwargs):
            if Path(path) == target:
                raise PermissionError('Fixture denial')
            return original_lstat(path, *args, **kwargs)

        with patch.object(audit_module.os, 'lstat', denied):
            report = self.audit()
        self.assertEqual(self.row(report, 'skills/t3-demo/SKILL.md')['status'], 'unreadable')
        self.assertTrue(any(issue['reason'] == 'PermissionError' for issue in report['pathIssues']))


def main():
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(AuditTests))
    report = {'testsRun': result.testsRun,
              'passed': result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped),
              'failures': len(result.failures), 'errors': len(result.errors),
              'skipped': [{'test': test.id(), 'reason': reason} for test, reason in result.skipped],
              'evidenceRoot': str(RUN),
              'notVerified': ['Atomic behavior during concurrent filesystem replacement',
                              'Other operating systems and filesystem providers']}
    write(ROOT / '.tmp/test-audit-results.json', json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
