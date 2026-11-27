from __future__ import annotations

import io
import json
import subprocess
import sys
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from test_install_agy import install_agy
from test_install_omp import install_omp
from test_install_pi import install_pi
from test_installer import install_codex as installer
from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


class PlatformInstaller:
    """Drive one platform's public installer API against the repository payload."""

    def __init__(self, platform, module=None):
        self.platform = platform
        self.module = module
        self.error = installer.InstallError if module is None else module.InstallError
        self.preserved = None if module is None else {"agents"}
        self.label = installer.PLATFORM_LABELS[platform]
        self.manifest = installer._load_manifest(ROOT, platform=platform)
        self.entry = self.manifest["managed_blocks"][0]["target"]

    def _call(self, name, *args, **kwargs):
        if self.module is None:
            return getattr(installer, name)(*args, platform=self.platform, **kwargs)
        return getattr(self.module, name)(*args, **kwargs)

    def plan(self, home, **kwargs):
        return self._call("build_plan", home, ROOT, **kwargs)

    def apply(self, home, **kwargs):
        plan = self.plan(home, skipped_skills=kwargs.get("skipped_skills"))
        return self._call("apply_plan", home, plan["plan_id"], repo_root=ROOT, **kwargs)

    def rollback(self, home):
        return self._call("rollback", home)

    def recover(self, home):
        return self._call("recover", home)

    def cli(self, home, *args):
        argv = [*args, f"--{self.platform}-home", str(home)]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            if self.module is None:
                code = installer.main(argv, platform=self.platform)
            else:
                code = self.module.main(argv)
        return code, out.getvalue(), err.getvalue()

    def write_entry_blocks(self, home):
        """Write this platform's current entry blocks without installation state."""
        for item in self.manifest["managed_blocks"]:
            body = (ROOT / item["source"]).read_text(encoding="utf-8")
            target = home / item["target"]
            text = target.read_text(encoding="utf-8") if target.exists() else ""
            target.write_text(installer._upsert_block(text, item, body), encoding="utf-8")


PLATFORMS = (
    PlatformInstaller("codex"),
    PlatformInstaller("claude"),
    PlatformInstaller("omp", install_omp),
    PlatformInstaller("agy", install_agy),
    PlatformInstaller("pi", install_pi),
)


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


class CrossPlatformTransactionSafetyTests(unittest.TestCase):
    """Behavior every installer must share, exercised through each public CLI module."""

    SKILL = "skills/work-governance"

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def installed_home(self, adapter, name=None):
        home = self.base / (name or adapter.platform)
        home.mkdir()
        adapter.apply(home)
        return home

    def outdate_owned_skill(self, adapter, home):
        """Make the installed skill look like an older owned release so a plan updates it."""
        target = home / self.SKILL
        skill = target / "SKILL.md"
        skill.write_bytes(skill.read_bytes() + b"\nOlder release.\n")
        state_path = home / installer.STATE_NAME
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["directories"][self.SKILL] = installer._tree_hash(target, adapter.preserved)
        state_path.write_text(json.dumps(state), encoding="utf-8")

    def park_foreign_directory(self, home):
        parked = home / "skills/.work-governance.harness-previous"
        (parked / "agents").mkdir(parents=True)
        (parked / "agents/foreign.yaml").write_bytes(b"foreign agent\n")
        (parked / "SKILL.md").write_bytes(b"foreign skill\n")
        return parked

    def backup_entries(self, home):
        root = home / installer.BACKUP_DIR_NAME
        return sorted(path.relative_to(root).as_posix() for path in root.rglob("*")) if root.exists() else []

    def assert_parked_untouched(self, home, parked, backups, state):
        self.assertEqual(b"foreign agent\n", (parked / "agents/foreign.yaml").read_bytes())
        self.assertEqual(b"foreign skill\n", (parked / "SKILL.md").read_bytes())
        self.assertFalse((home / self.SKILL / "agents/foreign.yaml").exists())
        self.assertFalse((home / installer.TRANSACTION_NAME).exists())
        self.assertEqual(backups, self.backup_entries(home))
        self.assertFalse(any("interrupted-" in entry for entry in self.backup_entries(home)))
        self.assertEqual(state, (home / installer.STATE_NAME).read_bytes())

    def test_apply_refuses_preexisting_parked_directory_before_any_write(self):
        for adapter in PLATFORMS:
            with self.subTest(platform=adapter.platform):
                home = self.installed_home(adapter)
                self.outdate_owned_skill(adapter, home)
                plan = adapter.plan(home)
                self.assertEqual("update", next(a["status"] for a in plan["actions"] if a["target"] == self.SKILL))
                parked = self.park_foreign_directory(home)
                backups, state = self.backup_entries(home), (home / installer.STATE_NAME).read_bytes()
                with self.assertRaisesRegex(adapter.error, "Pre-existing temporary directory"):
                    adapter.apply(home)
                self.assert_parked_untouched(home, parked, backups, state)

    def test_rollback_refuses_preexisting_parked_directory_before_any_write(self):
        for adapter in PLATFORMS:
            with self.subTest(platform=adapter.platform):
                home = self.installed_home(adapter)
                parked = self.park_foreign_directory(home)
                backups, state = self.backup_entries(home), (home / installer.STATE_NAME).read_bytes()
                with self.assertRaisesRegex(adapter.error, "Pre-existing temporary directory"):
                    adapter.rollback(home)
                self.assert_parked_untouched(home, parked, backups, state)

    def test_rollback_removes_created_entry_file_and_restores_existing_bytes(self):
        originals = (None, b"user original\n", b"user original", b"user\r\n\r\noriginal\r\n", b"user\n\n")
        for adapter in PLATFORMS:
            for index, original in enumerate(originals):
                with self.subTest(platform=adapter.platform, original=original):
                    home = self.base / f"{adapter.platform}-entry-{index}"
                    home.mkdir()
                    entry = home / adapter.entry
                    if original is not None:
                        entry.write_bytes(original)
                    adapter.apply(home)
                    self.assertIn(adapter.manifest["managed_blocks"][0]["begin"].encode(), entry.read_bytes())
                    adapter.rollback(home)
                    if original is None:
                        self.assertFalse(entry.exists())
                    else:
                        self.assertEqual(original, entry.read_bytes())

    def test_rollback_keeps_text_added_after_the_block_on_its_own_line(self):
        added = b"Always run tests.\n"
        cases = ((None, added), (b"# My rules", b"# My rules\n" + added),
                 (b"# My rules\n", b"# My rules\n" + added))
        for adapter in PLATFORMS:
            for index, (original, expected) in enumerate(cases):
                with self.subTest(platform=adapter.platform, original=original):
                    home = self.base / f"{adapter.platform}-appended-{index}"
                    home.mkdir()
                    entry = home / adapter.entry
                    if original is not None:
                        entry.write_bytes(original)
                    adapter.apply(home)
                    entry.write_bytes(entry.read_bytes() + added)
                    adapter.rollback(home)
                    self.assertEqual(expected, entry.read_bytes())

    def test_codex_block_inserted_before_marker_rolls_back_exactly(self):
        adapter = PLATFORMS[0]
        for original in (b"<!-- general-work-governance:begin -->\nlocal\n",
                         b"intro\n<!-- grill-with-docs:begin -->\nkeep\n<!-- grill-with-docs:end -->\n"):
            with self.subTest(original=original):
                home = self.base / f"codex-insert-{len(original)}"
                home.mkdir()
                entry = home / "AGENTS.md"
                entry.write_bytes(original)
                plan = adapter.plan(home)
                adopt = any(a["status"] == "adopt" for a in plan["actions"])
                adapter.apply(home, adopt_existing=adopt)
                adapter.rollback(home)
                self.assertEqual(original, entry.read_bytes())

    def test_every_new_state_records_its_platform_and_legacy_state_stays_readable(self):
        for adapter in PLATFORMS:
            with self.subTest(platform=adapter.platform):
                home = self.installed_home(adapter)
                path = home / installer.STATE_NAME
                state = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(adapter.platform, state["platform"])
                if adapter.platform == "claude":
                    continue
                legacy = {key: value for key, value in state.items() if key != "platform"}
                path.write_text(json.dumps(legacy), encoding="utf-8")
                plan = adapter.plan(home)
                self.assertTrue(all(a["status"] == "unchanged" for a in plan["actions"]))
                adapter.rollback(home)
                self.assertFalse(path.exists())

    def test_cross_platform_homes_are_refused_with_owner_and_reader_names(self):
        for owner in PLATFORMS:
            state_home = self.installed_home(owner, f"{owner.platform}-owned")
            backup = json.loads((state_home / installer.STATE_NAME).read_text(encoding="utf-8"))["last_backup"]
            block_home = self.base / f"{owner.platform}-blocks"
            block_home.mkdir()
            owner.write_entry_blocks(block_home)
            for reader in PLATFORMS:
                if reader is owner:
                    continue
                expected = f"{reader.label} home is already managed by the {owner.label} harness"
                for kind, home in (("state", state_home), ("block", block_home)):
                    with self.subTest(owner=owner.platform, reader=reader.platform, home=kind):
                        before = sorted(p.relative_to(home).as_posix() for p in home.rglob("*"))
                        with self.assertRaisesRegex(reader.error, expected):
                            reader.plan(home)
                        if kind == "state":
                            with self.assertRaisesRegex(reader.error, expected):
                                reader.rollback(home)
                        code, _, err = reader.cli(home, "plan")
                        self.assertEqual(2, code)
                        self.assertIn(expected, err)
                        if reader.platform != "codex":
                            self.assertNotIn("Codex home", err)
                        after = sorted(p.relative_to(home).as_posix() for p in home.rglob("*")
                                       if p.name != installer.LOCK_NAME)
                        self.assertEqual([p for p in before if p != installer.LOCK_NAME], after)
            transaction = state_home / installer.TRANSACTION_NAME
            transaction.write_text(json.dumps({
                "schema_version": 1, "backup": backup, "backup_digest": "0" * 64, "actions": [],
            }), encoding="utf-8")
            for reader in PLATFORMS:
                if reader is owner:
                    continue
                with self.subTest(owner=owner.platform, reader=reader.platform, command="recover"):
                    with self.assertRaisesRegex(
                        reader.error, f"{reader.label} home is already managed by the {owner.label} harness",
                    ):
                        reader.recover(state_home)
                    self.assertTrue(transaction.is_file())

    def test_missing_home_reports_its_platform_for_every_command(self):
        for adapter in PLATFORMS:
            home = self.base / f"missing-{adapter.platform}"
            for command in ("plan", "rollback", "recover"):
                with self.subTest(platform=adapter.platform, command=command):
                    code, _, err = adapter.cli(home, command)
                    self.assertEqual(2, code)
                    self.assertIn(f"{adapter.label} home is not a normal directory", err)
                    if adapter.platform != "codex":
                        self.assertNotIn("Codex home", err)
                    self.assertFalse(home.exists())

    def test_rollback_refuses_backup_outside_home_for_every_platform(self):
        for adapter in PLATFORMS:
            with self.subTest(platform=adapter.platform):
                home = self.installed_home(adapter)
                path = home / installer.STATE_NAME
                state = json.loads(path.read_text(encoding="utf-8"))
                outside = self.base / f"{adapter.platform}-outside-backup"
                outside.mkdir()
                state["last_backup"] = str(outside)
                path.write_text(json.dumps(state), encoding="utf-8")
                with self.assertRaisesRegex(adapter.error, f"outside {adapter.label} home"):
                    adapter.rollback(home)

    def test_plan_reads_the_manifest_of_the_supplied_source(self):
        for adapter in PLATFORMS:
            with self.subTest(platform=adapter.platform):
                home = self.base / f"{adapter.platform}-source"
                home.mkdir()
                source = self.base / f"{adapter.platform}-checkout"
                (source / "harness").mkdir(parents=True)
                manifest = source / "harness" / installer.MANIFEST_NAMES[adapter.platform]
                manifest.write_text("{", encoding="utf-8")
                with self.assertRaisesRegex(adapter.error, "Cannot read JSON file"):
                    adapter._call("build_plan", home, source)

    def test_all_manifests_validate_and_reject_unsafe_preserved_names(self):
        for adapter in PLATFORMS:
            with self.subTest(platform=adapter.platform):
                manifest = installer._load_manifest(ROOT, platform=adapter.platform)
                self.assertEqual(adapter.preserved is not None, "ignored_source_names" in manifest)
                for names in ("agents", [""], ["a/b"], [".."], ["agents", "agents"], [1]):
                    broken = {**manifest, "ignored_source_names": names}
                    with self.assertRaises(installer.InstallError):
                        installer._validate_manifest(broken, platform=adapter.platform)

    def test_show_diff_preserves_user_agents_and_lists_updates(self):
        for adapter in PLATFORMS[2:]:
            with self.subTest(platform=adapter.platform):
                home = self.installed_home(adapter)
                custom = home / self.SKILL / "agents/custom.yaml"
                custom.parent.mkdir()
                custom.write_bytes(b"keep: true\n")
                self.outdate_owned_skill(adapter, home)
                code, out, err = adapter.cli(home, "plan", "--show-diff")
                self.assertEqual(0, code, err)
                self.assertIn(f"{adapter.label} home: ", out)
                self.assertIn(f"--- {self.SKILL}/SKILL.md", out)
                self.assertNotIn("custom.yaml", out)
                self.assertNotIn("openai.yaml", out)
                code, out, err = adapter.cli(self.installed_home(adapter, f"{adapter.platform}-clean"),
                                             "plan", "--show-diff")
                self.assertEqual(0, code, err)
                self.assertIn("No managed differences.", out)

    def test_shared_block_markers_recognize_current_and_historical_agy_wording(self):
        block = install_agy._manifest()["managed_blocks"][0]
        for wording in ("AGY App/CLI diagnostics", "AGY CLI diagnostics"):
            with self.subTest(wording=wording):
                home = self.base / wording.replace("/", "-").replace(" ", "-")
                home.mkdir()
                (home / "AGENTS.md").write_text(
                    installer._block_text(block["begin"], block["end"], f"Use {wording}.\n"), encoding="utf-8",
                )
                self.assertEqual("agy", installer._managed_block_platform(home))
                with self.assertRaisesRegex(install_omp.InstallError, "already managed by the AGY harness"):
                    install_omp.build_plan(home, ROOT)


class SkippedSkillBlockTests(unittest.TestCase):
    GRILL = "<!-- grill-with-docs:begin -->"

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.agents = self.home / "AGENTS.md"

    def apply(self, skipped, **kwargs):
        plan = installer.build_plan(self.home, ROOT, skipped_skills=skipped)
        return installer.apply_plan(self.home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped, **kwargs)

    def test_skipped_skill_block_is_not_installed(self):
        manifest = installer.select_skill_manifest(installer._load_manifest(ROOT), ["grill-with-docs"])
        self.assertNotIn(self.GRILL, [item["begin"] for item in manifest["managed_blocks"]])
        self.apply(["grill-with-docs"])
        self.assertNotIn(self.GRILL, self.agents.read_text(encoding="utf-8"))
        self.assertIn("<!-- personal-harness:work-governance:begin -->", self.agents.read_text(encoding="utf-8"))
        state = installer._load_state(self.home)
        self.assertFalse(any(key.endswith(self.GRILL) for key in state["blocks"]))
        self.assertTrue(all(a["status"] == "unchanged" for a in installer.build_plan(self.home, ROOT)["actions"]))

    def test_upgrade_with_skip_retires_existing_block_and_rolls_back(self):
        self.apply([])
        installed = self.agents.read_bytes()
        plan = installer.build_plan(self.home, ROOT, skipped_skills=["grill-with-docs"])
        retired = [a for a in plan["actions"] if a["kind"] == "block" and a["status"] == "remove"]
        self.assertEqual([self.GRILL], [a["begin"] for a in retired])
        with self.assertRaisesRegex(installer.InstallError, "allow-removals"):
            self.apply(["grill-with-docs"])
        self.apply(["grill-with-docs"], allow_removals=True)
        self.assertNotIn(self.GRILL, self.agents.read_text(encoding="utf-8"))
        self.assertFalse((self.home / "skills/grill-with-docs").exists())
        installer.rollback(self.home)
        self.assertEqual(installed, self.agents.read_bytes())


if __name__ == "__main__":
    unittest.main()
