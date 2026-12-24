"""Tests for the repository scripts. Standard library only."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import re
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import check_hygiene  # noqa: E402
import lab_env  # noqa: E402
import run_tests  # noqa: E402
import t3lab  # noqa: E402


class Environment(unittest.TestCase):
    def test_utf8_and_full_length_temp(self):
        env = lab_env.environment()
        self.assertEqual(env["PYTHONUTF8"], "1")
        if sys.platform == "win32":
            self.assertEqual(env["TEMP"], str(Path(env["TEMP"]).resolve()))
            self.assertEqual(env["TEMP"], env["TMP"])


class Hygiene(unittest.TestCase):
    def errors(self, name: str, data: bytes = b"ok\n") -> list[str]:
        return check_hygiene.inspect(name, data)[0]

    def test_rejects(self):
        for name in ("art/hero.PSD", "x/sample.spine", "lab/work/a.txt", "lab/library/b.json", "a/.env",
                     "id_rsa", "lab/workflows/rig/hero.png", "docs/contributors/shot.jpg"):
            with self.subTest(name):
                self.assertTrue(self.errors(name))

    def test_accepts(self):
        for name in ("lab/tools/a.py", "docs/assets/banner.svg", "lab/docs/work.md", "docs/assets/flow.png", "examples/lantern/images/body.png"):
            with self.subTest(name):
                self.assertEqual(self.errors(name), [])

    def test_secret_is_found_but_not_printed(self):
        token = "ghp_" + "A" * 36
        self.assertEqual(self.errors("a.md", f"one\nkey {token}\n".encode()),
                         ["line 2: looks like a credential"])

    def test_large_file(self):
        large = b"x" * (check_hygiene.MAX_BYTES + 1)
        self.assertTrue(self.errors("a.json", large))
        self.assertTrue(self.errors("docs/assets/flow.png", large))
        self.assertEqual(self.errors("docs/assets/demo.webp", large), [])
        self.assertTrue(self.errors("docs/assets/demo.webp", b"x" * (check_hygiene.MAX_DEMO_BYTES + 1)))

    def test_personal_path_is_a_note(self):
        errors, notes = check_hygiene.inspect("a.md", b"C:/Users/someone/x\nC:/Users/YOUR_USER/x\n")
        self.assertEqual((errors, len(notes)), ([], 1))


class Command(unittest.TestCase):
    def test_discovery(self):
        table = t3lab.commands()
        self.assertIn("lab/doctor", table)
        self.assertIn("t3/validate", table)
        self.assertFalse([key for key in table if "vendor" in key or "/test" in key])

    def test_resolve(self):
        table = t3lab.commands()
        self.assertEqual(t3lab.resolve("motion-study/study", table), "lab/motion-study/study")
        self.assertEqual(t3lab.resolve("doctor.py", table), "lab/doctor")
        with self.assertRaises(SystemExit):
            t3lab.resolve("no-such-command", table)

    def test_list_filter(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(t3lab.cmd_list("doctor"), 0)
        self.assertIn("lab/doctor", out.getvalue())


class Release(unittest.TestCase):
    def test_discovers_release_checks(self):
        t3 = {label for label, _, _ in run_tests.t3_jobs()}
        lab = {label for label, _, _ in run_tests.lab_jobs()}
        self.assertEqual("t3/scripts/test-system.py" in t3, sys.platform == "win32")
        self.assertIn("t3/scripts/test-vfx.py", t3)
        self.assertIn("lab/tools/test_host_setup.py", lab)
        self.assertIn("lab/tools/motion-study/test_study.py", lab)

    def test_version_matches_changelogs_and_lab_manifest(self):
        root = SCRIPTS.parent
        version = (root / "t3/VERSION").read_text(encoding="utf-8").strip()
        for filename in ("CHANGELOG.md", "t3/CHANGELOG.md"):
            text = (root / filename).read_text(encoding="utf-8")
            latest = re.search(r"^## (\d+\.\d+\.\d+)\b", text, re.M)
            self.assertEqual(latest[1] if latest else None, version, filename)
        lab = json.loads((root / "lab/config/lab-capabilities.json").read_text(encoding="utf-8"))
        self.assertEqual(lab["version"], version)


if __name__ == "__main__":
    unittest.main()
