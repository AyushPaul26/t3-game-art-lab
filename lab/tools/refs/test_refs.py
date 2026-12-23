"""Tests for the shared-drive reference catalog."""
from __future__ import annotations

import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refs  # noqa: E402


class RefsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.root = base / "shared"
        (self.root / "sample-game").mkdir(parents=True)
        self.art = self.root / "sample-game" / "leg_rig.png"
        self.art.write_bytes(b"png-bytes")
        self.catalog = base / "repo" / "catalog.json"
        self.common = ["--root", str(self.root), "--catalog", str(self.catalog)]

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            try:
                code = refs.main([*self.common, *args])
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue()

    def test_add_stores_only_relative_path_and_hash(self):
        code, _ = self.run_cli("add", str(self.art), "--teaches", "chân IK", "--tags", "rig, leg", "--game", "sample-game")
        self.assertEqual(0, code)
        entry = json.loads(self.catalog.read_text(encoding="utf-8"))["refs"][0]
        self.assertEqual("sample-game/leg_rig.png", entry["path"])
        self.assertEqual(["leg", "rig"], entry["tags"])
        self.assertNotIn(str(self.root), self.catalog.read_text(encoding="utf-8"))

    def test_list_where_and_verify(self):
        self.run_cli("add", str(self.art), "--teaches", "chân IK")
        self.assertIn("sample-game/leg_rig.png", self.run_cli("list", "ik")[1])
        self.assertIn("0 ref", self.run_cli("list", "coin")[1])
        # macOS temp folders sit behind a symlink (/var -> /private/var); compare resolved paths.
        self.assertEqual(self.art.resolve(), Path(self.run_cli("where", "sample-game/leg_rig.png")[1].strip()).resolve())
        self.assertEqual(0, self.run_cli("verify")[0])

    def test_verify_reports_changed_and_missing(self):
        self.run_cli("add", str(self.art), "--teaches", "x")
        self.art.write_bytes(b"other")
        code, out = self.run_cli("verify")
        self.assertEqual(1, code)
        self.assertIn("đã đổi", out)
        self.art.unlink()
        self.assertIn("thiếu", self.run_cli("verify")[1])

    def test_refuses_file_outside_shared_root(self):
        outside = Path(self.tmp.name) / "local.png"
        outside.write_bytes(b"x")
        code, _ = self.run_cli("add", str(outside), "--teaches", "x")
        self.assertNotEqual(0, code)
        self.assertFalse(self.catalog.exists())

    def test_changed_file_needs_update_flag(self):
        self.run_cli("add", str(self.art), "--teaches", "x")
        self.art.write_bytes(b"v2")
        self.assertNotEqual(0, self.run_cli("add", str(self.art), "--teaches", "x")[0])
        self.assertEqual(0, self.run_cli("add", str(self.art), "--teaches", "x", "--update")[0])
        self.assertEqual(1, len(json.loads(self.catalog.read_text(encoding="utf-8"))["refs"]))

    def test_where_refuses_paths_leaving_the_root(self):
        self.assertNotEqual(0, self.run_cli("where", "../secret.png")[0])

    def test_hostile_catalog_entries_never_touch_the_disk(self):
        # The catalog arrives through pull requests: UNC, backslash, drive and '..' entries stop verify.
        for bad in ("\\\\evil\\share\\a.png", "..\\..\\x.png", "../x.png", "C:/x.png", "/x.png", "a\\b.png"):
            with self.subTest(bad):
                self.catalog.parent.mkdir(parents=True, exist_ok=True)
                self.catalog.write_text(json.dumps({"schema": 1, "refs": [
                    {"path": bad, "sha256": "0", "bytes": 1}]}), encoding="utf-8")
                code, out = self.run_cli("verify")
                self.assertNotEqual(0, code)
                self.assertNotIn("đúng", out)

    def test_quick_verify_and_case_insensitive_where(self):
        self.run_cli("add", str(self.art), "--teaches", "x")
        self.assertIn("1/1", self.run_cli("verify", "--quick")[1])
        self.assertEqual(0, self.run_cli("where", "sample-game/Leg_Rig.png")[0])
        self.art.write_bytes(b"png-byteZ")  # same size, other content
        self.assertEqual(0, self.run_cli("verify", "--quick")[0])
        self.assertEqual(1, self.run_cli("verify")[0])
        self.assertFalse(self.catalog.with_name("catalog.json.tmp").exists())

    def test_root_from_registry(self):
        registry = Path(self.tmp.name) / "libraries.json"
        registry.write_text(json.dumps({"libraries": [{"kind": "unity-vfx", "project": "nope"},
                                                      {"kind": "art-refs", "project": str(self.root)}]}), encoding="utf-8")
        old = {k: os.environ.pop(k, None) for k in ("T3LAB_REFS", "T3_LIBRARIES")}
        os.environ["T3_LIBRARIES"] = str(registry)
        try:
            self.assertEqual(self.root.resolve(), refs.shared_root(None))
        finally:
            os.environ.pop("T3_LIBRARIES", None)
            for k, v in old.items():
                if v is not None:
                    os.environ[k] = v


if __name__ == "__main__":
    unittest.main()
