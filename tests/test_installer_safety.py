from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_installer import install_codex as installer


class InstallerSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "home"
        self.home.mkdir()

    def repo(self, version, names=("a",), block=True):
        repo = self.base / version
        (repo / "harness").mkdir(parents=True)
        manifest = {"schema_version": 1, "harness_version": version, "platform": "codex",
                    "managed_directories": [{"source": f"src/{n}", "target": f"skills/{n}"} for n in names],
                    "managed_blocks": ([{"source": "block.md", "target": "AGENTS.md", "begin": "<!-- a -->",
                                         "end": "<!-- z -->"}] if block else []), "excluded_targets": []}
        (repo / "harness/manifest.json").write_text(json.dumps(manifest))
        (repo / "block.md").write_text(version)
        for name in names:
            path = repo / "src" / name
            path.mkdir(parents=True)
            (path / "SKILL.md").write_text(version)
        return repo

    def apply(self, repo, **kwargs):
        plan = installer.build_plan(self.home, repo)
        return installer.apply_plan(self.home, plan["plan_id"], repo_root=repo, **kwargs)

    def test_retirement_requires_permission_and_round_trips(self):
        old = self.repo("1.0.0", ("a", "retired"))
        new = self.repo("2.0.0", block=False)
        self.apply(old)
        plan = installer.build_plan(self.home, new)
        self.assertEqual(2, sum(a["status"] == "remove" for a in plan["actions"]))
        with self.assertRaisesRegex(installer.InstallError, "allow-removals"):
            self.apply(new)
        self.apply(new, allow_removals=True)
        self.assertFalse((self.home / "skills/retired").exists())
        self.assertNotIn("<!-- a -->", (self.home / "AGENTS.md").read_text())
        installer.rollback(self.home, new)
        self.assertEqual("1.0.0", (self.home / "skills/retired/SKILL.md").read_text())
        self.assertIn("1.0.0", (self.home / "AGENTS.md").read_text())

    def test_edited_retired_component_is_not_removed(self):
        old = self.repo("1.0.0", ("a", "retired"))
        new = self.repo("2.0.0")
        self.apply(old)
        (self.home / "skills/retired/SKILL.md").write_text("personal")
        with self.assertRaisesRegex(installer.InstallError, "Locally modified"):
            self.apply(new, allow_removals=True)

    def test_backup_corruption_refused_before_writes(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        result = self.apply(new)
        (Path(result["backup"]) / "directories/skills/a/SKILL.md").write_text("damaged")
        with self.assertRaisesRegex(installer.InstallError, "integrity"):
            installer.rollback(self.home, new)
        self.assertEqual("2.0.0", (self.home / "skills/a/SKILL.md").read_text())

    def test_legacy_v2_backup_is_readable(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        backup = Path(self.apply(new)["backup"])
        metadata = json.loads((backup / "backup.json").read_text())
        metadata["schema_version"] = 2
        (backup / "backup.json").write_text(json.dumps(metadata))
        (backup / "integrity.json").unlink()
        installer.rollback(self.home, new)
        self.assertEqual("1.0.0", (self.home / "skills/a/SKILL.md").read_text())

    def test_manifest_rejects_exclusions_aliases_and_overlap(self):
        repo = self.repo("1.0.0")
        original = installer._load_manifest(repo)
        for target, excluded in (("agents", ["agents"]), ("skills", ["skills/.system"]),
                                 ("SKILLS/a", ["skills/A"]), ("skills/a.", []), ("skills/../a", []),
                                 ("skills\\a", []), ("skills/NUL", []), (installer.STATE_NAME, [])):
            with self.subTest(target=target):
                manifest = json.loads(json.dumps(original))
                manifest["managed_directories"][0]["target"] = target
                manifest["excluded_targets"] = excluded
                with self.assertRaises(installer.InstallError):
                    installer._validate_manifest(manifest)
        manifest = json.loads(json.dumps(original))
        manifest["managed_directories"].append({"source": "src/b", "target": "skills/a/b"})
        with self.assertRaisesRegex(installer.InstallError, "Overlapping"):
            installer._validate_manifest(manifest)

    def test_keyboard_interrupt_restores_old_release(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        original = installer._copy_directory_atomic
        calls = 0
        def interrupt(source, target):
            nonlocal calls
            original(source, target)
            calls += 1
            if calls == 1:
                raise KeyboardInterrupt()
        with patch.object(installer, "_copy_directory_atomic", side_effect=interrupt):
            with self.assertRaises(installer.InstallError):
                self.apply(new)
        self.assertEqual("1.0.0", (self.home / "skills/a/SKILL.md").read_text())
        self.assertFalse((self.home / installer.TRANSACTION_NAME).exists())

    def killed_upgrade(self, old, new, phase):
        code = '''
import sys, os
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import install_codex as i
home, repo, phase = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
original_copy, original_write, original_replace = i._copy_directory_atomic, i._atomic_write, i.os.replace
def copy(s,t):
    original_copy(s,t)
    if phase == "directory": os._exit(73)
def write(p,d):
    original_write(p,d)
    if (phase == "block" and p.name == "AGENTS.md") or (phase == "state" and p.name == i.STATE_NAME): os._exit(73)
def replace(s,t):
    original_replace(s,t)
    if phase == "rename" and str(t).endswith(".harness-previous"): os._exit(73)
i._copy_directory_atomic, i._atomic_write, i.os.replace = copy, write, replace
i.apply_plan(home, i.build_plan(home,repo)["plan_id"], repo_root=repo)
'''
        result = subprocess.run([sys.executable, "-B", "-c", code, str(Path(installer.__file__).parent),
                                 str(self.home), str(new), phase], capture_output=True, text=True)
        self.assertEqual(73, result.returncode, result.stderr)

    def test_process_death_at_directory_block_state_and_rename(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        for phase in ("directory", "block", "state", "rename"):
            with self.subTest(phase=phase):
                self.killed_upgrade(old, new, phase)
                with self.assertRaisesRegex(installer.InstallError, "recover"):
                    installer.build_plan(self.home, new)
                installer.recover(self.home, new)
                self.assertEqual("1.0.0", (self.home / "skills/a/SKILL.md").read_text())
                self.assertEqual("1.0.0", installer._load_state(self.home)["harness_version"])
                self.assertFalse((self.home / installer.TRANSACTION_NAME).exists())

    def test_recovery_refuses_post_interruption_edit(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        self.killed_upgrade(old, new, "directory")
        (self.home / "skills/a/SKILL.md").write_text("personal edit")
        with self.assertRaisesRegex(installer.InstallError, "changed since interruption"):
            installer.recover(self.home, new)
        self.assertEqual("personal edit", (self.home / "skills/a/SKILL.md").read_text())

    def test_corrupt_actions_cannot_bypass_recovery_conflict_checks(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        self.killed_upgrade(old, new, "directory")
        target = self.home / "skills/a/SKILL.md"
        target.write_text("personal edit")
        path = self.home / installer.TRANSACTION_NAME
        record = json.loads(path.read_text())
        record["actions"] = []
        path.write_text(json.dumps(record))
        with self.assertRaisesRegex(installer.InstallError, "transaction actions"):
            installer.recover(self.home, new)
        self.assertEqual("personal edit", target.read_text())

    def test_retired_block_must_be_absent_before_ownership_is_removed(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0", block=False)
        self.apply(old)
        original = installer._atomic_write
        skipped = False
        def skip_retirement_once(path, data):
            nonlocal skipped
            if path.name == "AGENTS.md" and not skipped:
                skipped = True
                return
            original(path, data)
        with patch.object(installer, "_atomic_write", side_effect=skip_retirement_once):
            with self.assertRaisesRegex(installer.InstallError, "action verification"):
                self.apply(new, allow_removals=True)
        self.assertEqual("1.0.0", installer._load_state(self.home)["harness_version"])
        self.assertTrue(installer._load_state(self.home)["blocks"])

    def test_lock_prevents_second_mutator(self):
        repo = self.repo("1.0.0")
        with installer.installation_lock(self.home):
            with self.assertRaisesRegex(installer.InstallError, "in progress"):
                self.apply(repo)

    def test_noop_apply_preserves_previous_rollback_point(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        result = self.apply(new)
        repeated = self.apply(new)
        self.assertTrue(repeated["unchanged"])
        self.assertEqual(result["backup"], repeated["backup"])
        installer.rollback(self.home, new)
        self.assertEqual("1.0.0", installer._load_state(self.home)["harness_version"])

    def test_preexisting_parked_directory_is_never_claimed(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        parked = self.home / "skills/.a.harness-previous"
        parked.mkdir()
        (parked / "personal.txt").write_text("untouched")
        with self.assertRaisesRegex(installer.InstallError, "Pre-existing"):
            self.apply(new)
        self.assertEqual("untouched", (parked / "personal.txt").read_text())
        self.assertFalse((self.home / installer.TRANSACTION_NAME).exists())

    def test_outside_block_edit_survives_interrupted_upgrade_recovery(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        self.killed_upgrade(old, new, "block")
        path = self.home / "AGENTS.md"
        path.write_text("new personal text\n" + path.read_text())
        installer.recover(self.home, new)
        self.assertTrue(path.read_text().startswith("new personal text\n"))
        self.assertIn("1.0.0", path.read_text())

    def test_schema_downgrade_does_not_bypass_integrity(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        backup = Path(self.apply(new)["backup"])
        metadata = json.loads((backup / "backup.json").read_text())
        metadata["schema_version"] = 2
        (backup / "backup.json").write_text(json.dumps(metadata))
        with self.assertRaisesRegex(installer.InstallError, "integrity"):
            installer.rollback(self.home, new)

    def test_interrupted_rollback_can_recover_its_preoperation_release(self):
        old, new = self.repo("1.0.0"), self.repo("2.0.0")
        self.apply(old)
        self.apply(new)
        code = '''
import sys, os
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import install_codex as i
original = i._copy_directory_atomic
def copy(s,t):
    original(s,t)
    os._exit(74)
i._copy_directory_atomic = copy
i.rollback(Path(sys.argv[2]), Path(sys.argv[3]))
'''
        result = subprocess.run([sys.executable, "-B", "-c", code, str(Path(installer.__file__).parent),
                                 str(self.home), str(new)], capture_output=True, text=True)
        self.assertEqual(74, result.returncode, result.stderr)
        installer.recover(self.home, new)
        self.assertEqual("2.0.0", installer._load_state(self.home)["harness_version"])
        self.assertEqual("2.0.0", (self.home / "skills/a/SKILL.md").read_text())
        installer.rollback(self.home, new)
        self.assertEqual("1.0.0", installer._load_state(self.home)["harness_version"])

    def test_unmanaged_bom_and_crlf_are_preserved(self):
        repo = self.repo("1.0.0")
        path = self.home / "AGENTS.md"
        prefix = b"\xef\xbb\xbfpersonal\r\n\r\n"
        path.write_bytes(prefix)
        self.apply(repo)
        self.assertTrue(path.read_bytes().startswith(prefix))
        installer.rollback(self.home, repo)
        self.assertTrue(path.read_bytes().startswith(prefix))


if __name__ == "__main__":
    unittest.main()
