from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("install_codex", ROOT / "scripts" / "install_codex.py")
assert SPEC and SPEC.loader
install_codex = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = install_codex
SPEC.loader.exec_module(install_codex)


class InstallerTests(unittest.TestCase):
    def make_home(self) -> tuple[tempfile.TemporaryDirectory[str], Path]:
        temporary = TemporaryDirectory()
        home = Path(temporary.name) / ".codex"
        home.mkdir()
        return temporary, home

    def make_directory_link(self, link: Path, target: Path) -> None:
        if os.name == "nt":
            result = subprocess.run(
                ["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(target)],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                self.skipTest(f"Cannot create a junction: {result.stderr or result.stdout}")
        else:
            link.symlink_to(target, target_is_directory=True)
        if os.name == "nt":
            self.addCleanup(link.rmdir)
        else:
            self.addCleanup(link.unlink, missing_ok=True)

    def test_install_into_empty_home_preserves_unmanaged_text(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        agents = home / "AGENTS.md"
        agents.write_text("# Personal rule\n\nKeep this text.\n", encoding="utf-8")

        plan = install_codex.build_plan(home, ROOT)
        result = install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)

        expected_version = json.loads((ROOT / "harness/manifest.json").read_text(encoding="utf-8"))["harness_version"]
        self.assertEqual(expected_version, result["harness_version"])
        self.assertIn("Keep this text.", agents.read_text(encoding="utf-8"))
        self.assertIn("<!-- personal-harness:work-governance:begin -->", agents.read_text(encoding="utf-8"))
        self.assertTrue((home / "skills" / "work-governance" / "SKILL.md").is_file())
        self.assertTrue((home / "skills" / "project-memory" / "SKILL.md").is_file())
        self.assertTrue((home / "skills" / "project-adapter" / "SKILL.md").is_file())
        self.assertTrue((home / "skills" / "bounded-subagent-orchestration" / "SKILL.md").is_file())
        self.assertTrue((home / "skills" / "pah-review" / "SKILL.md").is_file())
        self.assertEqual(
            (ROOT / "src/codex/skills/pre-commit-review/SKILL.md").read_bytes(),
            (home / "skills/pre-commit-review/SKILL.md").read_bytes(),
        )
        self.assertTrue((home / "skills" / "project-memory" / "scripts" / "project_memory.py").is_file())
        self.assertTrue(
            (home / "skills" / "work-governance" / "scripts" / "private_work_state.py").is_file()
        )
        verified = install_codex.build_plan(home, ROOT)
        self.assertTrue(all(action["status"] == "unchanged" for action in verified["actions"]))

    def test_upgrade_adds_pre_commit_skill_without_touching_user_config(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        previous = Path(temporary.name) / "previous-source"
        shutil.copytree(ROOT / "src", previous / "src")
        shutil.copytree(ROOT / "harness", previous / "harness")
        manifest_path = previous / "harness/manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["harness_version"] = "0.4.4"
        manifest["managed_directories"] = [
            item for item in manifest["managed_directories"]
            if item["target"] != "skills/pre-commit-review"
        ]
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        plan = install_codex.build_plan(home, previous)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=previous)
        self.assertFalse((home / "skills/pre-commit-review").exists())
        config = home / "config.toml"
        config.write_text("# user-owned configuration\n", encoding="utf-8")

        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        for relative in ("SKILL.md", "agents/openai.yaml"):
            self.assertEqual(
                (ROOT / "src/codex/skills/pre-commit-review" / relative).read_bytes(),
                (home / "skills/pre-commit-review" / relative).read_bytes(),
            )
        self.assertEqual("# user-owned configuration\n", config.read_text(encoding="utf-8"))
        agents = (home / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("<!-- personal-harness:work-governance:begin -->", agents)
        self.assertIn("`$work-governance`", agents)
        verified = install_codex.build_plan(home, ROOT)
        self.assertTrue(all(action["status"] == "unchanged" for action in verified["actions"]))

    def test_existing_unmanaged_directory_requires_explicit_adoption(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        target = home / "skills" / "grill-with-docs"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("local version\n", encoding="utf-8")
        plan = install_codex.build_plan(home, ROOT)

        with self.assertRaisesRegex(install_codex.InstallError, "--adopt-existing"):
            install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)

        install_codex.apply_plan(home, plan["plan_id"], adopt_existing=True, repo_root=ROOT)
        self.assertIn("# Grill With Docs", (target / "SKILL.md").read_text(encoding="utf-8"))

    def test_managed_target_reparse_point_is_rejected_before_adoption(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        shared = home / "shared"
        shared.mkdir()
        sentinel = shared / "sentinel.txt"
        sentinel.write_text("keep\n", encoding="utf-8")
        link = home / "skills" / "project-memory"
        link.parent.mkdir()
        self.make_directory_link(link, shared)

        with self.assertRaisesRegex(install_codex.InstallError, "reparse-point"):
            install_codex.build_plan(home, ROOT)
        self.assertEqual("keep\n", sentinel.read_text(encoding="utf-8"))

    def test_backup_rejects_a_reparse_point_inside_an_ignored_directory(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        target = home / "skills" / "project-memory"
        target.mkdir(parents=True)
        outside = Path(temporary.name) / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("private\n", encoding="utf-8")
        self.make_directory_link(target / "__pycache__", outside)
        manifest = {
            "platform": "codex",
            "managed_directories": [
                {"source": "src/codex/skills/project-memory", "target": "skills/project-memory"}
            ],
            "managed_blocks": [],
        }
        actions = [{"kind": "directory", "target": "skills/project-memory", "status": "update"}]

        with self.assertRaisesRegex(install_codex.InstallError, "Reparse points are not supported"):
            install_codex._backup_current(home, ROOT, manifest, None, actions)
        self.assertEqual([], list((home / install_codex.BACKUP_DIR_NAME).rglob("secret.txt")))

    def test_local_change_after_install_is_a_conflict(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        skill = home / "skills" / "work-governance" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nlocal change\n", encoding="utf-8")

        changed = install_codex.build_plan(home, ROOT)
        action = next(item for item in changed["actions"] if item["target"] == "skills/work-governance")
        self.assertEqual("conflict", action["status"])
        with self.assertRaisesRegex(install_codex.InstallError, "will not be overwritten"):
            install_codex.apply_plan(home, changed["plan_id"], repo_root=ROOT)

    def test_managed_directories_ignore_python_cache_files(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        # Use a disposable copy so the check never writes inside the checkout.
        portable_repo = Path(temporary.name) / "cache-harness"
        shutil.copytree(
            ROOT,
            portable_repo,
            ignore=shutil.ignore_patterns(".git", ".tmp", "__pycache__", "*.pyc", "*.pyo"),
        )
        source_cache = portable_repo / "src" / "codex" / "skills" / "work-governance" / "__pycache__"
        source_cache.mkdir()
        (source_cache / "temporary.pyc").write_bytes(b"not-managed")

        plan = install_codex.build_plan(home, portable_repo)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=portable_repo)

        self.assertFalse((home / "skills" / "work-governance" / "__pycache__").exists())

    def test_rollback_preserves_text_outside_managed_blocks(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        agents = home / "AGENTS.md"
        agents.write_text("original\n", encoding="utf-8")
        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        agents.write_text(agents.read_text(encoding="utf-8") + "later-unmanaged\n", encoding="utf-8")

        install_codex.rollback(home, ROOT)
        restored = agents.read_text(encoding="utf-8")
        self.assertIn("original", restored)
        self.assertIn("later-unmanaged", restored)
        self.assertNotIn("personal-harness:work-governance", restored)
        self.assertFalse((home / "skills" / "work-governance").exists())

    def test_rollback_rejects_changes_to_installed_managed_content(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        skill = home / "skills" / "work-governance" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nlocal change\n", encoding="utf-8")

        with self.assertRaisesRegex(install_codex.InstallError, "rollback refused"):
            install_codex.rollback(home, ROOT)

    def test_rollback_rejects_changes_to_installed_managed_block(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        agents = home / "AGENTS.md"
        text = agents.read_text(encoding="utf-8")
        begin = "<!-- personal-harness:work-governance:begin -->"
        end = "<!-- personal-harness:work-governance:end -->"
        agents.write_text(f"{text[: text.index(begin) + len(begin)]}\nlocal change\n{text[text.index(end) :]}", encoding="utf-8")

        with self.assertRaisesRegex(install_codex.InstallError, "rollback refused"):
            install_codex.rollback(home, ROOT)

    def test_schema_v1_backup_remains_rollback_compatible(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        state = json.loads((home / install_codex.STATE_NAME).read_text(encoding="utf-8"))
        metadata_path = Path(state["last_backup"]) / "backup.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata["schema_version"] = 1
        metadata.pop("manifest")
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        (metadata_path.parent / "integrity.json").unlink()

        result = install_codex.rollback(home, ROOT)

        self.assertIsNone(result["previous_version"])
        self.assertFalse((home / install_codex.STATE_NAME).exists())

    def test_rollback_rejects_backup_root_outside_codex_home(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        outside = Path(temporary.name) / "outside-backup"
        outside.mkdir()
        state_path = home / install_codex.STATE_NAME
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["last_backup"] = str(outside)
        state_path.write_text(json.dumps(state), encoding="utf-8")

        with self.assertRaisesRegex(install_codex.InstallError, "outside Codex home"):
            install_codex.rollback(home, ROOT)

    def test_plan_changes_when_target_changes(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        first = install_codex.build_plan(home, ROOT)
        (home / "AGENTS.md").write_text(
            "<!-- grill-with-docs:begin -->\nlocal block\n<!-- grill-with-docs:end -->\n",
            encoding="utf-8",
        )
        second = install_codex.build_plan(home, ROOT)
        self.assertNotEqual(first["plan_id"], second["plan_id"])

    def test_boolean_manifest_schema_is_rejected(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        repo = Path(temporary.name) / "invalid-repo"
        (repo / "harness").mkdir(parents=True)
        (repo / "harness" / "manifest.json").write_text(
            json.dumps({"schema_version": True}),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(install_codex.InstallError, "Unsupported manifest schema"):
            install_codex.build_plan(home, repo)

    def test_invalid_manifest_version_is_rejected_before_source_inspection(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        repo = Path(temporary.name) / "invalid-repo"
        (repo / "harness").mkdir(parents=True)
        manifest = json.loads((ROOT / "harness" / "manifest.json").read_text(encoding="utf-8"))
        manifest["harness_version"] = "v0.3"
        (repo / "harness" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

        with self.assertRaisesRegex(install_codex.InstallError, "Invalid manifest harness_version"):
            install_codex.build_plan(home, repo)

    def test_unsafe_manifest_source_is_rejected_before_source_inspection(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        repo = Path(temporary.name) / "invalid-repo"
        (repo / "harness").mkdir(parents=True)
        manifest = json.loads((ROOT / "harness" / "manifest.json").read_text(encoding="utf-8"))
        manifest["managed_directories"][0]["source"] = "../outside"
        (repo / "harness" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

        with self.assertRaisesRegex(install_codex.InstallError, "Unsafe managed directory source"):
            install_codex.build_plan(home, repo)

    def test_candidate_older_than_installed_version_is_rejected(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        state_path = home / install_codex.STATE_NAME
        state = json.loads(state_path.read_text(encoding="utf-8"))
        release, _prerelease = install_codex._parse_semver(state["harness_version"], "installed version")
        state["harness_version"] = f"{release[0]}.{release[1]}.{release[2] + 1}"
        state_path.write_text(json.dumps(state), encoding="utf-8")

        with self.assertRaisesRegex(install_codex.InstallError, "newer than candidate"):
            install_codex.build_plan(home, ROOT)

    def test_semver_comparison_orders_prerelease_and_release_versions(self) -> None:
        self.assertLess(install_codex._compare_semver("0.3.0-dev.4", "0.3.0-dev.5"), 0)
        self.assertLess(install_codex._compare_semver("0.3.0-dev.5", "0.3.0"), 0)
        self.assertLess(install_codex._compare_semver("0.9.0-local.21", "0.9.0"), 0)
        self.assertLess(install_codex._compare_semver("0.3.0", "0.4.0-dev.1"), 0)
        self.assertEqual(install_codex._compare_semver("0.3.0+machine.1", "0.3.0+machine.2"), 0)
        with self.assertRaisesRegex(install_codex.InstallError, "Invalid harness version"):
            install_codex._compare_semver("0.3.0-01", "0.3.0")

    def test_portable_source_copy_installs_without_original_repository_path(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        portable_repo = Path(temporary.name) / "portable-harness"
        shutil.copytree(
            ROOT,
            portable_repo,
            ignore=shutil.ignore_patterns(".git", ".tmp", "__pycache__", "*.pyc", "*.pyo"),
        )
        portable_skill = portable_repo / "src/codex/skills/work-governance/SKILL.md"
        portable_payload = portable_skill.read_bytes() + b"\n<!-- Portable source fixture. -->\n"
        portable_skill.write_bytes(portable_payload)
        installer = portable_repo / "scripts" / "install_codex.py"
        planned = subprocess.run(
            [sys.executable, str(installer), "plan", "--codex-home", str(home)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, planned.returncode, planned.stderr)
        plan_id = re.search(r"^Plan ID: (\w+)$", planned.stdout, re.MULTILINE)
        self.assertIsNotNone(plan_id)
        applied = subprocess.run(
            [
                sys.executable,
                str(installer),
                "apply",
                "--codex-home",
                str(home),
                "--expected-plan",
                plan_id.group(1),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, applied.returncode, applied.stderr)
        state = json.loads((home / install_codex.STATE_NAME).read_text(encoding="utf-8"))
        self.assertEqual(str(portable_repo.resolve()), state["source_repo"])
        self.assertNotEqual(str(ROOT.resolve()), state["source_repo"])
        self.assertNotEqual(
            (ROOT / "src/codex/skills/work-governance/SKILL.md").read_bytes(),
            portable_payload,
        )
        self.assertEqual(
            portable_payload, (home / "skills/work-governance/SKILL.md").read_bytes(),
        )

    def test_invalid_installation_state_is_reported_without_a_traceback(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        (home / install_codex.STATE_NAME).write_text(
            json.dumps({"directories": []}),
            encoding="utf-8",
        )

        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "install_codex.py"), "plan", "--codex-home", str(home)],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(2, result.returncode)
        self.assertIn("ERROR: Invalid installation state fields", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_rollback_rejects_a_backup_source_outside_the_backup_directory(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        target = home / "skills" / "work-governance"
        sentinel = (target / "SKILL.md").read_text(encoding="utf-8")
        state = json.loads((home / install_codex.STATE_NAME).read_text(encoding="utf-8"))
        metadata_path = Path(state["last_backup"]) / "backup.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata["directories"]["skills/work-governance"] = {
            "present": True,
            "backup": "../../outside",
        }
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")

        with self.assertRaisesRegex(install_codex.InstallError, "Invalid backup source"):
            install_codex.rollback(home, ROOT)

        self.assertEqual(sentinel, (target / "SKILL.md").read_text(encoding="utf-8"))

    def test_rollback_validates_a_missing_backup_before_removing_the_target(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        target = home / "skills" / "work-governance"
        sentinel = (target / "SKILL.md").read_text(encoding="utf-8")
        state = json.loads((home / install_codex.STATE_NAME).read_text(encoding="utf-8"))
        metadata_path = Path(state["last_backup"]) / "backup.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata["directories"]["skills/work-governance"]["present"] = True
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")

        with self.assertRaisesRegex(install_codex.InstallError, "Backup source is missing|integrity check failed"):
            install_codex.rollback(home, ROOT)

        self.assertEqual(sentinel, (target / "SKILL.md").read_text(encoding="utf-8"))

    def test_apply_failure_restores_previous_managed_content(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        agents = home / "AGENTS.md"
        original_agents = (
            "before\n\n<!-- grill-with-docs:begin -->\nold grill\n<!-- grill-with-docs:end -->\nafter\n"
        )
        agents.write_text(original_agents, encoding="utf-8")
        target = home / "skills" / "grill-with-docs"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("old skill\n", encoding="utf-8")
        plan = install_codex.build_plan(home, ROOT)

        original_atomic_write = install_codex._atomic_write
        failed = False

        def fail_state_once(path: Path, data: bytes, **kwargs) -> None:
            nonlocal failed
            if path.name == install_codex.STATE_NAME and not failed:
                failed = True
                raise OSError("simulated state write failure")
            original_atomic_write(path, data, **kwargs)

        install_codex._atomic_write = fail_state_once
        self.addCleanup(setattr, install_codex, "_atomic_write", original_atomic_write)
        with self.assertRaisesRegex(install_codex.InstallError, "previous managed content was restored"):
            install_codex.apply_plan(home, plan["plan_id"], adopt_existing=True, repo_root=ROOT)

        self.assertEqual("old skill\n", (target / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(original_agents, agents.read_text(encoding="utf-8"))
        self.assertFalse((home / install_codex.STATE_NAME).exists())

    def test_upgrade_then_rollback_restores_the_previous_release(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        old_repo = Path(temporary.name) / "old-harness"
        manifest = {
            "schema_version": 1,
            "harness_version": "0.3.0",
            "platform": "codex",
            "managed_directories": [
                {"source": "src/work-governance", "target": "skills/work-governance"},
                {"source": "src/grill-with-docs", "target": "skills/grill-with-docs"},
            ],
            "managed_blocks": [],
            "excluded_targets": ["config.toml"],
        }
        (old_repo / "harness").mkdir(parents=True)
        (old_repo / "harness" / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n",
            encoding="utf-8",
        )
        for name in ("work-governance", "grill-with-docs"):
            source = old_repo / "src" / name
            source.mkdir(parents=True)
            (source / "SKILL.md").write_text(f"old {name}\n", encoding="utf-8")

        old_plan = install_codex.build_plan(home, old_repo)
        install_codex.apply_plan(home, old_plan["plan_id"], repo_root=old_repo)
        new_plan = install_codex.build_plan(home, ROOT)
        install_codex.apply_plan(home, new_plan["plan_id"], repo_root=ROOT)
        self.assertTrue((home / "skills" / "project-memory").is_dir())
        self.assertTrue((home / "skills" / "project-adapter").is_dir())
        self.assertTrue((home / "skills" / "bounded-subagent-orchestration").is_dir())
        self.assertTrue((home / "skills" / "pah-review").is_dir())

        changed_repo = Path(temporary.name) / "changed-harness"
        (changed_repo / "harness").mkdir(parents=True)
        changed_manifest = {
            "schema_version": 1,
            "harness_version": "9.0.0",
            "platform": "codex",
            "managed_directories": [{"source": "src/other", "target": "skills/other"}],
            "managed_blocks": [],
            "excluded_targets": [],
        }
        (changed_repo / "harness" / "manifest.json").write_text(
            json.dumps(changed_manifest, indent=2) + "\n",
            encoding="utf-8",
        )

        result = install_codex.rollback(home, changed_repo)

        self.assertEqual("0.3.0", result["previous_version"])
        self.assertEqual("old work-governance\n", (home / "skills" / "work-governance" / "SKILL.md").read_text())
        self.assertFalse((home / "skills" / "project-memory").exists())
        self.assertFalse((home / "skills" / "project-adapter").exists())
        self.assertFalse((home / "skills" / "bounded-subagent-orchestration").exists())
        self.assertFalse((home / "skills" / "pah-review").exists())

    def test_selection_helpers_preserve_catalog_and_validate_policy(self) -> None:
        manifest = install_codex._load_manifest(ROOT)
        original = json.loads(json.dumps(manifest))
        requested = ["grill-with-docs", "bounded-subagent-orchestration", "grill-with-docs"]
        resolved = install_codex.resolve_skipped_skills(manifest, None, requested, platform="codex")
        self.assertEqual(["bounded-subagent-orchestration", "grill-with-docs"], resolved)
        selected = install_codex.select_skill_manifest(manifest, resolved)
        self.assertEqual(
            {item["target"] for item in manifest["managed_directories"]} -
            {f"skills/{name}" for name in resolved},
            {item["target"] for item in selected["managed_directories"]},
        )
        selected["managed_blocks"].clear()
        selected["managed_directories"][0]["source"] = "changed"
        self.assertEqual(original, manifest)
        for name in ("unknown-skill", "handoff", "implement", "../grill-with-docs",
                     "skills/grill-with-docs", "", "Grill-with-docs", "nul", *install_codex.REQUIRED_SKILLS):
            with self.subTest(name=name), self.assertRaises(install_codex.InstallError):
                install_codex.resolve_skipped_skills(manifest, None, [name], platform="codex")

    def test_selection_history_is_nonmutating_and_not_translated(self) -> None:
        manifest = install_codex._load_manifest(ROOT)
        v2 = {"schema_version": 2, "harness_version": "0.10.0",
              "skipped_skills": ["handoff", "implement", "retired-method", "grill-with-docs"]}
        before = json.loads(json.dumps(v2))
        self.assertEqual(["grill-with-docs"], install_codex.resolve_skipped_skills(manifest, v2, None, platform="omp"))
        self.assertEqual([], install_codex.resolve_skipped_skills(manifest, v2, [], platform="omp"))
        self.assertEqual(before, v2)
        with self.assertRaisesRegex(install_codex.InstallError, "Unknown"):
            install_codex.resolve_skipped_skills(manifest, v2, ["retired-method"], platform="codex")

    def test_consolidated_prerelease_migrates_saved_review_and_implementation_selection(self) -> None:
        manifest = install_codex._load_manifest(ROOT)
        manifest["harness_version"] = "0.11.0-rc.1"
        state = {"schema_version": 2, "harness_version": "0.10.0",
                 "skipped_skills": ["code-review", "matt-implement", "implement-spec", "prototype"]}
        self.assertEqual(["pah-implement", "prototype"], install_codex.resolve_skipped_skills(
            manifest, state, None, platform="codex"))
        self.assertEqual([], install_codex.resolve_skipped_skills(manifest, state, [], platform="codex"))
        with self.assertRaisesRegex(install_codex.InstallError, "Required skills"):
            install_codex.resolve_skipped_skills(manifest, state, ["pah-review"], platform="codex")

    def test_released_pr_exclusion_moves_to_optional_pah_pr(self) -> None:
        manifest = install_codex._load_manifest(ROOT, platform="claude")
        state = {"schema_version": 2, "harness_version": "0.11.0", "skipped_skills": ["pr"]}
        self.assertEqual(["pah-pr"], install_codex.resolve_skipped_skills(manifest, state, None, platform="claude"))
        self.assertEqual([], install_codex.resolve_skipped_skills(manifest, state, [], platform="claude"))
        with self.assertRaisesRegex(install_codex.InstallError, "Unknown skipped skill"):
            install_codex.resolve_skipped_skills(manifest, state, ["pr"], platform="claude")

    def test_cli_selection_round_trip_and_rejections(self) -> None:
        temporary, home = self.make_home()
        self.addCleanup(temporary.cleanup)
        command = [sys.executable, "-B", str(ROOT / "scripts/install_codex.py")]

        def run(action: str, *options: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [*command, action, "--codex-home", str(home), *options],
                capture_output=True, text=True, check=False,
            )

        for action, options in (
            ("plan", ("--all-skills", "--skip-skill", "grill-with-docs")),
            ("rollback", ("--skip-skill", "grill-with-docs")),
            ("recover", ("--all-skills",)),
            ("plan", ("--skip-skill", "work-governance")),
            ("plan", ("--skip-skill", "unknown-skill")),
            ("plan", ("--skip-skill", "handoff")),
            ("plan", ("--skip-skill", "implement")),
        ):
            with self.subTest(action=action, options=options):
                refused = run(action, *options)
                self.assertEqual(2, refused.returncode, refused.stderr)
                self.assertEqual([], list(home.iterdir()))
        planned = run("plan", "--skip-skill", "grill-with-docs", "--skip-skill", "grill-with-docs")
        self.assertEqual(0, planned.returncode, planned.stderr)
        self.assertIn("Skipped skills: grill-with-docs", planned.stdout)
        plan_id = re.search(r"^Plan ID: (\w+)$", planned.stdout, re.MULTILINE)
        self.assertIsNotNone(plan_id)
        changed = run("apply", "--expected-plan", plan_id.group(1), "--all-skills")
        self.assertEqual(2, changed.returncode)
        self.assertIn("Plan changed", changed.stderr)
        self.assertEqual([], list(home.iterdir()))
        applied = run("apply", "--expected-plan", plan_id.group(1), "--skip-skill", "grill-with-docs")
        self.assertEqual(0, applied.returncode, applied.stderr)
        self.assertFalse((home / "skills/grill-with-docs").exists())
        persisted = run("plan")
        self.assertEqual(0, persisted.returncode, persisted.stderr)
        self.assertIn("Skipped skills: grill-with-docs", persisted.stdout)
        self.assertTrue(all(
            line.startswith("- unchanged") for line in persisted.stdout.splitlines() if line.startswith("- ")
        ), persisted.stdout)
        restored = run("rollback")
        self.assertEqual(0, restored.returncode, restored.stderr)
        self.assertFalse((home / install_codex.STATE_NAME).exists())


if __name__ == "__main__":
    unittest.main()
