"""Portable, read-only regression checks for the native VFX audit contract."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1] / ".agents/skills/t3-unity-vfx-shaders/scripts/audit-vfx.py"
spec = importlib.util.spec_from_file_location("vfx_audit", SOURCE)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="t3-vfx-test-")
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.project = self.home / "UnityProject"
        self.project.mkdir()
        self.inventory = self.home / "inventory.json"
        self.review = self.home / "review.json"
        self.prefab = "Assets/Effects/Sample.prefab"
        self.mat = "Assets/Effects/Shared.mat"
        self.tex = ["Assets/Effects/SourceA.png", "Assets/Effects/SourceB.png"]
        self.data = dict(schema=audit.SCHEMA, projectRoot=str(self.project.resolve()),
                         scopes=["Assets/Effects"], prefabs=[], materials=[], textures=[],
                         atlases=[], fileHashes={}, dirtyAssets=[], errors=[])
        for name in [self.prefab, self.mat, *self.tex]:
            self.asset(name)
        self.data["materials"] = [dict(path=self.mat, stateSignature="state-a")]
        self.data["textures"] = [dict(path=p, sRGB=True, mipmap=False,
            filterMode="Bilinear", wrapU="Clamp", wrapV="Clamp", textureType="Sprite",
            alphaIsTransparency=True, compression="Compressed", platforms={"Default": {"maxSize": 2048}})
            for p in self.tex]
        self.data["prefabs"] = [dict(path=self.prefab, systems=[self.system(0), self.system(1)])]
        self.write()
        self.source_bytes = SOURCE.read_bytes()

    def asset(self, name):
        for p in (name, name + ".meta"):
            target = self.project / p
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(("fixture:" + p).encode())
            self.data["fileHashes"][p] = audit.digest(target.read_bytes())

    def system(self, index):
        return dict(id="system-" + str(index), active=True, rendererEnabled=True,
                    renderMode="Billboard", materialPaths=[self.mat], trailsEnabled=False,
                    textureSheet=dict(enabled=True, mode="Sprites", sprites=[dict(path=self.tex[index])]))

    def write(self):
        self.inventory.write_text(json.dumps(self.data), encoding="utf-8")

    def run_audit(self, review=False):
        self.write()
        return audit.analyze(self.project, self.inventory, self.review if review else None)

    def codes(self, report, severity=None):
        return {f["code"] for f in report["findings"] if severity is None or f["severity"] == severity}

    def decisions(self, report, reason="Preserve independently reviewed behavior.", decision="keep_separate"):
        self.review.write_text(json.dumps(dict(inventorySha256=report["inventorySha256"],
            decisions=[dict(id=f["id"], decision=decision, reason=reason) for f in report["findings"]])), encoding="utf-8")

    def cli(self, *args):
        return subprocess.run([sys.executable, str(SOURCE), *map(str, args)], capture_output=True, text=True)

    def snapshot(self):
        return {p.relative_to(self.project).as_posix(): p.read_bytes()
                for p in self.project.rglob("*") if p.is_file()}

    def test_compatible_co_use_is_review_only_and_read_only(self):
        before = self.snapshot()
        report = self.run_audit()
        self.assertIn("ATLAS_CO_USE_CANDIDATE", self.codes(report, "review"))
        self.assertFalse(report["readyForReviewGate"])
        self.assertIn("unverified", report["performance"])
        self.assertEqual(before, self.snapshot())
        self.assertEqual(self.source_bytes, SOURCE.read_bytes())

    def test_import_contract_and_material_partition(self):
        for key, value in [("filterMode", "Point"), ("alphaIsTransparency", False),
                           ("platforms", {"Default": {"maxSize": 512}})]:
            with self.subTest(key=key):
                original = copy.deepcopy(self.data["textures"][1])
                self.data["textures"][1][key] = value
                self.assertNotIn("ATLAS_CO_USE_CANDIDATE", self.codes(self.run_audit()))
                self.data["textures"][1] = original
        other = "Assets/Effects/Other.mat"
        self.asset(other)
        self.data["materials"].append(dict(path=other, stateSignature="state-b"))
        self.data["prefabs"][0]["systems"][1]["materialPaths"] = [other]
        self.assertNotIn("ATLAS_CO_USE_CANDIDATE", self.codes(self.run_audit()))

    def test_equal_state_objects_are_candidate_not_autofix(self):
        other = "Assets/Effects/Other.mat"
        self.asset(other)
        signature = {"shader": "Particles/Test", "queue": 3000, "keywords": ["ALPHA"]}
        self.data["materials"][0]["stateSignature"] = signature
        self.data["materials"].append(dict(path=other, stateSignature=copy.deepcopy(signature)))
        self.data["prefabs"][0]["systems"][1]["materialPaths"] = [other]
        before = self.snapshot()
        report = self.run_audit()
        self.assertIn("EQUIVALENT_MATERIAL_CANDIDATE", self.codes(report, "review"))
        self.assertFalse(report["readyForReviewGate"])
        self.assertEqual(before, self.snapshot())

    def test_grid_and_trail_do_not_enter_sprite_atlas_groups(self):
        for system in self.data["prefabs"][0]["systems"]:
            system["textureSheet"]["mode"] = "Grid"
            system["trailsEnabled"] = True
            system["trailMaterialPath"] = self.mat
        report = self.run_audit()
        self.assertNotIn("ATLAS_CO_USE_CANDIDATE", self.codes(report))
        self.assertEqual(2, report["summary"]["trailSystems"])

    def test_missing_material_and_sprite_are_nonwaivable(self):
        systems = self.data["prefabs"][0]["systems"]
        systems[0]["materialPaths"] = [""]
        systems[1]["textureSheet"]["sprites"] = [None]
        report = self.run_audit()
        self.assertTrue({"MISSING_MATERIAL", "MISSING_SPRITE"} <= self.codes(report, "error"))
        self.decisions(report)
        reviewed = self.run_audit(True)
        self.assertFalse(reviewed["readyForReviewGate"])
        self.assertTrue(all(f["disposition"] is None for f in reviewed["findings"] if f["severity"] == "error"))

    def test_dirty_stale_added_and_missing_hash_fail(self):
        original = copy.deepcopy(self.data)
        for kind, code in [("dirty", "UNSAVED_ASSET"), ("stale", "STALE_INPUT"),
                           ("added", "SCOPE_CHANGED"), ("hash", "MISSING_HASH")]:
            with self.subTest(kind=kind):
                self.data = copy.deepcopy(original)
                changed = None
                if kind == "dirty": self.data["dirtyAssets"] = [self.prefab]
                if kind == "stale":
                    changed = self.project / self.tex[0]
                    saved = changed.read_bytes()
                    changed.write_bytes(b"modified")
                if kind == "added":
                    changed = self.project / "Assets/Effects/Added.prefab"
                    changed.write_bytes(b"new prefab")
                if kind == "hash": del self.data["fileHashes"][self.mat + ".meta"]
                self.assertIn(code, self.codes(self.run_audit(), "error"))
                if kind == "stale": changed.write_bytes(saved)
                if kind == "added": changed.unlink()

    def test_foreign_project_and_traversal_rejected(self):
        self.data["projectRoot"] = str(self.home / "OtherProject")
        with self.assertRaises(ValueError): self.run_audit()
        self.data["projectRoot"] = str(self.project.resolve())
        self.data["fileHashes"]["../outside.asset"] = "0" * 64
        with self.assertRaises(ValueError): self.run_audit()

    def test_virtual_package_paths_hash_resolved_cache_bytes(self):
        virtual_root = "Packages/com.sample"
        cache = self.project / "Library/PackageCache/com.sample@abc123"
        cache.mkdir(parents=True)
        virtual_asset = virtual_root + "/Runtime/Particle.shader"
        for suffix in ("", ".meta"):
            physical = cache / ("Runtime/Particle.shader" + suffix)
            physical.parent.mkdir(parents=True, exist_ok=True)
            physical.write_bytes(("package fixture" + suffix).encode())
            self.data["fileHashes"][virtual_asset + suffix] = audit.digest(physical.read_bytes())
        self.data["packageRoots"] = {virtual_root: str(cache)}
        before = self.snapshot()
        report = self.run_audit()
        self.assertNotIn("STALE_INPUT", self.codes(report, "error"))
        self.assertFalse((self.project / virtual_asset).exists())
        self.assertEqual(before, self.snapshot())
        (cache / "Runtime/Particle.shader").write_bytes(b"changed package implementation")
        report = self.run_audit()
        stale = [f for f in report["findings"] if f["code"] == "STALE_INPUT"]
        self.assertTrue(any(virtual_asset in f["paths"] for f in stale))

    def test_ui_receiver_uses_sprites_with_disabled_native_renderer(self):
        for system in self.data["prefabs"][0]["systems"]:
            system["rendererEnabled"] = False
            system["uiReceiver"] = True
        report = self.run_audit()
        self.assertIn("ATLAS_CO_USE_CANDIDATE", self.codes(report, "review"))
        self.assertEqual(2, report["summary"]["spriteSources"])
        self.data["prefabs"][0]["systems"][0]["materialPaths"] = []
        self.data["prefabs"][0]["systems"][1]["textureSheet"]["sprites"] = []
        report = self.run_audit()
        self.assertTrue({"MISSING_MATERIAL", "MISSING_SPRITE"} <= self.codes(report, "error"))

    def test_render_mode_none_skips_body_but_retains_trail_validation(self):
        for system in self.data["prefabs"][0]["systems"]:
            system["renderMode"] = "None"
            system["materialPaths"] = []
            system["textureSheet"]["sprites"] = []
        report = self.run_audit()
        self.assertFalse({"MISSING_MATERIAL", "MISSING_SPRITE"} & self.codes(report))
        self.assertTrue(report["readyForReviewGate"])
        self.data["prefabs"][0]["systems"][0]["trailsEnabled"] = True
        report = self.run_audit()
        self.assertIn("MISSING_TRAIL_MATERIAL", self.codes(report, "error"))
        self.assertFalse({"MISSING_MATERIAL", "MISSING_SPRITE"} & self.codes(report))
        self.assertFalse(report["readyForReviewGate"])

    def test_new_nonprefab_file_invalidates_scope_census(self):
        (self.project / "Assets/Effects/New.shader").write_bytes(b"new shader fixture")
        report = self.run_audit()
        self.assertIn("SCOPE_FILES_CHANGED", self.codes(report, "error"))
        self.assertNotIn("SCOPE_CHANGED", self.codes(report))
        self.assertFalse(report["readyForReviewGate"])

    def test_used_atlas_suppresses_co_use_but_requires_loading_decision(self):
        atlas = "Assets/AtlasLibrary/Shared.spriteatlas"
        self.asset(atlas)
        self.data["atlases"] = [dict(path=atlas, packables=list(self.tex),
                                    includeInBuild=False, allowRotation=False, tightPacking=False)]
        before = self.snapshot()
        report = self.run_audit()
        self.assertNotIn("ATLAS_CO_USE_CANDIDATE", self.codes(report))
        self.assertNotIn("ATLAS_CENSUS_CHANGED", self.codes(report))
        self.assertIn("ATLAS_LOADING_REVIEW", self.codes(report, "review"))
        self.assertFalse(report["readyForReviewGate"])
        self.assertFalse(self.codes(report, "error"))
        self.decisions(report, reason="Runtime loading ownership remains deferred pending integration evidence.", decision="defer")
        reviewed = self.run_audit(True)
        self.assertTrue(reviewed["readyForReviewGate"])
        self.assertIn("unverified", reviewed["performance"])
        self.assertEqual(before, self.snapshot())

    def test_atlas_census_detects_added_and_removed_assets_outside_effect_scope(self):
        for extension in (".spriteatlas", ".spriteatlasv2"):
            with self.subTest(extension=extension):
                atlas = "Assets/AtlasLibrary/External" + extension
                target = self.project / atlas
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"new atlas fixture")
                report = self.run_audit()
                self.assertIn("ATLAS_CENSUS_CHANGED", self.codes(report, "error"))
                self.assertNotIn("SCOPE_FILES_CHANGED", self.codes(report))
                self.assertFalse(report["readyForReviewGate"])
                self.asset(atlas)
                self.data["atlases"] = [dict(path=atlas, packables=[], includeInBuild=True,
                                            allowRotation=False, tightPacking=False)]
                self.assertNotIn("ATLAS_CENSUS_CHANGED", self.codes(self.run_audit()))
                target.unlink()
                self.assertIn("ATLAS_CENSUS_CHANGED", self.codes(self.run_audit(), "error"))
                (self.project / (atlas + ".meta")).unlink()
                del self.data["fileHashes"][atlas]
                del self.data["fileHashes"][atlas + ".meta"]
                self.data["atlases"] = []

    def test_targeted_prefab_scope_allows_meta_and_external_dependencies(self):
        self.data["scopes"] = [self.prefab]
        before = self.snapshot()
        report = self.run_audit()
        self.assertFalse(self.codes(report, "error"))
        self.assertEqual(1, report["summary"]["prefabs"])
        self.assertIn("ATLAS_CO_USE_CANDIDATE", self.codes(report, "review"))
        self.assertEqual(before, self.snapshot())
        (self.project / (self.prefab + ".meta")).write_bytes(b"changed prefab identity")
        self.assertIn("STALE_INPUT", self.codes(self.run_audit(), "error"))

    def test_scope_directory_own_meta_is_captured_without_expanding_file_scope(self):
        folder_meta = "Assets/Effects.meta"
        target = self.project / folder_meta
        target.write_bytes(b"folder identity fixture")
        self.data["fileHashes"][folder_meta] = audit.digest(target.read_bytes())
        before = self.snapshot()
        directory_report = self.run_audit()
        self.assertNotIn("SCOPE_FILES_CHANGED", self.codes(directory_report))
        self.assertFalse(self.codes(directory_report, "error"))
        self.assertEqual(before, self.snapshot())
        self.data["scopes"] = [self.prefab]
        file_report = self.run_audit()
        self.assertNotIn("SCOPE_FILES_CHANGED", self.codes(file_report))
        self.assertFalse(self.codes(file_report, "error"))
        captured = audit.scoped_files(self.project, [self.prefab])
        self.assertEqual({self.prefab, self.prefab + ".meta"}, captured)
        self.assertNotIn(folder_meta, captured)

    def test_bound_review_requires_reason_and_never_proves_performance(self):
        report = self.run_audit()
        for decision in ("keep_separate", "defer"):
            self.decisions(report, decision=decision)
            accepted = self.run_audit(True)
            self.assertTrue(accepted["readyForReviewGate"])
            self.assertIn("unverified", accepted["performance"])
        self.decisions(report, reason="  ")
        self.assertFalse(self.run_audit(True)["readyForReviewGate"])
        self.decisions(report)
        self.data["runtimeProof"] = {"passed": True, "frames": -1}
        stale = self.run_audit(True)
        self.assertIn("STALE_REVIEW", self.codes(stale, "error"))
        self.assertFalse(stale["readyForReviewGate"])
        self.assertIn("unverified", stale["performance"])

    def test_cli_collect_and_audit_leave_project_unchanged(self):
        before = self.snapshot()
        generated = self.home / "collector.cs"
        result = self.cli("collect-code", "--scope", "Assets/Effects", "--out", generated)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("Assets/Effects", generated.read_text(encoding="utf-8"))
        out = self.home / "report.json"
        result = self.cli("audit", "--project", self.project, "--inventory", self.inventory, "--out", out)
        self.assertEqual(2, result.returncode, result.stdout + result.stderr)
        self.assertEqual("t3-vfx-audit/1", json.loads(out.read_text(encoding="utf-8"))["schema"])
        self.assertEqual(before, self.snapshot())

    def git(self, *args):
        result = subprocess.run(["git", "-C", str(self.project), *args], capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        return result.stdout.strip()

    @unittest.skipUnless(shutil.which("git"), "Git is required for strict preflight tests")
    def test_git_clean_commit_passes_but_staged_old_version_fails(self):
        self.git("init")
        self.git("config", "user.name", "Fixture User")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("add", ".")
        self.git("commit", "-m", "fixture base")
        base = self.git("rev-parse", "HEAD")
        report = self.run_audit()
        self.decisions(report)
        common = ["check", "--project", self.project, "--inventory", self.inventory,
                  "--review", self.review, "--base", base]
        self.assertEqual(0, self.cli(*common).returncode)
        target = self.project / self.tex[0]
        target.write_bytes(b"staged old bytes")
        self.git("add", self.tex[0])
        target.write_bytes(b"current reviewed bytes")
        self.data["fileHashes"][self.tex[0]] = audit.digest(target.read_bytes())
        report = self.run_audit()
        self.decisions(report)
        self.assertNotEqual(0, self.cli(*common).returncode)
        self.git("add", ".")
        self.git("commit", "-m", "reviewed change")
        self.assertEqual(0, self.cli(*common).returncode)
        target.write_bytes(b"unstaged bytes")
        self.data["fileHashes"][self.tex[0]] = audit.digest(target.read_bytes())
        self.decisions(self.run_audit())
        self.assertNotEqual(0, self.cli(*common).returncode)

    def test_non_git_check_cannot_pass(self):
        self.decisions(self.run_audit())
        result = self.cli("check", "--project", self.project, "--inventory", self.inventory,
                          "--review", self.review, "--base", "HEAD")
        self.assertNotEqual(0, result.returncode)

    @unittest.skipUnless(shutil.which("git"), "Git is required for strict preflight tests")
    def test_worktree_restoring_base_cannot_hide_outgoing_commit(self):
        self.git("init")
        self.git("config", "user.name", "Fixture User")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("add", ".")
        self.git("commit", "-m", "base fixture bytes")
        base = self.git("rev-parse", "HEAD")
        target = self.project / self.tex[0]
        base_bytes = target.read_bytes()
        target.write_bytes(b"outgoing committed version")
        self.git("add", self.tex[0])
        self.git("commit", "-m", "outgoing asset revision")
        target.write_bytes(base_bytes)
        # A base-to-worktree diff is empty even though the outgoing HEAD differs.
        self.assertEqual("", self.git("diff", "--name-only", base, "--"))
        self.assertNotEqual("", self.git("diff", "--name-only", base, "HEAD", "--"))
        report = self.run_audit()
        self.assertNotIn("STALE_INPUT", self.codes(report))
        self.decisions(report)
        out = self.home / "previous-green.json"
        out.write_text(json.dumps({"readyForReviewGate": True, "git": {"gate": "pass"}}), encoding="utf-8")
        result = self.cli("check", "--project", self.project, "--inventory", self.inventory,
                          "--review", self.review, "--base", base, "--out", out)
        self.assertNotEqual(0, result.returncode)
        failure = json.loads(out.read_text(encoding="utf-8"))
        self.assertIs(False, failure["passed"])
        self.assertNotIn("git", failure)
        self.assertEqual(base_bytes, target.read_bytes())

    def test_report_output_cannot_overwrite_inventory_review_or_production(self):
        self.decisions(self.run_audit())
        production = self.project / "Assets/Effects/Protected.json"
        production.write_bytes(b'{"production":true}')
        for protected in (self.inventory, self.review, production, self.project / self.prefab):
            with self.subTest(protected=protected.name):
                before = protected.read_bytes()
                result = self.cli("audit", "--project", self.project, "--inventory", self.inventory,
                                  "--review", self.review, "--out", protected)
                self.assertNotEqual(0, result.returncode)
                self.assertEqual(before, protected.read_bytes())


if __name__ == "__main__":
    unittest.main()
