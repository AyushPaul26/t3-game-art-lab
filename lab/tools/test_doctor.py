"""Exercise Lab capability checks with temporary data on each platform."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import doctor


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="lab kiểm "))).resolve()
        self.manifest = self.root / doctor.MANIFEST
        self.manifest.parent.mkdir()
        self.save({
            "schema": "lab.capabilities/1", "entryInstructions": ["README.md"],
            "capabilities": {"demo": {"workflow": "README.md", "entrypoints": ["main.py"]}},
        })
        for name in ("README.md", "main.py"):
            (self.root / name).touch()

    def save(self, data):
        self.manifest.write_text(json.dumps(data), encoding="utf-8")

    def invoke(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = doctor.main(["--workspace", str(self.root), *args])
        return code, json.loads(out.getvalue())

    def test_ready_and_unicode_workspace(self):
        code, report = self.invoke("--require", "demo")
        self.assertEqual(code, 0)
        self.assertEqual(report["workspace"], str(self.root))
        self.assertTrue(report["capabilities"]["demo"]["dependenciesReady"])

    def test_missing_file_fails_and_names_capability(self):
        (self.root / "main.py").unlink()
        code, report = self.invoke("--require", "demo")
        self.assertEqual(code, 1)
        self.assertEqual(report["required"]["unmet"], ["demo"])
        self.assertEqual(report["capabilities"]["demo"]["missingEntrypoints"], ["main.py"])

    def test_missing_entry_instructions_fail(self):
        (self.root / "README.md").unlink()
        code, report = self.invoke()
        self.assertEqual(code, 1)
        self.assertEqual(report["attention"], ["missing file: README.md"])

    def test_unknown_capability_is_reported(self):
        code, report = self.invoke("--require", "unknown")
        self.assertEqual(code, 2)
        self.assertEqual(report["required"]["unknown"], ["unknown"])

    def test_bad_manifest_and_outside_paths_fail(self):
        self.manifest.write_text("{", encoding="utf-8")
        self.assertEqual(self.invoke()[0], 1)
        self.save({
            "schema": "lab.capabilities/1", "entryInstructions": [],
            "capabilities": {"demo": {"workflow": "README.md", "entrypoints": ["../outside.py"]}},
        })
        code, report = self.invoke()
        self.assertEqual(code, 1)
        self.assertFalse(report["capabilities"])

    def test_repository_manifest_matches_the_tools(self):
        missing, report = doctor.capability_report(doctor.ROOT)
        self.assertFalse(missing)
        self.assertTrue(report)
        for capability in report.values():
            self.assertTrue(capability["dependenciesReady"])


if __name__ == "__main__":
    unittest.main()
