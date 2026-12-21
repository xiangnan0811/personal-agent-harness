from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("install_omp", ROOT / "scripts" / "install_omp.py")
assert SPEC and SPEC.loader
install_omp = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = install_omp
SPEC.loader.exec_module(install_omp)


class InstallOmpTests(unittest.TestCase):
    def test_missing_home_reports_omp_and_is_not_created(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name) / "missing-home"
        error = io.StringIO()
        with redirect_stderr(error):
            code = install_omp.main(["plan", "--omp-home", str(home)])
        self.assertEqual(2, code)
        self.assertIn("OMP home is not a normal directory", error.getvalue())
        self.assertNotIn("Codex home", error.getvalue())
        self.assertFalse(home.exists())

    def make_home(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = TemporaryDirectory()
        home = Path(temporary.name) / "agent"
        home.mkdir()
        (home / "config.yml").write_text("keep: true\n", encoding="utf-8")
        return temporary, home

    def make_sparse_source(self, directory: Path) -> tuple[Path, bytes, bytes]:
        source = directory / "source"
        for folder in ("src", "harness", "scripts"):
            shutil.copytree(ROOT / folder, source / folder, ignore=shutil.ignore_patterns("__pycache__"))
        variants = source / "src/omp/skills"
        if variants.exists():
            shutil.rmtree(variants)
        base = source / "src/codex/skills/work-governance/SKILL.md"
        original = base.read_bytes()
        canonical = original + b"\nCANONICAL FIXTURE PAYLOAD\n"
        effective = original + b"\nOMP VARIANT FIXTURE PAYLOAD\n"
        base.write_bytes(canonical)
        replacement = variants / "work-governance/SKILL.md"
        replacement.parent.mkdir(parents=True)
        replacement.write_bytes(effective)
        return source, canonical, effective

    @staticmethod
    def tree_bytes(root: Path) -> dict[str, bytes]:
        return {path.relative_to(root).as_posix(): path.read_bytes()
                for path in root.rglob("*") if path.is_file()}

    def test_retired_commit_override_upgrades_to_shared_skill(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        source, _, _ = self.make_sparse_source(Path(temporary.name))
        skill = Path("skills/pre-commit-review/SKILL.md")
        shared = (source / "src/codex" / skill).read_bytes()
        override = source / "src/omp" / skill
        override.parent.mkdir(parents=True)
        override.write_bytes(shared + b"\nOld OMP copy\n")
        plan = install_omp.build_plan(home, source)
        install_omp.apply_plan(home, plan["plan_id"], repo_root=source)
        self.assertEqual(override.read_bytes(), (home / skill).read_bytes())
        override.unlink()
        override.parent.rmdir()
        plan = install_omp.build_plan(home, source)
        install_omp.apply_plan(home, plan["plan_id"], repo_root=source)
        self.assertEqual(shared, (home / skill).read_bytes())

    def test_sparse_preview_apply_and_repeat_use_effective_bytes(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        source, canonical, effective = self.make_sparse_source(Path(temporary.name))
        before = self.tree_bytes(home)
        env = dict(os.environ, HOME=temporary.name, USERPROFILE=temporary.name,
                   TMPDIR=temporary.name, TEMP=temporary.name, TMP=temporary.name,
                   PYTHONDONTWRITEBYTECODE="1")
        preview = subprocess.run(
            [sys.executable, "-B", str(source / "scripts/install_omp.py"), "plan",
             "--omp-home", str(home), "--show-diff"],
            cwd=source, env=env, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(0, preview.returncode, preview.stderr)
        self.assertIn("--- skills/work-governance/SKILL.md", preview.stdout)
        self.assertIn("+OMP VARIANT FIXTURE PAYLOAD", preview.stdout)
        self.assertNotIn("+CANONICAL FIXTURE PAYLOAD", preview.stdout)
        self.assertEqual(before, self.tree_bytes(home))
        plan = install_omp.build_plan(home, source)
        self.assertIn(f"Plan ID: {plan['plan_id']}", preview.stdout)
        self.assertEqual(before, self.tree_bytes(home))
        replacement = source / "src/omp/skills/work-governance/SKILL.md"
        replacement.write_bytes(effective + b"changed before apply\n")
        with self.assertRaises(install_omp.InstallError):
            install_omp.apply_plan(home, plan["plan_id"], repo_root=source)
        self.assertEqual(before, self.tree_bytes(home))
        replacement.write_bytes(effective)
        action = next(a for a in plan["actions"] if a["target"] == "skills/work-governance")
        self.assertEqual("src/codex/skills/work-governance", action["source"])
        first = install_omp.apply_plan(home, plan["plan_id"], repo_root=source)
        installed = home / "skills/work-governance"
        self.assertNotEqual(canonical, effective)
        self.assertEqual(effective, (installed / "SKILL.md").read_bytes())
        sibling = "references/completion.md"
        self.assertEqual((source / "src/codex/skills/work-governance" / sibling).read_bytes(),
                         (installed / sibling).read_bytes())
        state_path = home / install_omp.STATE_NAME
        state = state_path.read_bytes()
        self.assertEqual(action["desired"], json.loads(state)["directories"]["skills/work-governance"])
        installed_bytes = self.tree_bytes(installed)
        repeated = install_omp.build_plan(home, source)
        self.assertTrue(all(action["status"] == "unchanged" for action in repeated["actions"]))
        second = install_omp.apply_plan(home, repeated["plan_id"], repo_root=source)
        self.assertTrue(second["unchanged"])
        self.assertEqual(first["backup"], second["backup"])
        self.assertEqual(state, state_path.read_bytes())
        self.assertEqual(installed_bytes, self.tree_bytes(installed))

    def test_sparse_upgrade_rejects_drift_before_publish_and_rolls_back(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        source, canonical, effective = self.make_sparse_source(Path(temporary.name))
        variant = source / "src/omp/skills/work-governance/SKILL.md"
        variant.unlink()
        variant.parent.rmdir()
        variant.parent.parent.rmdir()
        initial = install_omp.build_plan(home, source)
        install_omp.apply_plan(home, initial["plan_id"], repo_root=source)
        target = home / "skills/work-governance"
        self.assertEqual(canonical, (target / "SKILL.md").read_bytes())
        before = self.tree_bytes(target)
        state_path = home / install_omp.STATE_NAME
        previous_state = state_path.read_bytes()
        agents = (home / "AGENTS.md").read_bytes()
        variant.parent.mkdir(parents=True)
        variant.write_bytes(effective)
        upgrade = install_omp.build_plan(home, source)
        selected = next(a for a in upgrade["actions"] if a["target"] == "skills/work-governance")
        self.assertEqual("update", selected["status"])
        real_copy = install_omp.ic._copy_directory_atomic
        drifted = False
        copy_returned = False
        observed_at_failure = None
        parked = target.with_name(".work-governance.harness-previous")

        def changing_copy(src, dst, *args, **kwargs):
            nonlocal drifted, copy_returned, observed_at_failure
            if drifted or not dst.is_dir() or not dst.samefile(target):
                return real_copy(src, dst, *args, **kwargs)
            drifted = True
            variant.write_bytes(effective + b"changed after locked plan\n")
            try:
                result = real_copy(src, dst, *args, **kwargs)
            except BaseException:
                observed_at_failure = (self.tree_bytes(target), parked.exists())
                raise
            copy_returned = True
            return result

        with patch.object(install_omp.ic, "_copy_directory_atomic", side_effect=changing_copy):
            with self.assertRaises(install_omp.InstallError):
                install_omp.apply_plan(home, upgrade["plan_id"], repo_root=source)
        self.assertTrue(drifted)
        self.assertFalse(copy_returned, "drifted staged data was published before rejection")
        self.assertEqual((before, False), observed_at_failure)
        self.assertEqual(before, self.tree_bytes(target))
        self.assertEqual(previous_state, state_path.read_bytes())
        self.assertEqual(agents, (home / "AGENTS.md").read_bytes())
        self.assertFalse(target.with_name(".work-governance.harness-previous").exists())
        if (home / install_omp.TRANSACTION_NAME).exists():
            install_omp.recover(home)
        variant.write_bytes(effective)
        upgrade = install_omp.build_plan(home, source)
        install_omp.apply_plan(home, upgrade["plan_id"], repo_root=source)
        self.assertEqual(effective, (target / "SKILL.md").read_bytes())
        install_omp.rollback(home)
        self.assertEqual(before, self.tree_bytes(target))
        self.assertEqual(previous_state, state_path.read_bytes())
        self.assertEqual(agents, (home / "AGENTS.md").read_bytes())

    def test_sparse_sources_cannot_add_or_claim_ignored_files(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        source, _, _ = self.make_sparse_source(Path(temporary.name))
        variant = source / "src/omp/skills/work-governance"
        before = self.tree_bytes(home)
        for relative in ("new-file.md", "agents/openai.yaml", "__pycache__/junk.pyc"):
            extra = variant / relative
            extra.parent.mkdir(parents=True, exist_ok=True)
            extra.write_bytes(b"not eligible\n")
            with self.subTest(relative=relative), self.assertRaises(install_omp.InstallError):
                install_omp.build_plan(home, source)
            self.assertEqual(before, self.tree_bytes(home))
            extra.unlink()
            if extra.parent != variant:
                extra.parent.rmdir()
        linked = variant / "references/completion.md"
        linked.parent.mkdir()
        try:
            linked.symlink_to(source / "src/codex/skills/work-governance/references/completion.md")
        except (OSError, NotImplementedError):
            pass  # Symlink creation is not always available to Windows users.
        else:
            with self.assertRaises(install_omp.InstallError):
                install_omp.build_plan(home, source)
            self.assertEqual(before, self.tree_bytes(home))

    def test_variant_root_rejects_unknown_skill_even_with_optional_skipped(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        source, _, _ = self.make_sparse_source(Path(temporary.name))
        variants = source / "src/omp/skills"
        typo = variants / "work-governace"
        typo.mkdir()
        typo_file = typo / "SKILL.md"
        typo_file.write_bytes(b"intended OMP replacement\n")
        optional = variants / "matt-handoff"
        optional.mkdir()
        (optional / "not-a-replacement.md").write_bytes(b"not eligible if selected\n")
        before = self.tree_bytes(home)
        with self.assertRaises(install_omp.InstallError):
            install_omp.build_plan(home, source, skipped_skills=["matt-handoff"])
        self.assertEqual(before, self.tree_bytes(home))
        typo_file.unlink()
        typo.rmdir()
        plan = install_omp.build_plan(home, source, skipped_skills=["matt-handoff"])
        self.assertNotIn("skills/matt-handoff", {action["target"] for action in plan["actions"]})
        self.assertEqual(before, self.tree_bytes(home))
        with self.assertRaises(install_omp.InstallError):
            install_omp.build_plan(home, source, skipped_skills=[])
        self.assertEqual(before, self.tree_bytes(home))

    def test_plan_mismatch_leaves_fresh_home_unchanged(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_omp.build_plan(home, ROOT, skipped_skills=["matt-handoff"])
        before = {
            path.relative_to(home): path.read_bytes() if path.is_file() else None
            for path in home.rglob("*")
        }
        for expected, selection in (
            ("stale-plan-id", ["matt-handoff"]),
            (plan["plan_id"], []),
        ):
            with self.subTest(expected=expected, selection=selection):
                with patch.object(install_omp.ic, "installation_lock") as lock:
                    with self.assertRaisesRegex(install_omp.InstallError, "Plan changed"):
                        install_omp.apply_plan(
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
        plan = install_omp.build_plan(home, ROOT)
        real_lock = install_omp.ic.installation_lock
        target = home / "AGENTS.md"
        block = install_omp._manifest()["managed_blocks"][0]
        replacement = install_omp.ic._block_text(
            block["begin"], block["end"], "# Added by another writer before lock acquisition\n",
        ).encode("utf-8")

        @contextmanager
        def changing_lock(path: Path):
            with real_lock(path):
                target.write_bytes(replacement)
                yield

        with patch.object(install_omp.ic, "installation_lock", changing_lock):
            with patch.object(install_omp, "build_plan", wraps=install_omp.build_plan) as build:
                with self.assertRaisesRegex(install_omp.InstallError, "Plan changed"):
                    install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        self.assertEqual(2, build.call_count)
        self.assertIsNone(build.call_args_list[0].kwargs["skipped_skills"])
        self.assertEqual(plan["skipped_skills"], build.call_args_list[1].kwargs["skipped_skills"])
        self.assertEqual(replacement, target.read_bytes())
        self.assertEqual(
            {"config.yml", "AGENTS.md", install_omp.ic.LOCK_NAME},
            {path.name for path in home.iterdir()},
        )

    def test_install_copies_skills_and_inserts_agents_block(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        (home / "AGENTS.md").write_text("# Existing user notes\n", encoding="utf-8")
        plan = install_omp.build_plan(home, ROOT)
        result = install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        expected = json.loads((ROOT / "harness/omp-manifest.json").read_text(encoding="utf-8"))["harness_version"]
        self.assertEqual(expected, result["harness_version"])
        self.assertTrue((home / "skills" / "work-governance" / "SKILL.md").is_file())
        self.assertTrue((home / "skills" / "work-governance" / "scripts" / "repo_identity.py").is_file())
        self.assertFalse((home / "skills" / "work-governance" / "agents" / "openai.yaml").exists())
        agents = (home / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# Existing user notes", agents)
        self.assertIn("<!-- personal-harness:begin -->", agents)
        self.assertIn("references/platform-adapters.md", agents)
        self.assertNotIn("$work-governance", agents)
        self.assertEqual("keep: true\n", (home / "config.yml").read_text(encoding="utf-8"))
        verified = install_omp.build_plan(home, ROOT)
        self.assertTrue(all(action["status"] == "unchanged" for action in verified["actions"]))

    def test_block_edits_conflict_and_rollback_restores_user_agents(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        (home / "AGENTS.md").write_text("# Keep me\n", encoding="utf-8")
        plan = install_omp.build_plan(home, ROOT)
        install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        target = home / "AGENTS.md"
        begin = install_omp._manifest()["managed_blocks"][0]["begin"]
        target.write_text(
            target.read_text(encoding="utf-8").replace(
                begin,
                begin + "\n# local overlay",
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(install_omp.InstallError, "will not be overwritten"):
            later = install_omp.build_plan(home, ROOT)
            install_omp.apply_plan(home, later["plan_id"], repo_root=ROOT)
        with self.assertRaisesRegex(install_omp.InstallError, "Locally modified"):
            install_omp.rollback(home)

        empty = Path(temporary.name) / "fresh"
        empty.mkdir()
        first = install_omp.build_plan(empty, ROOT)
        install_omp.apply_plan(empty, first["plan_id"], repo_root=ROOT)
        self.assertTrue((empty / "skills" / "work-governance").exists())
        self.assertTrue((empty / "AGENTS.md").exists())
        install_omp.rollback(empty)
        self.assertFalse((empty / "skills" / "work-governance").exists())
        self.assertFalse((empty / "AGENTS.md").exists())

        self.assertEqual("keep: true\n", (home / "config.yml").read_text(encoding="utf-8"))

    def test_install_upgrade_rollback_preserves_user_orchestration(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        user_notes = b"# Personal OMP notes\n"
        (home / "AGENTS.md").write_bytes(user_notes)
        preserved = {
            "config.yml": b"modelRoles:\r\n  planner: fixture/model:high\r\n",
            "RULES.md": "# Personal rules\r\n保留手工策略\r\n".encode(),
            "WATCHDOG.md": b"# Personal watchdog\n",
            "references/ORCHESTRATION.md": b"# Personal dispatch and planning\r\n",
            "agents/planner.md": b'---\nname: planner\nmodel: "@planner"\n---\nPersonal planner\n',
        }
        for relative, content in preserved.items():
            path = home / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

        def check_preserved() -> None:
            for relative, content in preserved.items():
                self.assertEqual(content, (home / relative).read_bytes(), relative)

        first = install_omp.build_plan(home, ROOT)
        self.assertTrue(set(preserved).isdisjoint(action["target"] for action in first["actions"]))
        install_omp.apply_plan(home, first["plan_id"], repo_root=ROOT)
        check_preserved()
        agents = home / "AGENTS.md"
        self.assertTrue(agents.read_bytes().startswith(user_notes))
        added_note = b"\n# User note after install\n"
        agents.write_bytes(agents.read_bytes() + added_note)
        installed_agents = agents.read_bytes()

        # Personal policy may change between installs and must survive an upgrade
        # and its rollback, rather than being restored from an installer snapshot.
        preserved["RULES.md"] += b"User revision after install\n"
        (home / "RULES.md").write_bytes(preserved["RULES.md"])
        source = Path(temporary.name) / "source"
        shutil.copytree(ROOT / "src", source / "src", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "harness", source / "harness")
        block = source / "src/omp/agents-blocks/personal-agent-harness.md"
        block.write_bytes(block.read_bytes() + b"\nFixture upgrade marker.\n")
        upgrade = install_omp.build_plan(home, source)
        install_omp.apply_plan(home, upgrade["plan_id"], repo_root=source)
        self.assertIn(b"Fixture upgrade marker", (home / "AGENTS.md").read_bytes())
        self.assertTrue(agents.read_bytes().endswith(added_note))
        check_preserved()
        unchanged = install_omp.build_plan(home, source)
        self.assertTrue(all(action["status"] == "unchanged" for action in unchanged["actions"]))
        install_omp.rollback(home)
        self.assertEqual(installed_agents, (home / "AGENTS.md").read_bytes())
        check_preserved()

    def test_manifest_rejects_ownership_of_user_orchestration(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        manifest_path = Path(temporary.name) / "omp-manifest.json"
        original = install_omp._manifest()
        for target in ("RULES.md", "WATCHDOG.md", "references/ORCHESTRATION.md", "agents/planner.md"):
            manifest = dict(original, managed_blocks=[dict(original["managed_blocks"][0], target=target)])
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.subTest(target=target), patch.object(install_omp, "MANIFEST_PATH", manifest_path):
                with self.assertRaises(install_omp.InstallError):
                    install_omp._manifest()


    def install_selection(self, home: Path, skipped: list[str]) -> dict:
        plan = install_omp.build_plan(home, ROOT, skipped_skills=skipped)
        install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped)
        return install_omp._load_state(home)

    def retire_optional(self, home: Path) -> tuple[dict, bytes]:
        previous = self.install_selection(home, [])
        content = (home / "skills/grill-with-docs/SKILL.md").read_bytes()
        plan = install_omp.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
        with self.assertRaisesRegex(install_omp.InstallError, "allow-removals"):
            install_omp.apply_plan(
                home, plan["plan_id"], repo_root=ROOT, skipped_skills=["grill-with-docs"],
            )
        self.assertEqual(previous, install_omp._load_state(home))
        install_omp.apply_plan(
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
        plan = install_omp.build_plan(home, ROOT, skipped_skills=["matt-handoff"])
        self.assertNotIn("skills/matt-handoff", [action["target"] for action in plan["actions"]])
        install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=["matt-handoff"])
        self.assertEqual(b"foreign provider at harness target\n", native.read_bytes())
        state = install_omp._load_state(home)
        self.assertEqual(2, state["schema_version"])
        self.assertEqual(["matt-handoff"], state["skipped_skills"])
        self.assertNotIn("skills/matt-handoff", state["directories"])
        include = install_omp.build_plan(home, ROOT, skipped_skills=[])
        self.assertEqual("adopt", next(
            action["status"] for action in include["actions"] if action["target"] == "skills/matt-handoff"
        ))
        with self.assertRaisesRegex(install_omp.InstallError, "adopt-existing"):
            install_omp.apply_plan(home, include["plan_id"], repo_root=ROOT, skipped_skills=[])
        install_omp.rollback(home)
        self.assertEqual(b"foreign provider at harness target\n", native.read_bytes())

    def test_selection_is_bound_to_plan_persisted_and_noop_preserves_backup(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        skipped = ["grill-with-docs", "matt-handoff"]
        plan = install_omp.build_plan(home, ROOT, skipped_skills=skipped + ["matt-handoff"])
        self.assertEqual(sorted(skipped), plan["skipped_skills"])
        with self.assertRaisesRegex(install_omp.InstallError, "Plan changed"):
            install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=[])
        self.assertFalse((home / install_omp.STATE_NAME).exists())
        first = install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT, skipped_skills=skipped)
        later = install_omp.build_plan(home, ROOT)
        self.assertEqual(sorted(skipped), later["skipped_skills"])
        state_bytes = (home / install_omp.STATE_NAME).read_bytes()
        second = install_omp.apply_plan(home, later["plan_id"], repo_root=ROOT)
        self.assertTrue(second["unchanged"])
        self.assertEqual(first["backup"], second["backup"])
        self.assertEqual(state_bytes, (home / install_omp.STATE_NAME).read_bytes())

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
                state_path = home / install_omp.STATE_NAME
                state_path.write_text(json.dumps(previous), encoding="utf-8")
                before = state_path.read_bytes()
                plan = install_omp.build_plan(home, ROOT)
                self.assertEqual(previous, install_omp._load_state(home))
                self.assertEqual(before, state_path.read_bytes())
                result = install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                self.assertNotIn("unchanged", result)
                upgraded = install_omp._load_state(home)
                self.assertEqual(2, upgraded["schema_version"])
                self.assertEqual([], upgraded["skipped_skills"])
                self.assertIn("skills/matt-handoff", upgraded["directories"])
                backup = json.loads((Path(result["backup"]) / "metadata.json").read_text())
                self.assertEqual(previous, backup["previous_state"])
                self.assertEqual(b"schema-one native handoff\n", native.read_bytes())
                self.assertNotIn("skills/handoff", upgraded["directories"])
                install_omp.rollback(home)
                self.assertEqual(previous, json.loads(state_path.read_text()))
                self.assertEqual(b"schema-one native handoff\n", native.read_bytes())
                self.assertEqual(owned_handoff, (home / "skills/matt-handoff").exists())

    def test_invalid_selection_is_rejected_and_historical_names_are_resolved(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        for skipped in (["unknown-skill"], ["handoff"], ["implement"], ["work-governance"], ["../handoff"]):
            with self.subTest(skipped=skipped), self.assertRaises(install_omp.InstallError):
                install_omp.build_plan(home, ROOT, skipped_skills=skipped)
        state = self.install_selection(home, [])
        path = home / install_omp.STATE_NAME
        for value in (None, "matt-handoff", ["../handoff"], ["matt-handoff", "matt-handoff"]):
            with self.subTest(value=value):
                corrupted = dict(state, skipped_skills=value)
                path.write_text(json.dumps(corrupted), encoding="utf-8")
                before = path.read_bytes()
                with self.assertRaises(install_omp.InstallError):
                    install_omp.build_plan(home, ROOT)
                self.assertEqual(before, path.read_bytes())
        historical = dict(state, skipped_skills=["handoff", "implement", "retired-optional"])
        path.write_text(json.dumps(historical), encoding="utf-8")
        before = path.read_bytes()
        self.assertEqual([], install_omp.build_plan(home, ROOT)["skipped_skills"])
        self.assertEqual(historical, install_omp._load_state(home))
        self.assertEqual(before, path.read_bytes())
        plan = install_omp.build_plan(home, ROOT)
        self.assertTrue(all(a["status"] == "unchanged" for a in plan["actions"]))
        result = install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        self.assertNotIn("unchanged", result)
        self.assertEqual([], install_omp._load_state(home)["skipped_skills"])
        install_omp.rollback(home)
        self.assertEqual(historical, install_omp._load_state(home))
        required = dict(state, skipped_skills=["work-governance"])
        path.write_text(json.dumps(required), encoding="utf-8")
        with self.assertRaises(install_omp.InstallError):
            install_omp.build_plan(home, ROOT)

    def test_state_schema_and_exact_fields_are_validated_without_writes(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        state = self.install_selection(home, [])
        path = home / install_omp.STATE_NAME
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
                with self.assertRaises(install_omp.InstallError):
                    install_omp.build_plan(home, ROOT)
                self.assertEqual(before, path.read_bytes())
                self.assertFalse((home / install_omp.TRANSACTION_NAME).exists())

    def test_retired_optional_restore_preserves_state_and_unrelated_agents_text(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        previous, content = self.retire_optional(home)
        agents = home / "AGENTS.md"
        agents.write_text(agents.read_text() + "\n# Added user notes\n", encoding="utf-8")
        install_omp.rollback(home)
        self.assertEqual(content, (home / "skills/grill-with-docs/SKILL.md").read_bytes())
        self.assertEqual(previous, install_omp._load_state(home))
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
                plan = install_omp.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
                with self.assertRaisesRegex(install_omp.InstallError, "Locally modified"):
                    install_omp.apply_plan(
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
                state = (home / install_omp.STATE_NAME).read_bytes()
                with self.assertRaises(install_omp.InstallError):
                    install_omp.rollback(home)
                self.assertEqual(state, (home / install_omp.STATE_NAME).read_bytes())
                self.assertFalse((home / install_omp.TRANSACTION_NAME).exists())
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
                restore = install_omp._restore_backup

                def interrupt(*args):
                    if restored:
                        restore(*args)
                    raise OSError("interrupted rollback")

                with patch.object(install_omp, "_restore_backup", side_effect=interrupt):
                    with self.assertRaisesRegex(install_omp.InstallError, "Rollback failed"):
                        install_omp.rollback(home)
                transaction = json.loads((home / install_omp.TRANSACTION_NAME).read_text())
                retired = next(a for a in transaction["actions"] if a["target"] == "skills/grill-with-docs")
                self.assertIsNone(retired["current"])
                self.assertIsNotNone(retired["desired"])
                target = home / "skills/grill-with-docs"
                if restored:
                    (target / "SKILL.md").write_bytes(content + b"\nexternal edit\n")
                else:
                    target.mkdir()
                with self.assertRaisesRegex(install_omp.InstallError, "recovery refused"):
                    install_omp.recover(home)
                self.assertTrue((home / install_omp.TRANSACTION_NAME).is_file())
                if restored:
                    self.assertEqual(content + b"\nexternal edit\n", (target / "SKILL.md").read_bytes())
                    (target / "SKILL.md").write_bytes(content)
                else:
                    self.assertEqual([], list(target.iterdir()))
                    target.rmdir()
                install_omp.recover(home)
                self.assertEqual(previous, install_omp._load_state(home))
                self.assertEqual(content, (target / "SKILL.md").read_bytes())
                self.assertFalse((home / install_omp.TRANSACTION_NAME).exists())

    def test_cli_selection_options_are_restricted_and_forwarded(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(0, install_omp.main([
                "plan", "--omp-home", str(home), "--skip-skill", "matt-handoff",
            ]))
            for command in ("rollback", "recover"):
                with self.assertRaises(SystemExit) as error:
                    install_omp.main([command, "--omp-home", str(home), "--all-skills"])
                self.assertEqual(2, error.exception.code)
            with self.assertRaises(SystemExit):
                install_omp.main([
                    "plan", "--omp-home", str(home), "--all-skills", "--skip-skill", "matt-handoff",
                ])
            plan = install_omp.build_plan(home, ROOT, skipped_skills=["grill-with-docs"])
            self.assertEqual(0, install_omp.main([
                "apply", "--omp-home", str(home), "--expected-plan", plan["plan_id"],
                "--skip-skill", "grill-with-docs",
            ]))
        self.assertEqual(["grill-with-docs"], install_omp._load_state(home)["skipped_skills"])

    def test_refuses_home_already_owned_by_pi(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        backup = home / ".personal-agent-harness-backups" / "fixture"
        backup.mkdir(parents=True)
        (backup / "metadata.json").write_text(
            json.dumps({"manifest": {"platform": "pi"}}), encoding="utf-8",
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
        (home / install_omp.STATE_NAME).write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(install_omp.InstallError, "already managed by the Pi harness"):
            install_omp.build_plan(home, ROOT)

    def test_rollback_refuses_home_owned_by_pi(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        backup = home / ".personal-agent-harness-backups" / "fixture"
        backup.mkdir(parents=True)
        (backup / "metadata.json").write_text(
            json.dumps({"manifest": {"platform": "pi"}}), encoding="utf-8",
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
        (home / install_omp.STATE_NAME).write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(install_omp.InstallError, "already managed by the Pi harness"):
            install_omp.rollback(home)

    def test_recover_refuses_pi_transaction(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        backup = home / ".personal-agent-harness-backups" / "fixture"
        backup.mkdir(parents=True)
        metadata_path = backup / "metadata.json"
        metadata_path.write_text(
            json.dumps({"manifest": {"platform": "pi"}}), encoding="utf-8",
        )
        record = {
            "schema_version": 1,
            "backup": str(backup),
            "backup_digest": install_omp.ic._sha256(metadata_path.read_bytes()),
            "actions": [],
            "committed": False,
            "restoring": True,
            "phase": "restore",
            "unmanaged_stashes": {},
        }
        (home / install_omp.TRANSACTION_NAME).write_text(
            json.dumps(record), encoding="utf-8",
        )
        with self.assertRaisesRegex(install_omp.InstallError, "already managed by the Pi harness"):
            install_omp.recover(home)

    def test_shared_base_is_the_codex_installer(self) -> None:
        self.assertEqual("install_codex.py", install_omp.BASE_MODULE_NAME)
        self.assertEqual(
            (ROOT / "scripts" / "install_codex.py").resolve(),
            Path(install_omp.ic.__file__).resolve(),
        )

    def test_missing_shared_base_is_reported_clearly(self) -> None:
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        with self.assertRaisesRegex(RuntimeError, "Shared installer base is missing"):
            install_omp._load_codex_installer(Path(temporary.name))


if __name__ == "__main__":
    unittest.main()
