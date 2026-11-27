from __future__ import annotations

import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("install_agy", ROOT / "scripts" / "install_agy.py")
assert SPEC and SPEC.loader
install_agy = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = install_agy
SPEC.loader.exec_module(install_agy)


class InstallAgyTests(unittest.TestCase):
    def test_missing_home_reports_agy_and_is_not_created(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name) / "missing-home"
        error = io.StringIO()
        with redirect_stderr(error):
            code = install_agy.main(["plan", "--agy-home", str(home)])
        self.assertEqual(2, code)
        self.assertIn("AGY home is not a normal directory", error.getvalue())
        self.assertNotIn("Codex home", error.getvalue())
        self.assertFalse(home.exists())

    def make_home(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = TemporaryDirectory()
        home = Path(temporary.name) / "config"
        home.mkdir()
        (home / "settings.json").write_text('{"keep": true}\n', encoding="utf-8")
        return temporary, home

    def test_plan_mismatch_leaves_fresh_home_unchanged(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_agy.build_plan(home, ROOT, skipped_skills=["matt-handoff"])
        before = {
            path.relative_to(home): path.read_bytes() if path.is_file() else None
            for path in home.rglob("*")
        }
        for expected, selection in (
            ("stale-plan-id", ["matt-handoff"]),
            (plan["plan_id"], []),
        ):
            with self.subTest(expected=expected, selection=selection):
                with patch.object(install_agy.ic, "installation_lock") as lock:
                    with self.assertRaisesRegex(install_agy.InstallError, "Plan changed"):
                        install_agy.apply_plan(
                            home, expected, repo_root=ROOT, skipped_skills=selection,
                        )
                    lock.assert_not_called()
                self.assertEqual(before, {
                    path.relative_to(home): path.read_bytes() if path.is_file() else None
                    for path in home.rglob("*")
                })

    def test_apply_revalidates_intervening_changes_under_lock(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_agy.build_plan(home, ROOT)
        real_lock = install_agy.ic.installation_lock
        target = home / "AGENTS.md"
        block = install_agy._manifest()["managed_blocks"][0]
        replacement = install_agy.ic._block_text(
            block["begin"], block["end"], "# Added by another writer before lock acquisition\n",
        ).encode("utf-8")

        @contextmanager
        def changing_lock(path: Path):
            with real_lock(path):
                target.write_bytes(replacement)
                yield

        with patch.object(install_agy.ic, "installation_lock", changing_lock):
            with patch.object(install_agy, "build_plan", wraps=install_agy.build_plan) as build:
                with self.assertRaisesRegex(install_agy.InstallError, "Plan changed"):
                    install_agy.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        self.assertEqual(2, build.call_count)
        self.assertIsNone(build.call_args_list[0].kwargs["skipped_skills"])
        self.assertEqual(plan["skipped_skills"], build.call_args_list[1].kwargs["skipped_skills"])
        self.assertEqual(replacement, target.read_bytes())
        self.assertEqual(
            {"settings.json", "AGENTS.md", install_agy.ic.LOCK_NAME},
            {path.name for path in home.iterdir()},
        )

    def test_install_copies_skills_and_inserts_agents_block(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        (home / "AGENTS.md").write_text("# Existing user notes\n", encoding="utf-8")
        plan = install_agy.build_plan(home, ROOT)
        result = install_agy.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        expected = json.loads((ROOT / "harness/agy-manifest.json").read_text(encoding="utf-8"))["harness_version"]
        self.assertEqual(expected, result["harness_version"])
        self.assertTrue((home / "skills" / "work-governance" / "SKILL.md").is_file())
        self.assertTrue((home / "skills" / "work-governance" / "scripts" / "repo_identity.py").is_file())
        self.assertFalse((home / "skills" / "work-governance" / "agents" / "openai.yaml").exists())
        agents = (home / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# Existing user notes", agents)
        self.assertIn("<!-- personal-harness:begin -->", agents)
        self.assertIn("references/platform-adapters.md", agents)
        self.assertNotIn("$work-governance", agents)
        self.assertEqual('{"keep": true}\n', (home / "settings.json").read_text(encoding="utf-8"))
        verified = install_agy.build_plan(home, ROOT)
        self.assertTrue(all(action["status"] == "unchanged" for action in verified["actions"]))

    def test_block_edits_conflict_and_rollback_restores_user_agents(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        (home / "AGENTS.md").write_text("# Keep me\n", encoding="utf-8")
        plan = install_agy.build_plan(home, ROOT)
        install_agy.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        target = home / "AGENTS.md"
        begin = install_agy._manifest()["managed_blocks"][0]["begin"]
        target.write_text(
            target.read_text(encoding="utf-8").replace(
                begin,
                begin + "\n# local overlay",
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(install_agy.InstallError, "will not be overwritten"):
            later = install_agy.build_plan(home, ROOT)
            install_agy.apply_plan(home, later["plan_id"], repo_root=ROOT)
        with self.assertRaisesRegex(install_agy.InstallError, "Locally modified"):
            install_agy.rollback(home)

        empty = Path(temporary.name) / "fresh"
        empty.mkdir()
        first = install_agy.build_plan(empty, ROOT)
        install_agy.apply_plan(empty, first["plan_id"], repo_root=ROOT)
        self.assertTrue((empty / "skills" / "work-governance").exists())
        self.assertTrue((empty / "AGENTS.md").exists())
        install_agy.rollback(empty)
        self.assertFalse((empty / "skills" / "work-governance").exists())
        self.assertFalse((empty / "AGENTS.md").exists())

        self.assertEqual('{"keep": true}\n', (home / "settings.json").read_text(encoding="utf-8"))


    def install_selection(self, home: Path, skipped: list[str]) -> dict:
        plan = install_agy.build_plan(home, ROOT, skipped_skills=skipped)
        install_agy.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped)
        return install_agy._load_state(home)

    def retire_optional(self, home: Path) -> tuple[dict, bytes]:
        previous = self.install_selection(home, [])
        content = (home / "skills/grill-with-docs/SKILL.md").read_bytes()
        plan = install_agy.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
        with self.assertRaisesRegex(install_agy.InstallError, "allow-removals"):
            install_agy.apply_plan(
                home, plan["plan_id"], repo_root=ROOT, skipped_skills=["grill-with-docs"],
            )
        self.assertEqual(previous, install_agy._load_state(home))
        install_agy.apply_plan(
            home, plan["plan_id"], repo_root=ROOT, skipped_skills=["grill-with-docs"],
            allow_removals=True,
        )
        self.assertFalse((home / "skills/grill-with-docs").exists())
        return previous, content

    def test_skip_preserves_unmanaged_provider_without_ownership(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        native = home / "skills/matt-handoff/SKILL.md"
        native.parent.mkdir(parents=True)
        native.write_bytes(b"foreign provider at harness target\n")
        plan = install_agy.build_plan(home, ROOT, skipped_skills=["matt-handoff"])
        self.assertNotIn("skills/matt-handoff", [action["target"] for action in plan["actions"]])
        install_agy.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=["matt-handoff"])
        self.assertEqual(b"foreign provider at harness target\n", native.read_bytes())
        state = install_agy._load_state(home)
        self.assertEqual(2, state["schema_version"])
        self.assertEqual(["matt-handoff"], state["skipped_skills"])
        self.assertNotIn("skills/matt-handoff", state["directories"])
        include = install_agy.build_plan(home, ROOT, skipped_skills=[])
        self.assertEqual("adopt", next(
            action["status"] for action in include["actions"] if action["target"] == "skills/matt-handoff"
        ))
        with self.assertRaisesRegex(install_agy.InstallError, "adopt-existing"):
            install_agy.apply_plan(home, include["plan_id"], repo_root=ROOT, skipped_skills=[])
        install_agy.rollback(home)
        self.assertEqual(b"foreign provider at harness target\n", native.read_bytes())

    def test_selection_is_bound_to_plan_persisted_and_noop_preserves_backup(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        skipped = ["grill-with-docs", "matt-handoff"]
        plan = install_agy.build_plan(home, ROOT, skipped_skills=skipped + ["matt-handoff"])
        self.assertEqual(sorted(skipped), plan["skipped_skills"])
        with self.assertRaisesRegex(install_agy.InstallError, "Plan changed"):
            install_agy.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=[])
        self.assertFalse((home / install_agy.STATE_NAME).exists())
        first = install_agy.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped)
        later = install_agy.build_plan(home, ROOT)
        self.assertEqual(sorted(skipped), later["skipped_skills"])
        state_bytes = (home / install_agy.STATE_NAME).read_bytes()
        second = install_agy.apply_plan(home, later["plan_id"], repo_root=ROOT)
        self.assertTrue(second["unchanged"])
        self.assertEqual(first["backup"], second["backup"])
        self.assertEqual(state_bytes, (home / install_agy.STATE_NAME).read_bytes())

    def test_schema_one_upgrade_preserves_ownership_and_rolls_back_original_value(self) -> None:
        for owned_handoff in (False, True):
            with self.subTest(owned_handoff=owned_handoff):
                temporary, home = self.make_home()
                self.addCleanup(temporary.cleanup)
                previous = self.install_selection(home, [] if owned_handoff else ["matt-handoff"])
                native = home / "skills/handoff/SKILL.md"
                native.parent.mkdir(parents=True)
                native.write_bytes(b"schema-one native handoff\n")
                previous["schema_version"] = 1
                previous.pop("skipped_skills")
                state_path = home / install_agy.STATE_NAME
                state_path.write_text(json.dumps(previous), encoding="utf-8")
                before = state_path.read_bytes()
                plan = install_agy.build_plan(home, ROOT)
                self.assertEqual(previous, install_agy._load_state(home))
                self.assertEqual(before, state_path.read_bytes())
                result = install_agy.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                self.assertNotIn("unchanged", result)
                upgraded = install_agy._load_state(home)
                self.assertEqual(2, upgraded["schema_version"])
                self.assertEqual([], upgraded["skipped_skills"])
                self.assertIn("skills/matt-handoff", upgraded["directories"])
                backup = json.loads((Path(result["backup"]) / "metadata.json").read_text())
                self.assertEqual(previous, backup["previous_state"])
                self.assertEqual(b"schema-one native handoff\n", native.read_bytes())
                self.assertNotIn("skills/handoff", upgraded["directories"])
                install_agy.rollback(home)
                self.assertEqual(previous, json.loads(state_path.read_text()))
                self.assertEqual(b"schema-one native handoff\n", native.read_bytes())
                self.assertEqual(owned_handoff, (home / "skills/matt-handoff").exists())

    def test_invalid_selection_is_rejected_and_historical_names_are_resolved(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        for skipped in (["unknown-skill"], ["handoff"], ["implement"], ["work-governance"], ["../handoff"]):
            with self.subTest(skipped=skipped), self.assertRaises(install_agy.InstallError):
                install_agy.build_plan(home, ROOT, skipped_skills=skipped)
        state = self.install_selection(home, [])
        path = home / install_agy.STATE_NAME
        for value in (None, "matt-handoff", ["../handoff"], ["matt-handoff", "matt-handoff"]):
            with self.subTest(value=value):
                corrupted = dict(state, skipped_skills=value)
                path.write_text(json.dumps(corrupted), encoding="utf-8")
                before = path.read_bytes()
                with self.assertRaises(install_agy.InstallError):
                    install_agy.build_plan(home, ROOT)
                self.assertEqual(before, path.read_bytes())
        historical = dict(state, skipped_skills=["handoff", "implement", "retired-optional"])
        path.write_text(json.dumps(historical), encoding="utf-8")
        before = path.read_bytes()
        self.assertEqual([], install_agy.build_plan(home, ROOT)["skipped_skills"])
        self.assertEqual(historical, install_agy._load_state(home))
        self.assertEqual(before, path.read_bytes())
        plan = install_agy.build_plan(home, ROOT)
        self.assertTrue(all(a["status"] == "unchanged" for a in plan["actions"]))
        result = install_agy.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        self.assertNotIn("unchanged", result)
        self.assertEqual([], install_agy._load_state(home)["skipped_skills"])
        install_agy.rollback(home)
        self.assertEqual(historical, install_agy._load_state(home))
        required = dict(state, skipped_skills=["work-governance"])
        path.write_text(json.dumps(required), encoding="utf-8")
        with self.assertRaises(install_agy.InstallError):
            install_agy.build_plan(home, ROOT)

    def test_state_schema_and_exact_fields_are_validated_without_writes(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        state = self.install_selection(home, [])
        path = home / install_agy.STATE_NAME
        malformed = [
            dict(state, schema_version=version) for version in (0, 3, True, "2")
        ]
        malformed.extend((
            {key: value for key, value in state.items() if key != "skipped_skills"},
            dict(state, unexpected=True),
            dict(state, schema_version=1),
        ))
        for value in malformed:
            with self.subTest(value=value):
                path.write_text(json.dumps(value), encoding="utf-8")
                before = path.read_bytes()
                with self.assertRaises(install_agy.InstallError):
                    install_agy.build_plan(home, ROOT)
                self.assertEqual(before, path.read_bytes())
                self.assertFalse((home / install_agy.TRANSACTION_NAME).exists())

    def test_retired_optional_restore_preserves_state_and_unrelated_agents_text(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        previous, content = self.retire_optional(home)
        agents = home / "AGENTS.md"
        agents.write_text(agents.read_text() + "\n# Added user notes\n", encoding="utf-8")
        install_agy.rollback(home)
        self.assertEqual(content, (home / "skills/grill-with-docs/SKILL.md").read_bytes())
        self.assertEqual(previous, install_agy._load_state(home))
        self.assertIn("# Added user notes", agents.read_text())

    def test_retirement_refuses_modified_or_missing_owned_skill(self) -> None:
        for missing in (False, True):
            with self.subTest(missing=missing):
                temporary, home = self.make_home()
                self.addCleanup(temporary.cleanup)
                self.install_selection(home, [])
                target = home / "skills/grill-with-docs/SKILL.md"
                if missing:
                    target.unlink()
                else:
                    target.write_bytes(target.read_bytes() + b"\nlocal edits\n")
                plan = install_agy.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
                with self.assertRaisesRegex(install_agy.InstallError, "Locally modified"):
                    install_agy.apply_plan(
                        home, plan["plan_id"], repo_root=ROOT,
                        skipped_skills=["grill-with-docs"], allow_removals=True,
                    )

    def test_rollback_refuses_any_replacement_at_retired_target(self) -> None:
        for replacement in ("empty", "file", "provider", "link"):
            with self.subTest(replacement=replacement):
                temporary, home = self.make_home()
                self.addCleanup(temporary.cleanup)
                self.retire_optional(home)
                target = home / "skills/grill-with-docs"
                if replacement == "file":
                    target.write_bytes(b"native provider")
                elif replacement == "link":
                    try:
                        target.symlink_to(home / "missing-provider", target_is_directory=True)
                    except (OSError, NotImplementedError):
                        continue
                else:
                    target.mkdir()
                    if replacement == "provider":
                        (target / "SKILL.md").write_bytes(b"native provider")
                state = (home / install_agy.STATE_NAME).read_bytes()
                with self.assertRaises(install_agy.InstallError):
                    install_agy.rollback(home)
                self.assertEqual(state, (home / install_agy.STATE_NAME).read_bytes())
                self.assertFalse((home / install_agy.TRANSACTION_NAME).exists())
                if replacement == "file":
                    self.assertEqual(b"native provider", target.read_bytes())
                elif replacement == "link":
                    self.assertTrue(target.is_symlink())
                elif replacement == "empty":
                    self.assertEqual([], list(target.iterdir()))
                else:
                    self.assertEqual(b"native provider", (target / "SKILL.md").read_bytes())

    def test_interrupted_rollback_guards_retired_target_and_recovers(self) -> None:
        for restored in (False, True):
            with self.subTest(restored=restored):
                temporary, home = self.make_home()
                self.addCleanup(temporary.cleanup)
                previous, content = self.retire_optional(home)
                restore = install_agy._restore_backup

                def interrupt(*args):
                    if restored:
                        restore(*args)
                    raise OSError("interrupted rollback")

                with patch.object(install_agy, "_restore_backup", side_effect=interrupt):
                    with self.assertRaisesRegex(install_agy.InstallError, "Rollback failed"):
                        install_agy.rollback(home)
                transaction = json.loads((home / install_agy.TRANSACTION_NAME).read_text())
                retired = next(a for a in transaction["actions"] if a["target"] == "skills/grill-with-docs")
                self.assertIsNone(retired["current"])
                self.assertIsNotNone(retired["desired"])
                target = home / "skills/grill-with-docs"
                if restored:
                    (target / "SKILL.md").write_bytes(content + b"\nexternal edit\n")
                else:
                    target.mkdir()
                with self.assertRaisesRegex(install_agy.InstallError, "recovery refused"):
                    install_agy.recover(home)
                self.assertTrue((home / install_agy.TRANSACTION_NAME).is_file())
                if restored:
                    self.assertEqual(content + b"\nexternal edit\n", (target / "SKILL.md").read_bytes())
                    (target / "SKILL.md").write_bytes(content)
                else:
                    self.assertEqual([], list(target.iterdir()))
                    target.rmdir()
                install_agy.recover(home)
                self.assertEqual(previous, install_agy._load_state(home))
                self.assertEqual(content, (target / "SKILL.md").read_bytes())
                self.assertFalse((home / install_agy.TRANSACTION_NAME).exists())

    def make_historical_cross_platform_fixture(
        self, home: Path, *, phase: str, committed: bool,
        corrupt_old_backup: bool = False, include_block: bool = True,
    ) -> dict[str, object]:
        omp_backup = home / install_agy.ic.BACKUP_DIR_NAME / "omp-fixture"
        state = {
            "schema_version": 2,
            "harness_version": "0.9.16",
            "installed_at": "2026-01-01T00:00:00+00:00",
            "source_repo": str(ROOT),
            "directories": {},
            "blocks": {},
            "last_backup": str(omp_backup),
            "skipped_skills": [],
        }
        omp_backup.mkdir(parents=True)
        if corrupt_old_backup:
            (omp_backup / "metadata.json").write_text("{", encoding="utf-8")
        else:
            (omp_backup / "metadata.json").write_text(
                json.dumps({"manifest": {"platform": "omp"}}), encoding="utf-8",
            )
        (home / install_agy.STATE_NAME).write_text(json.dumps(state), encoding="utf-8")
        if include_block:
            block = install_agy._manifest()["managed_blocks"][0]
            (home / "AGENTS.md").write_text(
                install_agy.ic._block_text(
                    block["begin"], block["end"], "`RULES.md` for OMP orchestration.\n",
                ),
                encoding="utf-8",
            )
        backup = home / ".personal-agent-harness-backups" / "agy-fixture"
        backup.mkdir(parents=True)
        metadata_path = backup / "metadata.json"
        metadata_path.write_text(
            json.dumps({"manifest": install_agy._manifest(), "previous_state": state}),
            encoding="utf-8",
        )
        record = {
            "schema_version": 1,
            "backup": str(backup),
            "backup_digest": install_agy.ic._sha256(metadata_path.read_bytes()),
            "actions": [],
            "committed": committed,
            "restoring": phase == "restore",
            "phase": phase,
            "unmanaged_stashes": {},
        }
        (home / install_agy.TRANSACTION_NAME).write_text(json.dumps(record), encoding="utf-8")
        return state

    def test_recover_handles_historical_cross_platform_transaction(self) -> None:
        for phase, committed in (("cleanup", True), ("apply", False), ("restore", False)):
            with self.subTest(phase=phase):
                temporary, home = self.make_home()
                self.addCleanup(temporary.cleanup)
                state = self.make_historical_cross_platform_fixture(
                    home, phase=phase, committed=committed,
                )
                result = install_agy.recover(home)
                self.assertEqual(committed, result.get("committed", False))
                self.assertFalse((home / install_agy.TRANSACTION_NAME).exists())
                self.assertEqual(state, install_agy._load_state(home))

    def test_recover_tolerates_damaged_older_backup(self) -> None:
        for phase in ("apply", "restore"):
            with self.subTest(phase=phase):
                temporary, home = self.make_home()
                self.addCleanup(temporary.cleanup)
                state = self.make_historical_cross_platform_fixture(
                    home, phase=phase, committed=False, corrupt_old_backup=True,
                )
                install_agy.recover(home)
                self.assertFalse((home / install_agy.TRANSACTION_NAME).exists())
                self.assertEqual(state, install_agy._load_state(home))

    def test_recover_refuses_unattributable_state(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        self.make_historical_cross_platform_fixture(
            home, phase="apply", committed=False, corrupt_old_backup=True,
            include_block=False,
        )
        backup = home / ".personal-agent-harness-backups" / "agy-fixture"
        metadata_path = backup / "metadata.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata["previous_state"] = None
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        transaction_path = home / install_agy.TRANSACTION_NAME
        transaction = json.loads(transaction_path.read_text(encoding="utf-8"))
        transaction["backup_digest"] = install_agy.ic._sha256(metadata_path.read_bytes())
        transaction_path.write_text(json.dumps(transaction), encoding="utf-8")
        with self.assertRaisesRegex(install_agy.InstallError, "does not identify its platform"):
            install_agy.recover(home)
        self.assertTrue(transaction_path.is_file())

    def test_cli_selection_options_are_restricted_and_forwarded(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(0, install_agy.main([
                "plan", "--agy-home", str(home), "--skip-skill", "matt-handoff",
            ]))
            for command in ("rollback", "recover"):
                with self.assertRaises(SystemExit) as error:
                    install_agy.main([command, "--agy-home", str(home), "--all-skills"])
                self.assertEqual(2, error.exception.code)
            with self.assertRaises(SystemExit):
                install_agy.main([
                    "plan", "--agy-home", str(home), "--all-skills", "--skip-skill", "matt-handoff",
                ])
            plan = install_agy.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
            self.assertEqual(0, install_agy.main([
                "apply", "--agy-home", str(home), "--expected-plan", plan["plan_id"],
                "--skip-skill", "grill-with-docs",
            ]))
        self.assertEqual(["grill-with-docs"], install_agy._load_state(home)["skipped_skills"])

    def test_shared_base_is_the_codex_installer(self) -> None:
        self.assertEqual("install_codex.py", install_agy.BASE_MODULE_NAME)
        self.assertEqual(
            (ROOT / "scripts" / "install_codex.py").resolve(),
            Path(install_agy.ic.__file__).resolve(),
        )

    def test_missing_shared_base_is_reported_clearly(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        with self.assertRaisesRegex(RuntimeError, "Shared installer base is missing"):
            install_agy._load_codex_installer(Path(temporary.name))


if __name__ == "__main__":
    unittest.main()
