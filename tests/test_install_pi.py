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
SPEC = importlib.util.spec_from_file_location("install_pi", ROOT / "scripts" / "install_pi.py")
assert SPEC and SPEC.loader
install_pi = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = install_pi
SPEC.loader.exec_module(install_pi)


class InstallPiTests(unittest.TestCase):
    def test_missing_home_reports_pi_and_is_not_created(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name) / "missing-home"
        error = io.StringIO()
        with redirect_stderr(error):
            code = install_pi.main(["plan", "--pi-home", str(home)])
        self.assertEqual(2, code)
        self.assertIn("Pi home is not a normal directory", error.getvalue())
        self.assertNotIn("Codex home", error.getvalue())
        self.assertFalse(home.exists())

    def make_home(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = TemporaryDirectory()
        home = Path(temporary.name) / "config"
        home.mkdir()
        (home / "settings.json").write_text('{"keep": true}\n', encoding="utf-8")
        return temporary, home

    def test_override_notice_is_advisory_and_preserves_apply_json(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        override = home / "AGENTS.override.md"
        original = b"Personal instructions.\n"
        for present in (False, True):
            with self.subTest(present=present):
                if present:
                    override.write_bytes(original)
                plan = install_pi.build_plan(home, ROOT)
                for command in (["plan"], ["apply", "--expected-plan", plan["plan_id"]]):
                    out, err = io.StringIO(), io.StringIO()
                    with redirect_stdout(out), redirect_stderr(err):
                        result = install_pi.main([*command, "--pi-home", str(home)])
                    self.assertEqual(0, result, err.getvalue())
                    self.assertEqual(present, "AGENTS.override.md" in err.getvalue())
                    if command[0] == "apply":
                        self.assertEqual(plan["plan_id"], json.loads(out.getvalue())["plan_id"])
                if present:
                    self.assertEqual(original, override.read_bytes())

    def test_adoption_notice_follows_validated_plan_and_requires_consent(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        native = home / "skills" / "pah-review" / "SKILL.md"
        native.parent.mkdir(parents=True)
        native.write_bytes(b"Native review provider.\n")

        def run(*args: str) -> tuple[int, str, str]:
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = install_pi.main([*args, "--pi-home", str(home)])
            return code, out.getvalue(), err.getvalue()

        plan = install_pi.build_plan(home)
        plan_id = plan["plan_id"]
        notice = f"unmanaged content at {Path(plan['pi_home']) / 'skills' / 'pah-review'}"
        code, output, err = run("plan")
        self.assertEqual(0, code, err)
        self.assertIn(notice, err)
        self.assertIn(f"Plan ID: {plan_id}", output)
        code, _, err = run("apply", "--expected-plan", "stale", "--adopt-existing")
        self.assertEqual(2, code)
        self.assertIn("Plan changed", err)
        self.assertNotIn(notice, err)

        apply = ("apply", "--expected-plan", plan_id)
        code, _, err = run(*apply)
        self.assertEqual(2, code)
        self.assertIn("requires --adopt-existing", err)
        self.assertIn(notice, err)
        self.assertFalse((home / install_pi.STATE_NAME).exists())
        self.assertEqual(b"Native review provider.\n", native.read_bytes())

        code, output, err = run(*apply, "--adopt-existing")
        self.assertEqual(0, code, err)
        self.assertIn(notice, err)
        self.assertEqual(plan_id, json.loads(output)["plan_id"])
        self.assertEqual((ROOT / "src/codex/skills/pah-review/SKILL.md").read_bytes(), native.read_bytes())
        install_pi.rollback(home)
        self.assertEqual(b"Native review provider.\n", native.read_bytes())

    def test_plan_mismatch_leaves_fresh_home_unchanged(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_pi.build_plan(home, ROOT, skipped_skills=["matt-handoff"])
        before = {
            path.relative_to(home): path.read_bytes() if path.is_file() else None
            for path in home.rglob("*")
        }
        for expected, selection in (
            ("stale-plan-id", ["matt-handoff"]),
            (plan["plan_id"], []),
        ):
            with self.subTest(expected=expected, selection=selection):
                with patch.object(install_pi.ic, "installation_lock") as lock:
                    with self.assertRaisesRegex(install_pi.InstallError, "Plan changed"):
                        install_pi.apply_plan(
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
        plan = install_pi.build_plan(home, ROOT)
        real_lock = install_pi.ic.installation_lock
        target = home / "AGENTS.md"
        block = install_pi._manifest()["managed_blocks"][0]
        replacement = install_pi.ic._block_text(
            block["begin"], block["end"], "# Added by another writer before lock acquisition\n",
        ).encode("utf-8")

        @contextmanager
        def changing_lock(path: Path):
            with real_lock(path):
                target.write_bytes(replacement)
                yield

        with patch.object(install_pi.ic, "installation_lock", changing_lock):
            with patch.object(install_pi, "build_plan", wraps=install_pi.build_plan) as build:
                with self.assertRaisesRegex(install_pi.InstallError, "Plan changed"):
                    install_pi.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        self.assertEqual(2, build.call_count)
        self.assertIsNone(build.call_args_list[0].kwargs["skipped_skills"])
        self.assertEqual(plan["skipped_skills"], build.call_args_list[1].kwargs["skipped_skills"])
        self.assertEqual(replacement, target.read_bytes())
        self.assertEqual(
            {"settings.json", "AGENTS.md", install_pi.ic.LOCK_NAME},
            {path.name for path in home.iterdir()},
        )

    def test_install_copies_skills_and_inserts_agents_block(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        (home / "AGENTS.md").write_text("# Existing user notes\n", encoding="utf-8")
        plan = install_pi.build_plan(home, ROOT)
        result = install_pi.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        expected = json.loads((ROOT / "harness/pi-manifest.json").read_text(encoding="utf-8"))["harness_version"]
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
        verified = install_pi.build_plan(home, ROOT)
        self.assertTrue(all(action["status"] == "unchanged" for action in verified["actions"]))

    def test_block_edits_conflict_and_rollback_restores_user_agents(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        (home / "AGENTS.md").write_text("# Keep me\n", encoding="utf-8")
        plan = install_pi.build_plan(home, ROOT)
        install_pi.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        target = home / "AGENTS.md"
        begin = install_pi._manifest()["managed_blocks"][0]["begin"]
        target.write_text(
            target.read_text(encoding="utf-8").replace(
                begin,
                begin + "\n# local overlay",
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(install_pi.InstallError, "will not be overwritten"):
            later = install_pi.build_plan(home, ROOT)
            install_pi.apply_plan(home, later["plan_id"], repo_root=ROOT)
        with self.assertRaisesRegex(install_pi.InstallError, "Locally modified"):
            install_pi.rollback(home)

        empty = Path(temporary.name) / "fresh"
        empty.mkdir()
        first = install_pi.build_plan(empty, ROOT)
        install_pi.apply_plan(empty, first["plan_id"], repo_root=ROOT)
        self.assertTrue((empty / "skills" / "work-governance").exists())
        self.assertTrue((empty / "AGENTS.md").exists())
        install_pi.rollback(empty)
        self.assertFalse((empty / "skills" / "work-governance").exists())
        self.assertFalse((empty / "AGENTS.md").exists())

        self.assertEqual('{"keep": true}\n', (home / "settings.json").read_text(encoding="utf-8"))


    def install_selection(self, home: Path, skipped: list[str]) -> dict:
        plan = install_pi.build_plan(home, ROOT, skipped_skills=skipped)
        install_pi.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped)
        return install_pi._load_state(home)

    def retire_optional(self, home: Path) -> tuple[dict, bytes]:
        previous = self.install_selection(home, [])
        content = (home / "skills/grill-with-docs/SKILL.md").read_bytes()
        plan = install_pi.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
        with self.assertRaisesRegex(install_pi.InstallError, "allow-removals"):
            install_pi.apply_plan(
                home, plan["plan_id"], repo_root=ROOT, skipped_skills=["grill-with-docs"],
            )
        self.assertEqual(previous, install_pi._load_state(home))
        install_pi.apply_plan(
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
        plan = install_pi.build_plan(home, ROOT, skipped_skills=["matt-handoff"])
        self.assertNotIn("skills/matt-handoff", [action["target"] for action in plan["actions"]])
        install_pi.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=["matt-handoff"])
        self.assertEqual(b"foreign provider at harness target\n", native.read_bytes())
        state = install_pi._load_state(home)
        self.assertEqual(2, state["schema_version"])
        self.assertEqual(["matt-handoff"], state["skipped_skills"])
        self.assertNotIn("skills/matt-handoff", state["directories"])
        include = install_pi.build_plan(home, ROOT, skipped_skills=[])
        self.assertEqual("adopt", next(
            action["status"] for action in include["actions"] if action["target"] == "skills/matt-handoff"
        ))
        with self.assertRaisesRegex(install_pi.InstallError, "adopt-existing"):
            install_pi.apply_plan(home, include["plan_id"], repo_root=ROOT, skipped_skills=[])
        install_pi.rollback(home)
        self.assertEqual(b"foreign provider at harness target\n", native.read_bytes())

    def test_selection_is_bound_to_plan_persisted_and_noop_preserves_backup(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        skipped = ["grill-with-docs", "matt-handoff"]
        plan = install_pi.build_plan(home, ROOT, skipped_skills=skipped + ["matt-handoff"])
        self.assertEqual(sorted(skipped), plan["skipped_skills"])
        with self.assertRaisesRegex(install_pi.InstallError, "Plan changed"):
            install_pi.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=[])
        self.assertFalse((home / install_pi.STATE_NAME).exists())
        first = install_pi.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped)
        later = install_pi.build_plan(home, ROOT)
        self.assertEqual(sorted(skipped), later["skipped_skills"])
        state_bytes = (home / install_pi.STATE_NAME).read_bytes()
        second = install_pi.apply_plan(home, later["plan_id"], repo_root=ROOT)
        self.assertTrue(second["unchanged"])
        self.assertEqual(first["backup"], second["backup"])
        self.assertEqual(state_bytes, (home / install_pi.STATE_NAME).read_bytes())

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
                state_path = home / install_pi.STATE_NAME
                state_path.write_text(json.dumps(previous), encoding="utf-8")
                before = state_path.read_bytes()
                plan = install_pi.build_plan(home, ROOT)
                self.assertEqual(previous, install_pi._load_state(home))
                self.assertEqual(before, state_path.read_bytes())
                result = install_pi.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                self.assertNotIn("unchanged", result)
                upgraded = install_pi._load_state(home)
                self.assertEqual(2, upgraded["schema_version"])
                self.assertEqual([], upgraded["skipped_skills"])
                self.assertIn("skills/matt-handoff", upgraded["directories"])
                backup = json.loads((Path(result["backup"]) / "metadata.json").read_text())
                self.assertEqual(previous, backup["previous_state"])
                self.assertEqual(b"schema-one native handoff\n", native.read_bytes())
                self.assertNotIn("skills/handoff", upgraded["directories"])
                install_pi.rollback(home)
                self.assertEqual(previous, json.loads(state_path.read_text()))
                self.assertEqual(b"schema-one native handoff\n", native.read_bytes())
                self.assertEqual(owned_handoff, (home / "skills/matt-handoff").exists())

    def test_invalid_selection_is_rejected_and_historical_names_are_resolved(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        for skipped in (["unknown-skill"], ["handoff"], ["implement"], ["work-governance"], ["../handoff"]):
            with self.subTest(skipped=skipped), self.assertRaises(install_pi.InstallError):
                install_pi.build_plan(home, ROOT, skipped_skills=skipped)
        state = self.install_selection(home, [])
        path = home / install_pi.STATE_NAME
        for value in (None, "matt-handoff", ["../handoff"], ["matt-handoff", "matt-handoff"]):
            with self.subTest(value=value):
                corrupted = dict(state, skipped_skills=value)
                path.write_text(json.dumps(corrupted), encoding="utf-8")
                before = path.read_bytes()
                with self.assertRaises(install_pi.InstallError):
                    install_pi.build_plan(home, ROOT)
                self.assertEqual(before, path.read_bytes())
        historical = dict(state, skipped_skills=["handoff", "implement", "retired-optional"])
        path.write_text(json.dumps(historical), encoding="utf-8")
        before = path.read_bytes()
        self.assertEqual([], install_pi.build_plan(home, ROOT)["skipped_skills"])
        self.assertEqual(historical, install_pi._load_state(home))
        self.assertEqual(before, path.read_bytes())
        plan = install_pi.build_plan(home, ROOT)
        self.assertTrue(all(a["status"] == "unchanged" for a in plan["actions"]))
        result = install_pi.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        self.assertNotIn("unchanged", result)
        self.assertEqual([], install_pi._load_state(home)["skipped_skills"])
        install_pi.rollback(home)
        self.assertEqual(historical, install_pi._load_state(home))
        required = dict(state, skipped_skills=["work-governance"])
        path.write_text(json.dumps(required), encoding="utf-8")
        with self.assertRaises(install_pi.InstallError):
            install_pi.build_plan(home, ROOT)

    def test_state_schema_and_exact_fields_are_validated_without_writes(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        state = self.install_selection(home, [])
        path = home / install_pi.STATE_NAME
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
                with self.assertRaises(install_pi.InstallError):
                    install_pi.build_plan(home, ROOT)
                self.assertEqual(before, path.read_bytes())
                self.assertFalse((home / install_pi.TRANSACTION_NAME).exists())

    def test_retired_optional_restore_preserves_state_and_unrelated_agents_text(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        previous, content = self.retire_optional(home)
        agents = home / "AGENTS.md"
        agents.write_text(agents.read_text() + "\n# Added user notes\n", encoding="utf-8")
        install_pi.rollback(home)
        self.assertEqual(content, (home / "skills/grill-with-docs/SKILL.md").read_bytes())
        self.assertEqual(previous, install_pi._load_state(home))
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
                plan = install_pi.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
                with self.assertRaisesRegex(install_pi.InstallError, "Locally modified"):
                    install_pi.apply_plan(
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
                state = (home / install_pi.STATE_NAME).read_bytes()
                with self.assertRaises(install_pi.InstallError):
                    install_pi.rollback(home)
                self.assertEqual(state, (home / install_pi.STATE_NAME).read_bytes())
                self.assertFalse((home / install_pi.TRANSACTION_NAME).exists())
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
                restore = install_pi._restore_backup

                def interrupt(*args):
                    if restored:
                        restore(*args)
                    raise OSError("interrupted rollback")

                with patch.object(install_pi, "_restore_backup", side_effect=interrupt):
                    with self.assertRaisesRegex(install_pi.InstallError, "Rollback failed"):
                        install_pi.rollback(home)
                transaction = json.loads((home / install_pi.TRANSACTION_NAME).read_text())
                retired = next(a for a in transaction["actions"] if a["target"] == "skills/grill-with-docs")
                self.assertIsNone(retired["current"])
                self.assertIsNotNone(retired["desired"])
                target = home / "skills/grill-with-docs"
                if restored:
                    (target / "SKILL.md").write_bytes(content + b"\nexternal edit\n")
                else:
                    target.mkdir()
                with self.assertRaisesRegex(install_pi.InstallError, "recovery refused"):
                    install_pi.recover(home)
                self.assertTrue((home / install_pi.TRANSACTION_NAME).is_file())
                if restored:
                    self.assertEqual(content + b"\nexternal edit\n", (target / "SKILL.md").read_bytes())
                    (target / "SKILL.md").write_bytes(content)
                else:
                    self.assertEqual([], list(target.iterdir()))
                    target.rmdir()
                install_pi.recover(home)
                self.assertEqual(previous, install_pi._load_state(home))
                self.assertEqual(content, (target / "SKILL.md").read_bytes())
                self.assertFalse((home / install_pi.TRANSACTION_NAME).exists())

    def test_cli_selection_options_are_restricted_and_forwarded(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(0, install_pi.main([
                "plan", "--pi-home", str(home), "--skip-skill", "matt-handoff",
            ]))
            for command in ("rollback", "recover"):
                with self.assertRaises(SystemExit) as error:
                    install_pi.main([command, "--pi-home", str(home), "--all-skills"])
                self.assertEqual(2, error.exception.code)
            with self.assertRaises(SystemExit):
                install_pi.main([
                    "plan", "--pi-home", str(home), "--all-skills", "--skip-skill", "matt-handoff",
                ])
            plan = install_pi.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
            self.assertEqual(0, install_pi.main([
                "apply", "--pi-home", str(home), "--expected-plan", plan["plan_id"],
                "--skip-skill", "grill-with-docs",
            ]))
        self.assertEqual(["grill-with-docs"], install_pi._load_state(home)["skipped_skills"])

    def test_refuses_home_recorded_by_codex(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        backup = home / install_pi.ic.BACKUP_DIR_NAME / "fixture"
        backup.mkdir(parents=True)
        (backup / "backup.json").write_text(
            json.dumps({"manifest": {"platform": "codex"}}), encoding="utf-8",
        )
        state = {
            "schema_version": 2,
            "harness_version": "0.9.16",
            "installed_at": "2026-01-01T00:00:00+00:00",
            "source_repo": str(ROOT),
            "directories": {},
            "blocks": {},
            "last_backup": str(backup),
            "skipped_skills": [],
        }
        (home / install_pi.STATE_NAME).write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(install_pi.InstallError, "already managed by the Codex harness"):
            install_pi.build_plan(home, ROOT)

    def test_refuses_home_already_owned_by_omp(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        backup = home / ".personal-agent-harness-backups" / "fixture"
        backup.mkdir(parents=True)
        (backup / "metadata.json").write_text(
            json.dumps({"manifest": {"platform": "omp"}}), encoding="utf-8",
        )
        state = {
            "schema_version": 2,
            "harness_version": "0.9.16",
            "installed_at": "2026-01-01T00:00:00+00:00",
            "source_repo": str(ROOT),
            "directories": {},
            "blocks": {},
            "last_backup": str(backup),
            "skipped_skills": [],
        }
        (home / install_pi.STATE_NAME).write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(install_pi.InstallError, "already managed by the OMP harness"):
            install_pi.build_plan(home, ROOT)

    def test_refuses_foreign_managed_block_without_state(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        block = install_pi._manifest()["managed_blocks"][0]
        (home / "AGENTS.md").write_text(
            install_pi.ic._block_text(
                block["begin"], block["end"],
                "# Personal agent harness\n\nOMP Planner procedure.\n",
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(install_pi.InstallError, "already managed by the OMP harness"):
            install_pi.build_plan(home, ROOT)

    def test_recover_requires_metadata_before_moving_parked_directory(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        parked = home / "skills" / ".demo.harness-previous"
        parked.mkdir(parents=True)
        (parked / "SKILL.md").write_text("previous content\n", encoding="utf-8")
        backup = home / ".personal-agent-harness-backups" / "fixture"
        backup.mkdir(parents=True)
        record = {
            "schema_version": 1,
            "backup": str(backup),
            "backup_digest": "0" * 64,
            "actions": [
                {"kind": "directory", "target": "skills/demo", "current": None, "desired": "target"}
            ],
            "committed": False,
            "restoring": False,
            "phase": "apply",
            "unmanaged_stashes": {},
        }
        (home / install_pi.TRANSACTION_NAME).write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaisesRegex(install_pi.InstallError, "metadata is unavailable"):
            install_pi.recover(home)
        self.assertTrue(parked.is_dir())
        self.assertTrue((parked / "SKILL.md").is_file())
        self.assertFalse((backup / "interrupted").exists())

    def make_cross_platform_transaction(
        self, home: Path, *, phase: str, committed: bool,
        corrupt_old_backup: bool = False,
    ) -> dict[str, object]:
        state = {
            "schema_version": 2,
            "harness_version": "0.9.16",
            "installed_at": "2026-01-01T00:00:00+00:00",
            "source_repo": str(ROOT),
            "directories": {},
            "blocks": {},
            "last_backup": str(home / "omp-backup"),
            "skipped_skills": [],
        }
        omp_backup = home / "omp-backup"
        omp_backup.mkdir()
        if corrupt_old_backup:
            (omp_backup / "metadata.json").write_text("{", encoding="utf-8")
        else:
            (omp_backup / "metadata.json").write_text(
                json.dumps({"manifest": {"platform": "omp"}}), encoding="utf-8",
            )
        (home / install_pi.STATE_NAME).write_text(json.dumps(state), encoding="utf-8")
        block = install_pi._manifest()["managed_blocks"][0]
        (home / "AGENTS.md").write_text(
            install_pi.ic._block_text(
                block["begin"], block["end"], "`RULES.md` for OMP orchestration.\n",
            ),
            encoding="utf-8",
        )
        backup = home / ".personal-agent-harness-backups" / "agy-fixture"
        backup.mkdir(parents=True)
        metadata_path = backup / "metadata.json"
        metadata_path.write_text(
            json.dumps({"manifest": {"platform": "agy"}, "previous_state": state}),
            encoding="utf-8",
        )
        record = {
            "schema_version": 1,
            "backup": str(backup),
            "backup_digest": install_pi.ic._sha256(metadata_path.read_bytes()),
            "actions": [],
            "committed": committed,
            "restoring": phase == "restore",
            "phase": phase,
            "unmanaged_stashes": {},
        }
        (home / install_pi.TRANSACTION_NAME).write_text(json.dumps(record), encoding="utf-8")
        return state

    def test_recover_refuses_cross_platform_transaction_in_any_phase(self) -> None:
        for phase, committed in (("cleanup", True), ("apply", False), ("restore", False)):
            for corrupt_old_backup in (False, True):
                with self.subTest(phase=phase, corrupt_old_backup=corrupt_old_backup):
                    temporary, home = self.make_home()
                    self.addCleanup(temporary.cleanup)
                    self.make_cross_platform_transaction(
                        home, phase=phase, committed=committed,
                        corrupt_old_backup=corrupt_old_backup,
                    )
                    with self.assertRaisesRegex(
                        install_pi.InstallError, "already managed by the AGY harness"
                    ):
                        install_pi.recover(home)
                    self.assertTrue((home / install_pi.TRANSACTION_NAME).is_file())

    def test_rollback_refuses_home_owned_by_omp(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        backup = home / ".personal-agent-harness-backups" / "fixture"
        backup.mkdir(parents=True)
        (backup / "metadata.json").write_text(
            json.dumps({"manifest": {"platform": "omp"}}), encoding="utf-8",
        )
        state = {
            "schema_version": 2,
            "harness_version": "0.9.16",
            "installed_at": "2026-01-01T00:00:00+00:00",
            "source_repo": str(ROOT),
            "directories": {},
            "blocks": {},
            "last_backup": str(backup),
            "skipped_skills": [],
        }
        (home / install_pi.STATE_NAME).write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(install_pi.InstallError, "already managed by the OMP harness"):
            install_pi.rollback(home)

    def test_recover_refuses_omp_transaction(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        backup = home / ".personal-agent-harness-backups" / "fixture"
        backup.mkdir(parents=True)
        metadata_path = backup / "metadata.json"
        metadata_path.write_text(
            json.dumps({"manifest": {"platform": "omp"}}), encoding="utf-8",
        )
        record = {
            "schema_version": 1,
            "backup": str(backup),
            "backup_digest": install_pi.ic._sha256(metadata_path.read_bytes()),
            "actions": [],
            "committed": False,
            "restoring": True,
            "phase": "restore",
            "unmanaged_stashes": {},
        }
        (home / install_pi.TRANSACTION_NAME).write_text(
            json.dumps(record), encoding="utf-8",
        )
        with self.assertRaisesRegex(install_pi.InstallError, "already managed by the OMP harness"):
            install_pi.recover(home)

    def test_refuses_historical_omp_block_without_backup(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        block = install_pi._manifest()["managed_blocks"][0]
        historical = """# Personal agent harness

Follow current project instructions and `RULES.md` for OMP orchestration, review triggers, and readiness. Do not inherit other platforms' runtime configuration.

For implementation, load `work-governance` before edits unless already routed; use it also for substantial investigations. Direct specialist assignments use their own workflow. Follow work-governance's completion reference; after agreed direction and authorization, continue through implementation, repairs, verification and review without routine approval pauses.

Use `project-adapter` when authority/checks are unknown, `project-memory` for unavailable prior decisions, and `grill-with-docs` only for explicit grill/stress-test requests. Ordinary clarification uses conversation/native questions; carry settled decisions forward. Use `pre-commit-review` before authorized commits; READY is not commit permission.

Follow current OMP native review policy with `code-review` for scope, candidate coverage and evidence. Keep required passes independent, reconcile findings, verify repairs and report actual coverage; this entrypoint adds no review lanes or provider requirements.

For harness install/upgrade, read `references/upgrade-selection.md` in `work-governance`; reconcile the invoking project's instruction sources too.

Read-only requests remain read-only. Do not create journals/plans/framework directories merely to classify work. Verify outcomes and synchronize affected specs. Keep scratch project-local and recovery separate; consult `references/development-scratch.md` in `work-governance` before creating or cleaning scratch. For installation diagnostics, native commands or worktrees, consult `references/platform-adapters.md`. Load other procedures only when relevant.
"""
        (home / "AGENTS.md").write_text(
            install_pi.ic._block_text(block["begin"], block["end"], historical),
            encoding="utf-8",
        )
        state = {
            "schema_version": 2,
            "harness_version": "0.9.15",
            "installed_at": "2025-01-01T00:00:00+00:00",
            "source_repo": str(ROOT),
            "directories": {},
            "blocks": {},
            "last_backup": str(home / "missing-backup"),
            "skipped_skills": [],
        }
        (home / install_pi.STATE_NAME).write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(install_pi.InstallError, "already managed by the OMP harness"):
            install_pi.build_plan(home, ROOT)

    def test_refuses_unattributable_state_without_backup(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        block = install_pi._manifest()["managed_blocks"][0]
        (home / "AGENTS.md").write_text(
            install_pi.ic._block_text(block["begin"], block["end"], "# Legacy entrypoint\n"),
            encoding="utf-8",
        )
        state = {
            "schema_version": 2,
            "harness_version": "0.9.15",
            "installed_at": "2025-01-01T00:00:00+00:00",
            "source_repo": str(ROOT),
            "directories": {},
            "blocks": {},
            "last_backup": str(home / "missing-backup"),
            "skipped_skills": [],
        }
        (home / install_pi.STATE_NAME).write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(install_pi.InstallError, "does not identify its platform"):
            install_pi.build_plan(home, ROOT)

    def test_shared_base_is_the_codex_installer(self) -> None:
        self.assertEqual("install_codex.py", install_pi.BASE_MODULE_NAME)
        self.assertEqual(
            (ROOT / "scripts" / "install_codex.py").resolve(),
            Path(install_pi.ic.__file__).resolve(),
        )

    def test_missing_shared_base_is_reported_clearly(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        with self.assertRaisesRegex(RuntimeError, "Shared installer base is missing"):
            install_pi._load_codex_installer(Path(temporary.name))


if __name__ == "__main__":
    unittest.main()
