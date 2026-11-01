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
SPEC = importlib.util.spec_from_file_location("install_grok", ROOT / "scripts" / "install_grok.py")
assert SPEC and SPEC.loader
install_grok = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = install_grok
SPEC.loader.exec_module(install_grok)


class InstallGrokTests(unittest.TestCase):
    def test_missing_home_reports_grok_and_is_not_created(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name) / "missing-home"
        error = io.StringIO()
        with redirect_stderr(error):
            code = install_grok.main(["plan", "--grok-home", str(home)])
        self.assertEqual(2, code)
        self.assertIn("Grok home is not a normal directory", error.getvalue())
        self.assertNotIn("Codex home", error.getvalue())
        self.assertFalse(home.exists())

    def make_home(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = TemporaryDirectory()
        home = Path(temporary.name) / ".grok"
        home.mkdir()
        (home / "config.toml").write_text("keep = true\n", encoding="utf-8")
        return temporary, home

    def test_plan_mismatch_leaves_fresh_home_unchanged(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_grok.build_plan(home, ROOT, skipped_skills=["matt-handoff"])
        before = {
            path.relative_to(home): path.read_bytes() if path.is_file() else None
            for path in home.rglob("*")
        }
        for expected, selection in (
            ("stale-plan-id", ["matt-handoff"]),
            (plan["plan_id"], []),
        ):
            with self.subTest(expected=expected, selection=selection):
                with patch.object(install_grok.ic, "installation_lock") as lock:
                    with self.assertRaisesRegex(install_grok.InstallError, "Plan changed"):
                        install_grok.apply_plan(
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
        plan = install_grok.build_plan(home, ROOT)
        real_lock = install_grok.ic.installation_lock
        target = home / "rules" / "personal-agent-harness.md"
        replacement = b"# Added by another writer before lock acquisition\n"

        @contextmanager
        def changing_lock(path: Path):
            with real_lock(path):
                target.parent.mkdir()
                target.write_bytes(replacement)
                yield

        with patch.object(install_grok.ic, "installation_lock", changing_lock):
            with patch.object(install_grok, "build_plan", wraps=install_grok.build_plan) as build:
                with self.assertRaisesRegex(install_grok.InstallError, "Plan changed"):
                    install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        self.assertEqual(2, build.call_count)
        self.assertIsNone(build.call_args_list[0].kwargs["skipped_skills"])
        self.assertEqual(plan["skipped_skills"], build.call_args_list[1].kwargs["skipped_skills"])
        self.assertEqual(replacement, target.read_bytes())
        self.assertEqual(
            {"config.toml", "rules", install_grok.ic.LOCK_NAME},
            {path.name for path in home.iterdir()},
        )
        self.assertEqual([target], list(target.parent.iterdir()))

    def test_install_copies_skills_and_rules_without_touching_config(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_grok.build_plan(home, ROOT)
        result = install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        expected = json.loads((ROOT / "harness/grok-manifest.json").read_text(encoding="utf-8"))["harness_version"]
        self.assertEqual(expected, result["harness_version"])
        self.assertTrue((home / "skills" / "work-governance" / "SKILL.md").is_file())
        self.assertTrue((home / "skills" / "work-governance" / "scripts" / "repo_identity.py").is_file())
        self.assertFalse((home / "skills" / "work-governance" / "agents" / "openai.yaml").exists())
        self.assertTrue((home / "rules" / "personal-agent-harness.md").is_file())
        rules = (home / "rules" / "personal-agent-harness.md").read_text(encoding="utf-8")
        self.assertIn("work-governance", rules)
        self.assertNotIn("$work-governance", rules)
        self.assertEqual("keep = true\n", (home / "config.toml").read_text(encoding="utf-8"))
        verified = install_grok.build_plan(home, ROOT)
        self.assertTrue(all(action["status"] == "unchanged" for action in verified["actions"]))

    def test_local_rule_edits_are_conflicts_and_rollback_removes_created_files(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_grok.build_plan(home, ROOT)
        install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        target = home / "rules" / "personal-agent-harness.md"
        target.write_text(target.read_text(encoding="utf-8") + "\n# local overlay\n", encoding="utf-8")
        with self.assertRaisesRegex(install_grok.InstallError, "will not be overwritten"):
            later = install_grok.build_plan(home, ROOT)
            install_grok.apply_plan(home, later["plan_id"], repo_root=ROOT)

        empty = Path(temporary.name) / "fresh"
        empty.mkdir()
        first = install_grok.build_plan(empty, ROOT)
        install_grok.apply_plan(empty, first["plan_id"], repo_root=ROOT)
        self.assertTrue((empty / "skills" / "work-governance").exists())
        install_grok.rollback(empty)
        self.assertFalse((empty / "skills" / "work-governance").exists())
        self.assertFalse((empty / "rules" / "personal-agent-harness.md").exists())


    def install_selection(self, home: Path, skipped: list[str]) -> dict:
        plan = install_grok.build_plan(home, ROOT, skipped_skills=skipped)
        install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped)
        return install_grok._load_state(home)

    def retire_optional(self, home: Path) -> tuple[dict, bytes]:
        previous = self.install_selection(home, [])
        content = (home / "skills/grill-with-docs/SKILL.md").read_bytes()
        plan = install_grok.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
        with self.assertRaisesRegex(install_grok.InstallError, "allow-removals"):
            install_grok.apply_plan(
                home, plan["plan_id"], repo_root=ROOT, skipped_skills=["grill-with-docs"],
            )
        self.assertEqual(previous, install_grok._load_state(home))
        install_grok.apply_plan(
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
        plan = install_grok.build_plan(home, ROOT, skipped_skills=["matt-handoff"])
        self.assertNotIn("skills/matt-handoff", [action["target"] for action in plan["actions"]])
        install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=["matt-handoff"])
        self.assertEqual(b"foreign provider at harness target\n", native.read_bytes())
        state = install_grok._load_state(home)
        self.assertEqual(2, state["schema_version"])
        self.assertEqual(["matt-handoff"], state["skipped_skills"])
        self.assertNotIn("skills/matt-handoff", state["directories"])
        include = install_grok.build_plan(home, ROOT, skipped_skills=[])
        self.assertEqual("adopt", next(
            action["status"] for action in include["actions"] if action["target"] == "skills/matt-handoff"
        ))
        with self.assertRaisesRegex(install_grok.InstallError, "adopt-existing"):
            install_grok.apply_plan(home, include["plan_id"], repo_root=ROOT, skipped_skills=[])
        install_grok.rollback(home)
        self.assertEqual(b"foreign provider at harness target\n", native.read_bytes())

    def test_selection_is_bound_to_plan_persisted_and_noop_preserves_backup(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        skipped = ["grill-with-docs", "matt-handoff"]
        plan = install_grok.build_plan(home, ROOT, skipped_skills=skipped + ["matt-handoff"])
        self.assertEqual(sorted(skipped), plan["skipped_skills"])
        with self.assertRaisesRegex(install_grok.InstallError, "Plan changed"):
            install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=[])
        self.assertFalse((home / install_grok.STATE_NAME).exists())
        first = install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped)
        later = install_grok.build_plan(home, ROOT)
        self.assertEqual(sorted(skipped), later["skipped_skills"])
        state_bytes = (home / install_grok.STATE_NAME).read_bytes()
        second = install_grok.apply_plan(home, later["plan_id"], repo_root=ROOT)
        self.assertTrue(second["unchanged"])
        self.assertEqual(first["backup"], second["backup"])
        self.assertEqual(state_bytes, (home / install_grok.STATE_NAME).read_bytes())

    def test_schema_one_upgrade_rolls_back_original_value(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        previous = self.install_selection(home, [])
        previous["schema_version"] = 1
        previous.pop("skipped_skills")
        state_path = home / install_grok.STATE_NAME
        state_path.write_text(json.dumps(previous), encoding="utf-8")
        before = state_path.read_bytes()
        plan = install_grok.build_plan(home, ROOT)
        self.assertEqual([], plan["skipped_skills"])
        self.assertEqual(previous, install_grok._load_state(home))
        self.assertEqual(before, state_path.read_bytes())
        result = install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        self.assertNotIn("unchanged", result)
        self.assertEqual(2, install_grok._load_state(home)["schema_version"])
        backup = json.loads((Path(result["backup"]) / "metadata.json").read_text())
        self.assertEqual(previous, backup["previous_state"])
        install_grok.rollback(home)
        self.assertEqual(previous, json.loads(state_path.read_text()))

    def test_invalid_selection_is_rejected_and_historical_names_are_resolved(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        for skipped in (["unknown-skill"], ["handoff"], ["implement"], ["work-governance"], ["../handoff"]):
            with self.subTest(skipped=skipped), self.assertRaises(install_grok.InstallError):
                install_grok.build_plan(home, ROOT, skipped_skills=skipped)
        state = self.install_selection(home, [])
        path = home / install_grok.STATE_NAME
        for value in (None, "matt-handoff", ["../handoff"], ["matt-handoff", "matt-handoff"]):
            with self.subTest(value=value):
                corrupted = dict(state, skipped_skills=value)
                path.write_text(json.dumps(corrupted), encoding="utf-8")
                before = path.read_bytes()
                with self.assertRaises(install_grok.InstallError):
                    install_grok.build_plan(home, ROOT)
                self.assertEqual(before, path.read_bytes())
        historical = dict(state, skipped_skills=["handoff", "implement", "retired-optional"])
        path.write_text(json.dumps(historical), encoding="utf-8")
        before = path.read_bytes()
        self.assertEqual([], install_grok.build_plan(home, ROOT)["skipped_skills"])
        self.assertEqual(historical, install_grok._load_state(home))
        self.assertEqual(before, path.read_bytes())
        plan = install_grok.build_plan(home, ROOT)
        self.assertTrue(all(a["status"] == "unchanged" for a in plan["actions"]))
        result = install_grok.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        self.assertNotIn("unchanged", result)
        self.assertEqual([], install_grok._load_state(home)["skipped_skills"])
        install_grok.rollback(home)
        self.assertEqual(historical, install_grok._load_state(home))
        required = dict(state, skipped_skills=["work-governance"])
        path.write_text(json.dumps(required), encoding="utf-8")
        with self.assertRaises(install_grok.InstallError):
            install_grok.build_plan(home, ROOT)

    def test_state_schema_and_exact_fields_are_validated_without_writes(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        state = self.install_selection(home, [])
        path = home / install_grok.STATE_NAME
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
                with self.assertRaises(install_grok.InstallError):
                    install_grok.build_plan(home, ROOT)
                self.assertEqual(before, path.read_bytes())
                self.assertFalse((home / install_grok.TRANSACTION_NAME).exists())

    def test_retired_optional_restore_preserves_payload_and_previous_selection(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        previous, content = self.retire_optional(home)
        install_grok.rollback(home)
        self.assertEqual(content, (home / "skills/grill-with-docs/SKILL.md").read_bytes())
        self.assertEqual(previous, install_grok._load_state(home))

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
                plan = install_grok.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
                with self.assertRaisesRegex(install_grok.InstallError, "Locally modified"):
                    install_grok.apply_plan(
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
                state = (home / install_grok.STATE_NAME).read_bytes()
                with self.assertRaises(install_grok.InstallError):
                    install_grok.rollback(home)
                self.assertEqual(state, (home / install_grok.STATE_NAME).read_bytes())
                self.assertFalse((home / install_grok.TRANSACTION_NAME).exists())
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
                restore = install_grok._restore_backup

                def interrupt(*args):
                    if restored:
                        restore(*args)
                    raise OSError("interrupted rollback")

                with patch.object(install_grok, "_restore_backup", side_effect=interrupt):
                    with self.assertRaisesRegex(install_grok.InstallError, "Rollback failed"):
                        install_grok.rollback(home)
                transaction = json.loads((home / install_grok.TRANSACTION_NAME).read_text())
                retired = next(a for a in transaction["actions"] if a["target"] == "skills/grill-with-docs")
                self.assertIsNone(retired["current"])
                self.assertIsNotNone(retired["desired"])
                target = home / "skills/grill-with-docs"
                if restored:
                    (target / "SKILL.md").write_bytes(content + b"\nexternal edit\n")
                else:
                    target.mkdir()
                with self.assertRaisesRegex(install_grok.InstallError, "recovery refused"):
                    install_grok.recover(home)
                self.assertTrue((home / install_grok.TRANSACTION_NAME).is_file())
                if restored:
                    self.assertEqual(content + b"\nexternal edit\n", (target / "SKILL.md").read_bytes())
                    (target / "SKILL.md").write_bytes(content)
                else:
                    self.assertEqual([], list(target.iterdir()))
                    target.rmdir()
                install_grok.recover(home)
                self.assertEqual(previous, install_grok._load_state(home))
                self.assertEqual(content, (target / "SKILL.md").read_bytes())
                self.assertFalse((home / install_grok.TRANSACTION_NAME).exists())

    def test_cli_selection_options_are_restricted_and_forwarded(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(0, install_grok.main([
                "plan", "--grok-home", str(home), "--skip-skill", "matt-handoff",
            ]))
            for command in ("rollback", "recover"):
                with self.assertRaises(SystemExit) as error:
                    install_grok.main([command, "--grok-home", str(home), "--all-skills"])
                self.assertEqual(2, error.exception.code)
            with self.assertRaises(SystemExit):
                install_grok.main([
                    "plan", "--grok-home", str(home), "--all-skills", "--skip-skill", "matt-handoff",
                ])
            plan = install_grok.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
            self.assertEqual(0, install_grok.main([
                "apply", "--grok-home", str(home), "--expected-plan", plan["plan_id"],
                "--skip-skill", "grill-with-docs",
            ]))
        self.assertEqual(["grill-with-docs"], install_grok._load_state(home)["skipped_skills"])

    def test_shared_base_is_the_codex_installer(self) -> None:
        self.assertEqual("install_codex.py", install_grok.BASE_MODULE_NAME)
        self.assertEqual(
            (ROOT / "scripts" / "install_codex.py").resolve(),
            Path(install_grok.ic.__file__).resolve(),
        )

    def test_missing_shared_base_is_reported_clearly(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        with self.assertRaisesRegex(RuntimeError, "Shared installer base is missing"):
            install_grok._load_codex_installer(Path(temporary.name))


if __name__ == "__main__":
    unittest.main()
