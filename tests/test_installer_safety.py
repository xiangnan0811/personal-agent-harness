from __future__ import annotations

import json
import subprocess
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from test_installer import install_codex as installer
from windows_test_support import TemporaryDirectory


class InstallerSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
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
        plan = installer.build_plan(self.home, repo, skipped_skills=kwargs.get("skipped_skills"))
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
        def interrupt(source, target, **options):
            nonlocal calls
            original(source, target, **options)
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
def copy(s,t,**options):
    original_copy(s,t,**options)
    if phase == "directory": os._exit(73)
def write(p,d,**kwargs):
    original_write(p,d,**kwargs)
    if (phase == "block" and p.name == "AGENTS.md") or (phase == "state" and p.name == i.STATE_NAME): os._exit(73)
def replace(s,t):
    original_replace(s,t)
    if phase == "rename" and str(t).endswith(".harness-previous"): os._exit(73)
i._copy_directory_atomic, i._atomic_write, i.os.replace = copy, write, replace
if phase == "recover":
    i._restore_backup = lambda *_args, **_kwargs: os._exit(73)
    i.recover(home, repo)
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
                if phase == "rename":
                    self.killed_upgrade(old, new, "recover")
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
        def skip_retirement_once(path, data, **kwargs):
            nonlocal skipped
            if path.name == "AGENTS.md" and not skipped:
                skipped = True
                return
            original(path, data, **kwargs)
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

    def test_skipping_foreign_content_never_acquires_ownership(self):
        repo = self.repo("1.0.0", ("a", "optional"))
        target = self.home / "skills/optional"
        target.mkdir(parents=True)
        payload = target / "SKILL.md"
        payload.write_bytes(b"native provider\n")
        plan = installer.build_plan(self.home, repo, skipped_skills=["optional"])
        self.assertFalse(any(a["target"] == "skills/optional" for a in plan["actions"]))
        self.assertNotIn("skills/optional", installer.render_diff(self.home, plan, repo))
        self.apply(repo, skipped_skills=["optional"])
        state = installer._load_state(self.home)
        self.assertEqual(2, state["schema_version"])
        self.assertEqual(["optional"], state["skipped_skills"])
        self.assertNotIn("skills/optional", state["directories"])
        self.assertEqual(b"native provider\n", payload.read_bytes())
        self.assertEqual(["optional"], installer.build_plan(self.home, repo)["skipped_skills"])
        included = installer.build_plan(self.home, repo, skipped_skills=[])
        self.assertEqual("adopt", next(a["status"] for a in included["actions"] if a["target"] == "skills/optional"))
        with self.assertRaisesRegex(installer.InstallError, "adopt-existing"):
            installer.apply_plan(self.home, included["plan_id"], repo_root=repo, skipped_skills=[])
        self.assertEqual(b"native provider\n", payload.read_bytes())
        self.apply(repo, skipped_skills=[], adopt_existing=True)
        self.assertEqual([], installer._load_state(self.home)["skipped_skills"])
        installer.rollback(self.home, repo)
        self.assertEqual(state, installer._load_state(self.home))
        self.assertEqual(b"native provider\n", payload.read_bytes())

    def test_identical_foreign_skipped_content_is_not_owned(self):
        repo = self.repo("1.0.0", ("a", "optional"))
        target = self.home / "skills/optional"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("1.0.0")
        self.apply(repo, skipped_skills=["optional"])
        self.assertNotIn("skills/optional", installer._load_state(self.home)["directories"])
        installer.rollback(self.home, repo)
        self.assertEqual("1.0.0", (target / "SKILL.md").read_text())

    def test_selection_retirement_round_trips_payload_and_selection(self):
        repo = self.repo("1.0.0", ("a", "optional"))
        self.apply(repo)
        previous = installer._load_state(self.home)
        plan = installer.build_plan(self.home, repo, skipped_skills=["optional"])
        retired = next(a for a in plan["actions"] if a["target"] == "skills/optional")
        self.assertEqual("remove", retired["status"])
        self.assertIn("skills/optional", installer.render_diff(self.home, plan, repo))
        with self.assertRaisesRegex(installer.InstallError, "allow-removals"):
            installer.apply_plan(self.home, plan["plan_id"], repo_root=repo, skipped_skills=["optional"])
        self.assertEqual(previous, installer._load_state(self.home))
        result = self.apply(repo, skipped_skills=["optional"], allow_removals=True)
        self.assertFalse((self.home / "skills/optional").exists())
        metadata = json.loads((Path(result["backup"]) / "backup.json").read_text())
        self.assertEqual(previous, metadata["previous_state"])
        self.assertIn("skills/optional", {i["target"] for i in metadata["manifest"]["managed_directories"]})
        installer.rollback(self.home, repo)
        self.assertEqual(previous, installer._load_state(self.home))
        self.assertEqual("1.0.0", (self.home / "skills/optional/SKILL.md").read_text())

    def test_edited_or_missing_skipped_managed_payload_is_a_conflict(self):
        repo = self.repo("1.0.0", ("a", "optional"))
        self.apply(repo)
        payload = self.home / "skills/optional/SKILL.md"
        for content in ("personal edit", None):
            with self.subTest(content=content):
                if content is None:
                    payload.unlink()
                else:
                    payload.write_text(content)
                plan = installer.build_plan(self.home, repo, skipped_skills=["optional"])
                self.assertEqual("conflict", next(a["status"] for a in plan["actions"] if a["target"] == "skills/optional"))
                with self.assertRaisesRegex(installer.InstallError, "Locally modified"):
                    installer.apply_plan(
                        self.home, plan["plan_id"], repo_root=repo,
                        skipped_skills=["optional"], allow_removals=True,
                    )
                self.assertEqual([], installer._load_state(self.home)["skipped_skills"])

    def test_schema_one_migrates_without_payload_changes_and_restores_exact_value(self):
        repo = self.repo("1.0.0")
        self.apply(repo)
        state_path = self.home / installer.STATE_NAME
        previous = installer._load_state(self.home)
        previous["schema_version"] = 1
        previous.pop("skipped_skills")
        state_path.write_text(json.dumps(previous))
        raw = state_path.read_bytes()
        self.assertEqual(previous, installer._load_state(self.home))
        self.assertEqual(raw, state_path.read_bytes())
        plan = installer.build_plan(self.home, repo)
        self.assertTrue(all(a["status"] == "unchanged" for a in plan["actions"]))
        result = installer.apply_plan(self.home, plan["plan_id"], repo_root=repo)
        self.assertFalse(result.get("unchanged", False))
        self.assertEqual(2, installer._load_state(self.home)["schema_version"])
        metadata_path = Path(result["backup"]) / "backup.json"
        metadata = json.loads(metadata_path.read_text())
        self.assertEqual(previous, metadata["previous_state"])
        unchanged_metadata = metadata_path.read_bytes()
        installer._load_backup_metadata(metadata_path.parent, repo)
        self.assertEqual(unchanged_metadata, metadata_path.read_bytes())
        installer.rollback(self.home, repo)
        self.assertEqual(previous, installer._load_state(self.home))
        self.assertEqual("1.0.0", (self.home / "skills/a/SKILL.md").read_text())

    def test_retired_saved_selection_is_dropped_via_state_only_apply(self):
        repo = self.repo("1.0.0")
        self.apply(repo)
        state_path = self.home / installer.STATE_NAME
        previous = installer._load_state(self.home)
        previous["skipped_skills"] = ["retired-method"]
        state_path.write_text(json.dumps(previous))
        plan = installer.build_plan(self.home, repo)
        self.assertEqual([], plan["skipped_skills"])
        self.assertTrue(all(a["status"] == "unchanged" for a in plan["actions"]))
        result = installer.apply_plan(self.home, plan["plan_id"], repo_root=repo)
        self.assertFalse(result.get("unchanged", False))
        self.assertEqual([], installer._load_state(self.home)["skipped_skills"])
        installer.rollback(self.home, repo)
        self.assertEqual(previous, installer._load_state(self.home))

    def test_state_schema_and_selection_validation_is_exact_and_nonmutating(self):
        repo = self.repo("1.0.0")
        self.apply(repo)
        path = self.home / installer.STATE_NAME
        valid = installer._load_state(self.home)
        malformed = [
            {**valid, "extra": True},
            {k: v for k, v in valid.items() if k != "skipped_skills"},
            {**valid, "schema_version": 1},
            {**valid, "schema_version": 3},
            {**valid, "schema_version": True},
        ]
        for selection in (None, {}, "a", ["a", "a"], ["../a"], ["skills/a"], [1], ["NUL"]):
            malformed.append({**valid, "skipped_skills": selection})
        for value in malformed:
            with self.subTest(value=value):
                before = json.loads(json.dumps(value))
                with self.assertRaises(installer.InstallError):
                    installer._validate_state(value, path)
                self.assertEqual(before, value)
        valid["skipped_skills"] = ["retired-method"]
        before = json.loads(json.dumps(valid))
        self.assertEqual(before, installer._validate_state(valid, path))
        self.assertEqual(before, valid)

    def test_changed_selection_rejected_before_installation_changes(self):
        repo = self.repo("1.0.0", ("a", "optional"))
        plan = installer.build_plan(self.home, repo, skipped_skills=["optional"])
        different = installer.build_plan(self.home, repo, skipped_skills=[])
        self.assertNotEqual(plan["plan_id"], different["plan_id"])
        with self.assertRaisesRegex(installer.InstallError, "Plan changed"):
            installer.apply_plan(self.home, plan["plan_id"], repo_root=repo, skipped_skills=[])
        self.assertEqual([], list(self.home.iterdir()))

    def test_apply_revalidates_plan_after_acquiring_lock(self):
        repo = self.repo("1.0.0")
        plan = installer.build_plan(self.home, repo)
        original_lock = installer.installation_lock

        @contextmanager
        def lock_and_change_source(home):
            with original_lock(home):
                (repo / "src/a/SKILL.md").write_text("changed after preflight")
                yield

        with patch.object(installer, "installation_lock", side_effect=lock_and_change_source):
            with self.assertRaisesRegex(installer.InstallError, "Plan changed"):
                installer.apply_plan(self.home, plan["plan_id"], repo_root=repo)
        self.assertEqual([installer.LOCK_NAME], [path.name for path in self.home.iterdir()])

    def test_selection_retirement_rollback_refuses_replacement_provider(self):
        repo = self.repo("1.0.0", ("a", "optional"))
        self.apply(repo)
        self.apply(repo, skipped_skills=["optional"], allow_removals=True)
        previous = installer._load_state(self.home)
        target = self.home / "skills/optional"
        target.mkdir()
        with self.assertRaisesRegex(installer.InstallError, "rollback refused"):
            installer.rollback(self.home, repo)
        self.assertTrue(target.is_dir())
        self.assertEqual(previous, installer._load_state(self.home))

    def test_interrupted_selection_publication_restores_previous_ownership(self):
        repo = self.repo("1.0.0", ("a", "optional"))
        self.apply(repo)
        state_path = self.home / installer.STATE_NAME
        previous = installer._load_state(self.home)
        previous["schema_version"] = 1
        previous.pop("skipped_skills")
        state_path.write_text(json.dumps(previous))
        original_write = installer._atomic_write
        interrupted = False

        def interrupt_after_state(path, data, **kwargs):
            nonlocal interrupted
            original_write(path, data, **kwargs)
            if path.name == installer.STATE_NAME and not interrupted:
                interrupted = True
                raise KeyboardInterrupt()

        with patch.object(installer, "_atomic_write", side_effect=interrupt_after_state):
            with self.assertRaisesRegex(installer.InstallError, "previous managed content was restored"):
                self.apply(repo, skipped_skills=["optional"], allow_removals=True)
        self.assertEqual(previous, installer._load_state(self.home))
        self.assertEqual("1.0.0", (self.home / "skills/optional/SKILL.md").read_text())
        self.assertFalse((self.home / installer.TRANSACTION_NAME).exists())


if __name__ == "__main__":
    unittest.main()
