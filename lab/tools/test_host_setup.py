"""Receipt lifecycle and destructive-boundary tests; no real host home is used."""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import host_setup as host


class HostSetupTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="lab host kiểm ")
        self.addCleanup(self.temporary.cleanup)
        # macOS may return temporary paths under the /var symlink.
        self.base = Path(self.temporary.name).resolve()
        self.python = str(Path(sys.executable).resolve())
        self.root = self.base / "Lab nguồn space"
        (self.root / "tools").mkdir(parents=True)
        (self.root / "config").mkdir()
        shutil.copy2(Path(host.__file__), self.root / "tools/host_setup.py")
        (self.root / "AGENTS.md").write_text("# Fixture canonical agreements\n", encoding="utf-8")
        self.manifest = self.root / "config/lab-capabilities.json"
        self.manifest.write_text('{"schema":"lab.capabilities/1","capabilities":[]}', encoding="utf-8")
        self.home = self.base / "Home người dùng space"
        self.t3 = self.base / "T3 nguồn"
        self.t3.mkdir()
        for name in ("AGENTS.md", "README.md", "STATE.md", "PLAN.md"):
            (self.t3 / name).write_text("# Fixture " + name, encoding="utf-8")
        (self.t3 / "t3-manifest.json").write_text(json.dumps({"skills": list(host.T3_SKILLS)}), encoding="utf-8")
        for name in host.T3_SKILLS:
            directory = self.t3 / ".agents/skills" / name
            directory.mkdir(parents=True)
            (directory / "SKILL.md").write_text(
                f'---\nname: {name}\ndescription: "Canonical {name}: Unicode kỹ thuật"\n---\n[ref](references/test.md)\n', encoding="utf-8")
        # Use the actual instructions template.
        (self.t3 / "templates").mkdir()
        shutil.copy2(Path(host.__file__).resolve().parents[2] / "t3" / host.BLOCK_TEMPLATE, self.t3 / host.BLOCK_TEMPLATE)

    def cli(self, command=None, *options, root=None, expected=0):
        arguments = [self.python, str((root or self.root) / "tools/host_setup.py")]
        if command:
            arguments.append(command)
        arguments += ["--home", str(self.home), "--python", self.python, *map(str, options)]
        result = subprocess.run(arguments, capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(expected, result.returncode, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def receipt(self):
        return json.loads((self.home / host.RECEIPT).read_text(encoding="utf-8"))

    def payload(self, name="t3-lab", target="codex"):
        return self.home / host.HOSTS[target] / name / "SKILL.md"

    def snapshot(self, directory=None):
        directory = directory or self.home
        if not directory.exists():
            return None
        return {str(p.relative_to(directory)): ("dir" if p.is_dir() else p.read_bytes(), p.stat().st_mtime_ns)
                for p in directory.rglob("*")}

    def local_module(self):
        spec = importlib.util.spec_from_file_location("fixture_host", self.root / "tools/host_setup.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def arguments(self, command="apply", **kwargs):
        return argparse.Namespace(command=command, home=str(self.home), host="both", python=self.python,
                                  t3_source=None, rebind=False, **kwargs)

    def test_default_plan_and_check_do_not_create_home(self):
        plan = self.cli()
        self.assertEqual(2, plan["plannedPayloadChanges"])
        self.assertFalse(self.home.exists())
        check = self.cli("check", expected=1)
        self.assertFalse(check["ok"])
        self.assertFalse(self.home.exists())

    def test_both_idempotent_second_apply_zero_writes(self):
        result = self.cli("apply")
        self.assertEqual(2, result["payloadWrites"])
        before = self.snapshot()
        result = self.cli("apply")
        self.assertEqual(0, result["payloadWrites"])
        self.assertFalse(result["receiptChange"])
        self.assertEqual(before, self.snapshot())
        self.cli("check")
        self.assertEqual(before, self.snapshot())

    def test_each_host_independent_unicode_home(self):
        base_home = self.home
        for target in ("codex", "claude"):
            self.home = base_home / target
            self.cli("apply", "--host", target, "--t3-source", self.t3)
            self.cli("check", "--host", target, "--t3-source", self.t3)
            self.assertEqual({target}, set(self.receipt()["hosts"]))
            other = "claude" if target == "codex" else "codex"
            self.assertFalse((self.home / host.HOSTS[other]).exists())
            before = self.snapshot()
            self.cli("plan", "--host", target, "--t3-source", self.t3)
            self.assertEqual(before, self.snapshot())
            self.cli("uninstall", "--host", target)

    def test_both_then_codex_preserves_claude_receipt_and_payload(self):
        self.cli("apply")
        before = self.receipt()["hosts"]["claude"]
        payload = self.payload(target="claude").read_bytes()
        self.manifest.write_text('{"schema":"lab.capabilities/1","new":true}', encoding="utf-8")
        self.cli("apply", "--host", "codex")
        self.assertEqual(before, self.receipt()["hosts"]["claude"])
        self.assertEqual(payload, self.payload(target="claude").read_bytes())
        self.cli("check", "--host", "claude", expected=1)

    def test_with_t3_then_omission_preserves_t3_and_old_codex_domains(self):
        preexisting = self.payload("t3-help")
        preexisting.parent.mkdir(parents=True)
        preexisting.write_text("user existing Codex domain", encoding="utf-8")
        result = self.cli("apply", "--t3-source", self.t3)
        # Two Lab pointers, two routers, one pointer per Claude domain and the CLAUDE.md block.
        self.assertEqual(5 + len(host.T3_SKILLS), result["payloadWrites"])
        before = copy.deepcopy(self.receipt())
        self.cli("apply", "--host", "codex")
        self.assertEqual(before, self.receipt())
        self.assertEqual("user existing Codex domain", preexisting.read_text(encoding="utf-8"))
        self.cli("check")
        data = self.payload("t3-help", "claude").read_text(encoding="utf-8")
        self.assertIn("Canonical t3-help: Unicode kỹ thuật", data)
        self.assertIn(str(self.t3 / ".agents/skills/t3-help"), data)

    def test_partial_uninstall_preserves_other_host_and_foreign_files(self):
        self.cli("apply", "--t3-source", self.t3)
        foreign = self.payload("unrelated")
        foreign.parent.mkdir()
        foreign.write_text("foreign", encoding="utf-8")
        claude = self.receipt()["hosts"]["claude"]
        self.cli("uninstall", "--host", "codex")
        self.assertEqual({"claude": claude}, self.receipt()["hosts"])
        self.assertFalse(self.payload().exists())
        self.assertTrue(self.payload(target="claude").exists())
        self.assertEqual("foreign", foreign.read_text(encoding="utf-8"))
        self.cli("uninstall", "--host", "claude")
        self.assertFalse((self.home / host.RECEIPT).exists())
        self.assertTrue(foreign.exists())

    def test_foreign_even_identical_refuses_before_any_mutation(self):
        self.cli("apply", "--host", "claude")
        foreign = self.payload()
        foreign.parent.mkdir(parents=True)
        foreign.write_bytes(self.payload(target="claude").read_bytes())
        before = self.snapshot()
        error = self.cli("apply", expected=2)
        self.assertIn("unowned", error["error"])
        self.assertEqual(before, self.snapshot())

    def test_modified_owned_refuses_apply_and_uninstall_without_mutation(self):
        self.cli("apply")
        self.payload(target="claude").write_text("user change", encoding="utf-8")
        before = self.snapshot()
        for command in ("plan", "apply", "check", "uninstall"):
            self.cli(command, expected=2)
            self.assertEqual(before, self.snapshot())

    def test_missing_owned_can_be_repaired_apply_but_not_uninstalled(self):
        self.cli("apply")
        self.payload().unlink()
        self.cli("uninstall", expected=2)
        self.cli("check", expected=2)
        self.cli("apply")
        self.cli("check")

    def test_receipt_unsafe_destinations_and_sources_refuse(self):
        self.cli("apply")
        receipt = self.receipt()
        receipt_path = self.home / host.RECEIPT
        for key in ("../outside", "/absolute/SKILL.md", "C:/escape", ".agents/skills/t3-help/SKILL.md", ".agents/skills/t3-lab/../SKILL.md"):
            tampered = copy.deepcopy(receipt)
            entry = tampered["hosts"]["codex"]["lab"]
            entry["files"] = {key: "a" * 64}
            receipt_path.write_text(json.dumps(tampered), encoding="utf-8")
            before = self.snapshot()
            self.cli("uninstall", expected=2)
            self.assertEqual(before, self.snapshot())
        tampered = copy.deepcopy(receipt)
        entry = tampered["hosts"]["codex"]["lab"]
        entry["sources"] = {"../outside": "a" * 64}
        entry["sourceHash"] = host.source_stamp(entry["sources"])
        receipt_path.write_text(json.dumps(tampered), encoding="utf-8")
        self.cli("apply", expected=2)

    def test_duplicate_receipt_key_refused(self):
        self.cli("apply")
        (self.home / host.RECEIPT).write_text('{"schema":"lab.host-install/1","schema":"lab.host-install/1","hosts":{}}', encoding="utf-8")
        before = self.snapshot()
        self.cli("apply", expected=2)
        self.assertEqual(before, self.snapshot())

    def test_moved_lab_requires_explicit_rebind_and_uninstall_works_missing_root(self):
        self.cli("apply")
        moved = self.base / "Moved Lab"
        self.root.rename(moved)
        self.cli("check", root=moved, expected=2)
        before = self.snapshot()
        self.cli("apply", root=moved, expected=2)
        self.assertEqual(before, self.snapshot())
        self.cli("apply", "--rebind", root=moved)
        self.cli("check", root=moved)
        self.assertIn(str(moved), self.payload().read_text(encoding="utf-8"))
        # Uninstall does not need a live canonical T3 source.
        self.cli("apply", "--t3-source", self.t3, root=moved)
        shutil.rmtree(self.t3)
        self.cli("uninstall", root=moved)

    def test_t3_retarget_requires_rebind(self):
        self.cli("apply", "--t3-source", self.t3)
        moved = self.base / "T3 moved"
        self.t3.rename(moved)
        self.cli("apply", "--t3-source", moved, expected=2)
        self.cli("apply", "--t3-source", moved, "--rebind")
        self.cli("check", "--t3-source", moved)

    def test_manifest_shrink_refuses_and_retains_all_ownership(self):
        self.cli("apply", "--t3-source", self.t3)
        (self.t3 / "t3-manifest.json").write_text(json.dumps({"skills": ["t3-help"]}), encoding="utf-8")
        before = self.snapshot()
        result = self.cli("apply", "--t3-source", self.t3, expected=2)
        self.assertIn("stale owned paths", result["error"])
        self.assertEqual(before, self.snapshot())

    def test_retired_names_in_receipt_uninstall_then_apply(self):
        # An install made before the Lab pointer rename.
        self.cli("apply", "--t3-source", self.t3)
        receipt = self.receipt()
        renames = {"t3-lab": "animation-vfx-lab"}
        for entries in receipt["hosts"].values():
            for entry in entries.values():
                for key in list(entry["files"]):
                    folder = key.split("/")[-2]
                    if folder in renames:
                        old = key.replace(f"/{folder}/", f"/{renames[folder]}/")
                        (self.home / old).parent.mkdir(parents=True)
                        (self.home / key).replace(self.home / old)
                        (self.home / key).parent.rmdir()
                        entry["files"][old] = entry["files"].pop(key)
        (self.home / host.RECEIPT).write_text(json.dumps(receipt), encoding="utf-8")
        before = self.snapshot()
        result = self.cli("apply", "--t3-source", self.t3, expected=2)
        self.assertIn("stale owned paths", result["error"])
        self.assertEqual(before, self.snapshot())
        self.cli("uninstall")
        for target in host.HOSTS:
            for name in renames.values():
                self.assertFalse(self.payload(name, target).exists())
        self.cli("apply", "--t3-source", self.t3)
        for target in host.HOSTS:
            self.assertTrue(self.payload("t3-lab", target).is_file())
        self.assertTrue(self.payload("t3-animation-fundamentals", "claude").is_file())
        self.cli("check")

    def test_upgrade_removes_only_unedited_retired_t3_pointer(self):
        self.cli("apply", "--t3-source", self.t3)
        name = "t3-fixture-retired"
        relative = f"{host.HOSTS['claude']}/{name}/SKILL.md"
        pointer = self.home / relative
        pointer.parent.mkdir()
        original = b"Prior managed pointer\n"
        pointer.write_bytes(original)
        receipt = self.receipt()
        receipt["hosts"]["claude"]["t3"]["files"][relative] = host.digest(original)
        receipt_file = self.home / host.RECEIPT
        receipt_file.write_bytes(host.encoded(receipt))
        args = argparse.Namespace(command="plan", home=str(self.home), python=self.python,
                                  host="both", t3_source=str(self.t3), rebind=False)
        retired = {host.digest(name.encode("ascii"))}
        with mock.patch.object(host, "ROOT", self.root), mock.patch.object(host, "RETIRED_T3_DIGESTS", retired):
            plan = host.run(args)
            self.assertIn({"path": str(pointer), "action": "remove"}, plan["changes"])
            self.assertEqual(pointer.read_bytes(), original)

            args.command = "apply"
            pointer.write_bytes(b"Local edit\n")
            with self.assertRaisesRegex(host.Refusal, "owned payload missing or modified"):
                host.run(args)
            self.assertEqual(pointer.read_bytes(), b"Local edit\n")
            self.assertEqual(self.receipt(), receipt)

            pointer.write_bytes(original)
            applied = host.run(args)
            self.assertEqual(applied["payloadRemovals"], 1)
            self.assertFalse(pointer.exists())
            self.assertNotIn(relative, self.receipt()["hosts"]["claude"]["t3"]["files"])
        self.cli("check")

    def test_unknown_t3_skill_and_mismatched_frontmatter_refuse(self):
        manifest = self.t3 / "t3-manifest.json"
        manifest.write_text('{"skills":["../../evil"]}', encoding="utf-8")
        self.cli("apply", "--t3-source", self.t3, expected=2)
        self.assertFalse(self.home.exists())
        manifest.write_text('{"skills":["t3-help"]}', encoding="utf-8")
        (self.t3 / ".agents/skills/t3-help/SKILL.md").write_text('---\nname: wrong\ndescription: test\n---\n', encoding="utf-8")
        self.cli("apply", "--t3-source", self.t3, expected=2)
        self.assertFalse(self.home.exists())

    def test_read_order_and_no_tool_copy(self):
        self.cli("apply")
        codex, claude = self.payload(), self.payload(target="claude")
        raw = codex.read_bytes()
        self.assertEqual(raw, claude.read_bytes())
        _, description = host.frontmatter(raw, codex)
        self.assertIn("inspect animation timelines", description)
        text = raw.decode("utf-8")
        self.assertLess(text.index("AGENTS.md"), text.index("lab-capabilities.json"))
        self.assertLess(text.index("lab-capabilities.json"), text.index("workflows"))
        files = [p for p in self.home.rglob("*") if p.is_file()]
        self.assertEqual(3, len(files))
        self.assertTrue(all(p.name in ("SKILL.md", "receipt.json") for p in files))

    def test_source_overlap_refuses_no_writes(self):
        self.home = self.root
        before = self.snapshot()
        self.cli("apply", expected=2)
        self.assertEqual(before, self.snapshot())
        self.home = self.base / "normal home"
        nested_source = self.home / ".claude/skills/source"
        nested_source.mkdir(parents=True)
        shutil.copytree(self.t3, nested_source, dirs_exist_ok=True)
        before = self.snapshot()
        self.cli("apply", "--t3-source", nested_source, expected=2)
        self.assertEqual(before, self.snapshot())

    def test_relative_home_python_and_t3_refuse(self):
        for options in (("--home", "relative"), ("--python", "relative"), ("--t3-source", "relative")):
            self.cli("apply", *options, expected=2)
            self.assertFalse(self.home.exists())

    def test_junction_target_refuses_before_writes(self):
        outside = self.base / "outside"
        outside.mkdir()
        self.home.mkdir()
        junction = self.home / ".agents"
        if os.name == "nt":
            result = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(outside)], capture_output=True)
            self.assertEqual(0, result.returncode, result.stderr)
        else:
            junction.symlink_to(outside, target_is_directory=True)
        self.addCleanup(lambda: junction.rmdir() if os.name == "nt" else junction.unlink())
        self.cli("apply", expected=2)
        self.assertEqual([], list(outside.iterdir()))
        self.assertFalse((self.home / ".claude").exists())

    def test_symlink_source_or_receipt_refused(self):
        link = self.base / "linked Lab"
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(self.root)], capture_output=True, check=True)
            self.addCleanup(link.rmdir)
        else:
            link.symlink_to(self.root, target_is_directory=True)
        self.cli("apply", root=link, expected=2)
        self.assertFalse(self.home.exists())

    def test_source_change_after_prepare_refuses_no_writes(self):
        module = self.local_module()
        original = module.prepare
        def changing(*args):
            result = original(*args)
            self.manifest.write_text('{"schema":"lab.capabilities/1","changed":1}', encoding="utf-8")
            return result
        with mock.patch.object(module, "prepare", changing):
            with self.assertRaisesRegex(module.Refusal, "source changed"):
                module.run(self.arguments())
        self.assertFalse(self.home.exists())

    def test_mid_transaction_failure_rolls_back_created_files_and_dirs(self):
        module = self.local_module()
        original = module.atomic_write
        count = 0
        def failing(path, data):
            nonlocal count
            count += 1
            if count == 2:
                raise OSError("injected second write failure")
            original(path, data)
        with mock.patch.object(module, "atomic_write", failing):
            with self.assertRaisesRegex(module.Refusal, '"rollback": "complete"'):
                module.run(self.arguments())
        self.assertFalse(self.home.exists())

    def test_failed_update_restores_payload_and_receipt_preimages(self):
        self.cli("apply")
        before = {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()}
        self.manifest.write_text('{"schema":"lab.capabilities/1","changed":2}', encoding="utf-8")
        module = self.local_module()
        original = module.atomic_write
        def fail_receipt(path, data):
            if path == self.home / host.RECEIPT:
                raise OSError("injected receipt failure")
            original(path, data)
        with mock.patch.object(module, "atomic_write", fail_receipt):
            with self.assertRaisesRegex(module.Refusal, '"rollback": "complete"'):
                module.run(self.arguments())
        self.assertEqual(before, {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()})

    def test_source_change_mid_apply_rolls_back(self):
        module = self.local_module()
        original = module.atomic_write
        def changed_after_write(path, data):
            original(path, data)
            if path.name == "SKILL.md":
                self.manifest.write_text('{"schema":"lab.capabilities/1","changed":3}', encoding="utf-8")
        with mock.patch.object(module, "atomic_write", changed_after_write):
            with self.assertRaisesRegex(module.Refusal, '"rollback": "complete"'):
                module.run(self.arguments())
        self.assertFalse(self.home.exists())

    def test_partial_native_write_then_error_is_rolled_back(self):
        module = self.local_module()
        original = module.atomic_write
        def error_after_replace(path, data):
            original(path, data)
            raise OSError("injected error after successful replace")
        with mock.patch.object(module, "atomic_write", error_after_replace):
            with self.assertRaisesRegex(module.Refusal, '"rollback": "complete"'):
                module.run(self.arguments())
        self.assertFalse(self.home.exists())

    def test_missing_prior_t3_reported_in_check_but_omission_preserves_it(self):
        self.cli("apply", "--t3-source", self.t3)
        shutil.rmtree(self.t3)
        before = self.snapshot()
        self.cli("apply")
        self.assertEqual(before, self.snapshot())
        check = self.cli("check", expected=1)
        self.assertTrue(any("source unavailable" in item for item in check["issues"]))
        self.assertEqual(before, self.snapshot())

    def test_live_document_edits_are_notices_until_reapplied(self):
        self.cli("apply", "--t3-source", self.t3)
        payload = self.payload().read_bytes()
        (self.root / "AGENTS.md").write_text("# New agreement\n", encoding="utf-8")
        for name in ("STATE.md", "PLAN.md", "README.md", "AGENTS.md"):
            (self.t3 / name).write_text("# Work moved on " + name, encoding="utf-8")
        before = self.snapshot()
        for options in (("--t3-source", self.t3), ()):
            check = self.cli("check", *options)
            self.assertTrue(check["ok"])
            self.assertEqual([], check["issues"])
            for path in (self.root / "AGENTS.md", self.t3 / "STATE.md", self.t3 / "PLAN.md",
                         self.t3 / "README.md", self.t3 / "AGENTS.md"):
                self.assertTrue(any(str(path) in item for item in check["notices"]), path)
            self.assertEqual(len(check["notices"]), len(set(check["notices"])))
        self.assertEqual(before, self.snapshot())
        applied = self.cli("apply", "--t3-source", self.t3)
        self.assertEqual(0, applied["payloadWrites"])
        self.assertEqual(payload, self.payload().read_bytes())
        self.assertEqual([], self.cli("check", "--t3-source", self.t3)["notices"])

    def test_sources_that_shape_registration_still_fail_check(self):
        self.cli("apply", "--t3-source", self.t3)
        originals = {}
        for path in (self.manifest, self.root / "tools/host_setup.py",
                     self.t3 / "t3-manifest.json", self.t3 / ".agents/skills/t3-help/SKILL.md"):
            originals[path] = path.read_bytes()
            path.write_bytes(originals[path] + b"\n")
            for options in (("--t3-source", self.t3), ()):
                check = self.cli("check", *options, expected=1)
                self.assertTrue(any(str(path) in item for item in check["issues"]), path)
            path.write_bytes(originals[path])
        self.cli("check", "--t3-source", self.t3)

    def test_missing_live_document_is_never_a_notice(self):
        self.cli("apply", "--t3-source", self.t3)
        (self.t3 / "STATE.md").unlink()
        check = self.cli("check", expected=1)
        self.assertTrue(any("source unavailable" in item for item in check["issues"]))
        self.cli("check", "--t3-source", self.t3, expected=2)

    def test_emptied_or_undecodable_live_document_fails_check(self):
        self.cli("apply", "--t3-source", self.t3)
        for path in (self.root / "AGENTS.md", self.t3 / "AGENTS.md", self.t3 / "STATE.md"):
            original = path.read_bytes()
            for raw in (b"", b" \r\n\t", b"\xef\xbb\xbf", b"\xff\xfe\x00broken"):
                with self.subTest(path=path.name, raw=raw):
                    path.write_bytes(raw)
                    check = self.cli("check", expected=1)
                    self.assertTrue(any(str(path) in item for item in check["issues"]))
                    self.assertFalse(any(str(path) in item for item in check["notices"]))
            path.write_bytes(original)
        self.assertEqual([], self.cli("check", "--t3-source", self.t3)["notices"])

    def test_launcher_tells_hosts_to_use_utf8_mode(self):
        self.cli("apply")
        for target in ("codex", "claude"):
            self.assertIn("PYTHONUTF8=1", self.payload(target=target).read_text(encoding="utf-8"))

    # --- The Claude instructions block (~/.claude/CLAUDE.md) -------------------------

    def instructions(self):
        return self.home / host.CLAUDE_INSTRUCTIONS

    def test_claude_block_names_absolute_tools_and_is_recorded(self):
        result = self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        self.assertIn(str(self.instructions()), [c["path"] for c in result["changes"]])
        text = self.instructions().read_text(encoding="utf-8")
        self.assertTrue(text.startswith(host.BLOCK_BEGIN) and text.endswith(host.BLOCK_END + "\n"), text)
        for value in (self.python, self.root):
            self.assertIn(str(value), text)
        self.assertNotIn("{PYTHON}", text)
        self.assertNotIn("{LAB_ROOT}", text)
        entry = self.receipt()["hosts"]["claude"]["t3"]
        self.assertEqual({host.CLAUDE_INSTRUCTIONS: host.block_hash(text.rstrip("\n"))}, entry["blocks"])
        self.assertIn(host.BLOCK_TEMPLATE, entry["sources"])
        before = self.snapshot()
        self.assertEqual(0, self.cli("apply", "--host", "claude", "--t3-source", self.t3)["payloadWrites"])
        self.cli("check", "--host", "claude", "--t3-source", self.t3)
        self.assertEqual(before, self.snapshot())

    def test_block_lists_each_path_alone_so_spaces_survive(self):
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        text = self.instructions().read_text(encoding="utf-8")
        # Each path sits in its own code span; the fixture paths contain spaces.
        for value in (self.python, self.root):
            self.assertIn(f"`{value}`", text)
        self.assertIn(" ", str(self.root))

    def test_codex_only_install_never_reads_claude_instructions(self):
        self.instructions().parent.mkdir(parents=True)
        broken = (host.BLOCK_BEGIN + "\n" + host.BLOCK_BEGIN + "\n").encode("utf-8")
        self.instructions().write_bytes(broken)
        self.cli("apply", "--host", "codex", "--t3-source", self.t3)
        self.assertEqual(broken, self.instructions().read_bytes())
        self.assertNotIn("blocks", self.receipt()["hosts"]["codex"]["t3"])

    def run_in_process(self, command, host_name, t3=None, refuse_claude_md=True, **extra):
        """Run the fixture installer with CLAUDE.md made unusable, as a symlink would be."""
        module = self.local_module()
        original = module.safe_path
        def guarded(path):
            if refuse_claude_md and path.name == "CLAUDE.md":
                raise module.Refusal(f"symlink/junction/reparse point is not allowed: {path}")
            original(path)
        args = argparse.Namespace(command=command, home=str(self.home), host=host_name, python=self.python,
                                  t3_source=str(t3) if t3 else None, rebind=False, **extra)
        with mock.patch.object(module, "safe_path", guarded):
            return module, module.run(args)

    def test_lab_only_claude_runs_ignore_an_unusable_claude_md(self):
        for command in ("plan", "apply", "check", "uninstall"):
            _, result = self.run_in_process(command, "claude")
            self.assertTrue(result["ok"], (command, result))
        # Refusal subclasses ValueError; each in-process run loads its own module copy.
        with self.assertRaisesRegex(ValueError, "CLAUDE.md"):
            self.run_in_process("plan", "claude", t3=self.t3)

    def test_old_receipt_with_unusable_claude_md_still_uninstalls(self):
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        receipt = self.receipt()
        entry = receipt["hosts"]["claude"]["t3"]
        del entry["blocks"]
        (self.home / host.RECEIPT).write_bytes(host.encoded(receipt))
        self.instructions().unlink()
        _, result = self.run_in_process("uninstall", "claude")
        self.assertTrue(result["ok"], result)
        self.assertFalse((self.home / host.RECEIPT).exists())

    def test_block_helpers_restore_exact_bytes(self):
        block = host.BLOCK_BEGIN + "\nbody\n" + host.BLOCK_END
        for original in ("", "﻿", "\n", "  \n", "abc\n", "abc\n\n", "a\r\nb\r\n", "a\nb\r\nc\n"):
            added = host.with_block(original, block, self.instructions())
            span = host.block_span(added, self.instructions())
            self.assertEqual(original, host.without_block(added, span), repr(original))
        # Documented exception: a missing final line break comes back added.
        added = host.with_block("abc", block, self.instructions())
        self.assertEqual("abc\n", host.without_block(added, host.block_span(added, self.instructions())))

    def test_whitespace_only_file_is_kept_on_uninstall(self):
        self.instructions().parent.mkdir(parents=True)
        self.instructions().write_bytes(b"\n")
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        self.cli("uninstall", "--host", "claude")
        self.assertEqual(b"\n", self.instructions().read_bytes())

    def test_current_block_in_a_file_with_changed_line_endings_is_not_rewritten(self):
        self.instructions().parent.mkdir(parents=True)
        self.instructions().write_bytes(b"# Mine\n")
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        raw = self.instructions().read_bytes() + b"# later line\r\n"
        self.instructions().write_bytes(raw)
        self.cli("check", "--host", "claude", "--t3-source", self.t3)
        self.assertEqual(0, self.cli("apply", "--host", "claude", "--t3-source", self.t3)["payloadWrites"])
        self.assertEqual(raw, self.instructions().read_bytes())

    def test_old_receipt_and_existing_user_text_gain_the_block(self):
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        receipt = self.receipt()
        entry = receipt["hosts"]["claude"]["t3"]
        del entry["blocks"]
        del entry["sources"][host.BLOCK_TEMPLATE]
        entry["sourceHash"] = host.source_stamp(entry["sources"])
        (self.home / host.RECEIPT).write_bytes(host.encoded(receipt))
        self.instructions().write_text("# Ghi chú của tôi\n", encoding="utf-8")
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        text = self.instructions().read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Ghi chú của tôi\n\n" + host.BLOCK_BEGIN), text)

    def test_failed_apply_restores_user_claude_md_bytes(self):
        self.instructions().parent.mkdir(parents=True)
        original = "# Mine\r\nkeep\r\n".encode("utf-8")
        self.instructions().write_bytes(original)
        module = self.local_module()
        writer = module.atomic_write
        def fail_receipt(path, data):
            if path == self.home / host.RECEIPT:
                raise OSError("injected receipt failure")
            writer(path, data)
        args = argparse.Namespace(command="apply", home=str(self.home), host="claude", python=self.python,
                                  t3_source=str(self.t3), rebind=False)
        with mock.patch.object(module, "atomic_write", fail_receipt):
            with self.assertRaisesRegex(module.Refusal, '"rollback": "complete"'):
                module.run(args)
        self.assertEqual(original, self.instructions().read_bytes())

    def test_moving_lab_or_python_without_t3_refuses_while_a_block_names_them(self):
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        other = self.base / "Python khác.exe"
        other.write_bytes(b"")
        before = self.snapshot()
        result = self.cli("apply", "--host", "claude", "--python", other, expected=2)
        self.assertIn("--t3-source", result["error"])
        self.assertEqual(before, self.snapshot())
        self.cli("apply", "--host", "claude", "--python", other, "--t3-source", self.t3)
        self.assertIn(f"`{other}`", self.instructions().read_text(encoding="utf-8"))
        moved = self.base / "Moved Lab"
        self.root.rename(moved)
        self.assertIn("--t3-source", self.cli("apply", "--host", "claude", "--rebind", "--python", other,
                                               root=moved, expected=2)["error"])
        self.cli("apply", "--host", "claude", "--rebind", "--python", other, "--t3-source", self.t3, root=moved)
        self.assertIn(str(moved), self.instructions().read_text(encoding="utf-8"))

    @unittest.skipIf(os.name == "nt", "POSIX file modes")
    def test_update_keeps_the_user_file_mode(self):
        self.instructions().parent.mkdir(parents=True)
        self.instructions().write_text("# Mine\n", encoding="utf-8")
        os.chmod(self.instructions(), 0o644)
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        self.assertEqual(0o644, self.instructions().stat().st_mode & 0o777)

    def test_claude_block_keeps_user_text_and_crlf_and_uninstall_restores_bytes(self):
        original = "# Mine\r\nkeep me, tiếng Việt\r\n".encode("utf-8")
        self.instructions().parent.mkdir(parents=True)
        self.instructions().write_bytes(original)
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        raw = self.instructions().read_bytes()
        self.assertTrue(raw.startswith(original + b"\r\n" + host.BLOCK_BEGIN.encode()))
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"), "a bare LF was written into a CRLF file")
        self.cli("uninstall", "--host", "claude")
        self.assertEqual(original, self.instructions().read_bytes())

    def test_file_created_only_for_the_block_is_removed_on_uninstall(self):
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        self.assertTrue(self.instructions().exists())
        result = self.cli("uninstall", "--host", "claude")
        self.assertFalse(self.instructions().exists())
        self.assertIn({"path": str(self.instructions()), "action": "remove"}, result["changes"])

    def test_edited_block_refuses_apply_and_uninstall_without_mutation(self):
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        text = self.instructions().read_text(encoding="utf-8")
        self.instructions().write_text(text.replace(host.BLOCK_END, "Local edit.\n" + host.BLOCK_END), encoding="utf-8")
        before = self.snapshot()
        self.assertIn("local edits", self.cli("apply", "--host", "claude", "--t3-source", self.t3, expected=2)["error"])
        self.assertIn("block missing or modified", self.cli("uninstall", "--host", "claude", expected=2)["error"])
        self.assertEqual(before, self.snapshot())

    def test_ambiguous_markers_refuse_before_any_write(self):
        self.instructions().parent.mkdir(parents=True)
        for text in (host.BLOCK_BEGIN + "\n", host.BLOCK_END + "\n" + host.BLOCK_BEGIN + "\n",
                     (host.BLOCK_BEGIN + "\n" + host.BLOCK_END + "\n") * 2):
            self.instructions().write_text(text, encoding="utf-8")
            before = self.snapshot()
            result = self.cli("apply", "--host", "claude", "--t3-source", self.t3, expected=2)
            self.assertIn("markers", result["error"])
            self.assertEqual(before, self.snapshot())

    def test_template_change_is_drift_until_reapplied_then_replaces_recorded_block(self):
        self.instructions().parent.mkdir(parents=True)
        self.instructions().write_text("# Mine\n", encoding="utf-8")
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        template = self.t3 / host.BLOCK_TEMPLATE
        template.write_text(template.read_text(encoding="utf-8").replace(
            host.BLOCK_END, "Extra line from a newer template.\n" + host.BLOCK_END), encoding="utf-8")
        check = self.cli("check", "--host", "claude", "--t3-source", self.t3, expected=1)
        self.assertTrue(any(host.CLAUDE_INSTRUCTIONS.split("/")[-1] in issue for issue in check["issues"]), check)
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        text = self.instructions().read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Mine\n\n"))
        self.assertEqual(1, text.count("Extra line from a newer template."))
        self.cli("check", "--host", "claude", "--t3-source", self.t3)

    def test_receipt_from_before_the_block_loads_and_apply_adds_it(self):
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        receipt = self.receipt()
        entry = receipt["hosts"]["claude"]["t3"]
        del entry["blocks"]
        del entry["sources"][host.BLOCK_TEMPLATE]
        entry["sourceHash"] = host.source_stamp(entry["sources"])
        (self.home / host.RECEIPT).write_bytes(host.encoded(receipt))
        self.instructions().unlink()
        self.cli("check", "--host", "claude", "--t3-source", self.t3, expected=1)
        self.cli("apply", "--host", "claude", "--t3-source", self.t3)
        self.assertIn("blocks", self.receipt()["hosts"]["claude"]["t3"])
        self.assertTrue(self.instructions().exists())

    def test_receipt_block_outside_allowlist_refuses(self):
        self.cli("apply", "--t3-source", self.t3)
        receipt = self.receipt()
        receipt["hosts"]["codex"]["t3"]["blocks"] = {host.CLAUDE_INSTRUCTIONS: "0" * 64}
        (self.home / host.RECEIPT).write_bytes(host.encoded(receipt))
        self.assertIn("managed block outside", self.cli("check", expected=2)["error"])

    def test_prune_never_removes_a_junction_or_its_target(self):
        module = self.local_module()
        outside = self.base / "outside empty"
        outside.mkdir()
        linked = self.home / ".claude/skills/t3-help"
        linked.parent.mkdir(parents=True)
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(linked), str(outside)], capture_output=True, check=True)
        else:
            linked.symlink_to(outside, target_is_directory=True)
        self.addCleanup(lambda: linked.rmdir() if os.name == "nt" else linked.unlink())
        plain = self.home / ".claude/skills/t3-cross-app-handoff"
        plain.mkdir()
        selected = {"t3": {"files": {".claude/skills/t3-help/SKILL.md": "0" * 64,
                                     ".claude/skills/t3-cross-app-handoff/SKILL.md": "0" * 64}}}
        removed = module.prune_empty(self.home, {"claude": selected}, False)
        self.assertEqual([str(plain)], removed)
        self.assertTrue(linked.exists())
        self.assertTrue(outside.is_dir())

    def test_live_document_change_during_apply_still_rolls_back(self):
        module = self.local_module()
        original = module.atomic_write
        def changed_after_write(path, data):
            original(path, data)
            if path.name == "SKILL.md":
                (self.root / "AGENTS.md").write_text("# changed mid apply", encoding="utf-8")
        with mock.patch.object(module, "atomic_write", changed_after_write):
            with self.assertRaisesRegex(module.Refusal, '"rollback": "complete"'):
                module.run(self.arguments())
        self.assertFalse(self.home.exists())

    def test_uninstall_removes_only_its_own_empty_folders(self):
        self.cli("apply", "--t3-source", self.t3)
        kept = self.payload("t3-help", "claude").parent / "notes.txt"
        kept.write_text("user notes", encoding="utf-8")
        sibling = self.home / ".claude/skills/user-empty"
        sibling.mkdir()
        private = self.home / ".animation-vfx-lab/native-hosts"
        private.mkdir()
        self.cli("uninstall", "--host", "codex")
        self.assertFalse(self.payload().parent.exists())
        self.assertTrue((self.home / ".agents/skills").is_dir())
        self.assertTrue((self.home / host.RECEIPT).is_file())
        result = self.cli("uninstall")
        self.assertEqual("user notes", kept.read_text(encoding="utf-8"))
        self.assertTrue(sibling.is_dir())
        self.assertTrue(private.is_dir())
        self.assertEqual({"t3-help", "user-empty"}, {p.name for p in (self.home / ".claude/skills").iterdir()})
        self.assertFalse((self.home / host.RECEIPT).parent.exists())
        self.assertNotIn(str(kept.parent), result["removedEmptyFolders"])
        # Reinstall and removal remain possible over the leftover user folder.
        self.cli("apply", "--t3-source", self.t3)
        self.cli("uninstall")
        self.assertEqual("user notes", kept.read_text(encoding="utf-8"))

    def test_uninstall_failure_keeps_folders_for_restored_files(self):
        self.cli("apply")
        module = self.local_module()
        original = Path.unlink
        def fail_receipt(path, *args, **kwargs):
            if path.name == "receipt.json":
                raise OSError("injected receipt removal failure")
            return original(path, *args, **kwargs)
        with mock.patch.object(Path, "unlink", fail_receipt):
            with self.assertRaisesRegex(module.Refusal, '"rollback": "complete"'):
                module.run(self.arguments("uninstall"))
        self.cli("check")

    def test_uninstall_failure_restores_files_and_receipt(self):
        self.cli("apply")
        before = {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()}
        module = self.local_module()
        original = Path.unlink
        count = 0
        def fail_second(path, *args, **kwargs):
            nonlocal count
            if path.name == "SKILL.md":
                count += 1
                if count == 2:
                    raise OSError("injected second remove failure")
            return original(path, *args, **kwargs)
        with mock.patch.object(Path, "unlink", fail_second):
            with self.assertRaisesRegex(module.Refusal, '"rollback": "complete"'):
                module.run(self.arguments("uninstall"))
        self.assertEqual(before, {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()})

    def test_partial_rollback_reports_exact_conflicting_path(self):
        module = self.local_module()
        original = module.atomic_write
        first = None
        def concurrent_change(path, data):
            nonlocal first
            if first is None:
                first = path
                original(path, data)
            else:
                first.write_text("concurrent foreign edit", encoding="utf-8")
                raise OSError("injected failure")
        with mock.patch.object(module, "atomic_write", concurrent_change):
            with self.assertRaises(module.Refusal) as raised:
                module.run(self.arguments())
        result = json.loads(str(raised.exception))
        self.assertEqual("partial", result["rollback"])
        self.assertIn(str(first), [failure["path"] for failure in result["rollbackFailures"]])
        self.assertEqual("concurrent foreign edit", first.read_text(encoding="utf-8"))

    def test_concurrent_apply_and_uninstall_serialize_receipt_before_read(self):
        # Pause exactly between the receipt preimage check and its mutation.
        # Without the lock, the second process can finish with a stale receipt,
        # and the first then replaces/deletes it, losing the second's ownership.
        runner = r'''
import importlib.util, pathlib, sys, time
script, home, folder, mode, command, target = sys.argv[1:]
spec = importlib.util.spec_from_file_location("fixture_host", script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
folder = pathlib.Path(folder)
original_read = module.load_receipt
def read(*args):
    (folder / (mode + "-read")).touch()
    return original_read(*args)
module.load_receipt = read
def pause():
    (folder / "paused").touch()
    deadline = time.monotonic() + 15
    while not (folder / "release").exists():
        if time.monotonic() > deadline:
            raise RuntimeError("test barrier timeout")
        time.sleep(0.01)
if mode == "first":
    if command == "apply":
        original_write = module.atomic_write
        def write(path, data):
            if path.name == "receipt.json":
                pause()
            return original_write(path, data)
        module.atomic_write = write
    else:
        original_unlink = pathlib.Path.unlink
        def unlink(path, *args, **kwargs):
            if path.name == "receipt.json":
                pause()
            return original_unlink(path, *args, **kwargs)
        pathlib.Path.unlink = unlink
(folder / (mode + "-starting")).touch()
raise SystemExit(module.main([command, "--host", target, "--home", home,
                              "--python", str(pathlib.Path(sys.executable).resolve())]))
'''
        def wait_file(path):
            deadline = time.monotonic() + 10
            while not path.exists():
                if time.monotonic() > deadline:
                    self.fail(f"test barrier did not arrive: {path}")
                time.sleep(0.01)
        original_home = self.home
        for command in ("apply", "uninstall"):
            with self.subTest(command=command):
                self.home = original_home / command
                barrier = self.base / ("barrier-" + command)
                barrier.mkdir()
                if command == "uninstall":
                    self.cli("apply", "--host", "codex")
                processes = []
                try:
                    for mode, operation, target in (("first", command, "codex"), ("second", "apply", "claude")):
                        process = subprocess.Popen([self.python, "-c", runner,
                            str(self.root / "tools/host_setup.py"), str(self.home), str(barrier),
                            mode, operation, target], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8")
                        processes.append(process)
                        wait_file(barrier / ("paused" if mode == "first" else "second-starting"))
                    # First still owns the mutex. The second must not even read
                    # the receipt, much less create its payload, while paused.
                    time.sleep(0.25)
                    self.assertIsNone(processes[1].poll())
                    self.assertFalse((barrier / "second-read").exists())
                    self.assertFalse(self.payload(target="claude").exists())
                finally:
                    (barrier / "release").touch()
                    results = []
                    for process in processes:
                        try:
                            output, errors = process.communicate(timeout=15)
                            results.append((process.returncode, output, errors))
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.communicate()
                            raise
                for code, output, errors in results:
                    self.assertEqual(0, code, output + errors)
                expected_hosts = {"codex", "claude"} if command == "apply" else {"claude"}
                self.assertEqual(expected_hosts, set(self.receipt()["hosts"]))
                self.assertEqual(command == "apply", self.payload().exists())
                self.assertTrue(self.payload(target="claude").exists())
                self.cli("check", "--host", "both" if command == "apply" else "claude")

    def test_kernel_lock_released_after_holder_process_crash(self):
        marker = self.base / "lock-acquired"
        code = r'''
import importlib.util, pathlib, sys, time
spec = importlib.util.spec_from_file_location("fixture_host", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
with module.mutation_lock(pathlib.Path(sys.argv[2])):
    pathlib.Path(sys.argv[3]).touch()
    time.sleep(20)
'''
        process = subprocess.Popen([self.python, "-c", code,
            str(self.root / "tools/host_setup.py"), str(self.home), str(marker)])
        try:
            deadline = time.monotonic() + 10
            while not marker.exists():
                if time.monotonic() > deadline:
                    self.fail("lock holder did not arrive")
                time.sleep(0.01)
            self.assertFalse(self.home.exists())
        finally:
            process.kill()
            process.wait(timeout=5)
        self.cli("apply")
        self.cli("check")

    def test_readonly_commands_never_acquire_mutation_lock(self):
        module = self.local_module()
        with mock.patch.object(module, "mutation_lock", side_effect=AssertionError("read-only took lock")):
            self.assertTrue(module.run(self.arguments("plan"))["ok"])
            self.assertFalse(module.run(self.arguments("check"))["ok"])
        self.assertFalse(self.home.exists())


if __name__ == "__main__":
    unittest.main()
