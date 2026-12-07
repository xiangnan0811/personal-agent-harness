from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "src" / "codex" / "skills"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


memory = load("reg_memory", SKILLS / "project-memory/scripts/project_memory.py")
state = load("reg_state", SKILLS / "work-governance/scripts/private_work_state.py")
linker = load("reg_linker", SKILLS / "work-governance/scripts/link_identity.py")
install_omp = load("reg_omp", ROOT / "scripts/install_omp.py")
install_agy = load("reg_agy", ROOT / "scripts/install_agy.py")
install_pi = load("reg_pi", ROOT / "scripts/install_pi.py")


class ReviewRegressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.now = datetime(2026, 9, 13, 12, 0, tzinfo=UTC)

    def test_heading_anchor_after_seed_is_valid(self) -> None:
        project = self.base / "project"
        project.mkdir()
        subprocess.check_call(["git", "init", "-b", "main"], cwd=project, stdout=subprocess.DEVNULL)
        (project / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
        decisions = project / "docs" / "decisions"
        decisions.mkdir(parents=True)
        (decisions / "guide.md").write_text("# Guidance\nKeep this.\n", encoding="utf-8")
        memory.seed_index(self.base / "memory", project, apply=True, now=self.now)
        audit = memory.audit_index(self.base / "memory", project)
        self.assertEqual("valid", audit["outcome"], audit)

    def test_same_name_file_does_not_satisfy_repo_relative_pointer(self) -> None:
        import subprocess

        project = self.base / "project"
        sub = project / "sub"
        sub.mkdir(parents=True)
        (project / "AGENTS.md").write_text("root contract\n", encoding="utf-8")
        (sub / "AGENTS.md").write_text("nested contract\n", encoding="utf-8")
        subprocess.check_call(["git", "init", "-b", "main"], cwd=project, stdout=subprocess.DEVNULL)
        memory.register_entry(
            self.base / "memory",
            project,
            kind="current_contract",
            topic="Root agents",
            source="AGENTS.md",
            scope="root",
            keywords=["root"],
            now=self.now,
        )
        (project / "AGENTS.md").unlink()
        result = memory.search_index(self.base / "memory", sub, "Root agents")
        self.assertEqual("degraded", result["outcome"])
        self.assertTrue(result["degraded"])
        self.assertTrue(result["stale_pointers"])

    def test_complete_requires_matching_revision(self) -> None:
        project = self.base / "project"
        project.mkdir()
        subprocess.check_call(["git", "init", "-b", "main"], cwd=project, stdout=subprocess.DEVNULL)
        record = state.create_record(
            self.base / "state",
            project=project,
            goal="work",
            scope="scope",
            next_action="do",
            evidence=["ok"],
        )
        updated = state.update_record(
            self.base / "state",
            record["id"],
            next_action="retry",
            blockers=["failed"],
            expected_revision=1,
        )
        self.assertEqual(2, updated["revision"])
        with self.assertRaisesRegex(state.StateError, "revision conflict"):
            state.complete_record(
                self.base / "state",
                record["id"],
                evidence=["stale"],
                expected_revision=1,
            )
        loaded = state.load_record(self.base / "state", record["id"])
        self.assertEqual("blocked", loaded["status"])
        core = json.loads((self.base / "state" / "records" / f"{record['id']}.json").read_text(encoding="utf-8"))
        self.assertEqual(1, core["schema_version"])
        self.assertNotIn("revision", core)
        extra_path = self.base / "state" / "extensions" / f"{record['id']}.json"
        extra = json.loads(extra_path.read_text(encoding="utf-8"))
        extra["updated_at"] = "2020-01-01T00:00:00Z"
        extra["status"] = "active"
        extra_path.write_text(json.dumps(extra), encoding="utf-8")
        core["status"] = "completed"
        core["next_action"] = ""
        core["completed_at"] = "2026-09-13T12:00:00Z"
        core["blockers"] = []
        (self.base / "state" / "records" / f"{record['id']}.json").write_text(json.dumps(core), encoding="utf-8")
        reconciled = state.load_record(self.base / "state", record["id"])
        self.assertEqual("completed", reconciled["status"])
        self.assertGreater(reconciled["revision"], extra["revision"])

    def test_old_subdirectory_index_keeps_workspace_base(self) -> None:
        import subprocess

        project = self.base / "repo"
        sub = project / "sub"
        sub.mkdir(parents=True)
        (project / "AGENTS.md").write_text("root\n", encoding="utf-8")
        (sub / "AGENTS.md").write_text("# Nested\n", encoding="utf-8")
        subprocess.check_call(["git", "init", "-b", "main"], cwd=project, stdout=subprocess.DEVNULL)
        cwd_key = memory.inspect_workspace(sub).legacy_cwd_key
        index = {
            "schema_version": 1,
            "project_key": cwd_key,
            "updated_at": "2026-09-13T12:00:00Z",
            "entries": [
                {
                    "id": "a" * 16,
                    "kind": "current_contract",
                    "topic": "Nested agents",
                    "keywords": ["nested"],
                    "source": "AGENTS.md",
                    "anchor": "Nested",
                    "scope": "sub",
                    "status": "current",
                    "superseded_by": None,
                    "updated_at": "2026-09-13T12:00:00Z",
                }
            ],
        }
        store = self.base / "memory" / "indexes"
        store.mkdir(parents=True)
        (store / f"{cwd_key}.json").write_text(json.dumps(index), encoding="utf-8")
        (project / "AGENTS.md").unlink()
        result = memory.search_index(self.base / "memory", sub, "Nested agents")
        self.assertEqual("matches", result["outcome"])
        self.assertFalse(result["degraded"])

    def test_root_commit_index_is_not_auto_shared(self) -> None:
        import subprocess

        def git(root: Path, *args: str) -> str:
            return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

        first = self.base / "hist-a"
        first.mkdir()
        git(first, "init", "-b", "main")
        git(first, "config", "user.name", "Fixture")
        git(first, "config", "user.email", "fixture@example.invalid")
        git(first, "config", "commit.gpgsign", "false")
        (first / "AGENTS.md").write_text("# Contract\n", encoding="utf-8")
        git(first, "add", ".")
        git(first, "commit", "-m", "fixture")
        bundle = self.base / "repo.bundle"
        git(first, "bundle", "create", str(bundle), "HEAD")
        identity = memory.inspect_workspace(first)
        root_commit_key = identity.root_commit_key
        self.assertIsNotNone(root_commit_key)
        store = self.base / "memory" / "indexes"
        store.mkdir(parents=True)
        (store / f"{root_commit_key}.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "project_key": root_commit_key,
                    "updated_at": "2026-09-13T12:00:00Z",
                    "entries": [
                        {
                            "id": "b" * 16,
                            "kind": "current_contract",
                            "topic": "Historic",
                            "keywords": ["historic"],
                            "source": "AGENTS.md",
                            "anchor": "Contract",
                            "scope": "root",
                            "status": "current",
                            "superseded_by": None,
                            "updated_at": "2026-09-13T12:00:00Z",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        second = self.base / "hist-b"
        subprocess.check_call(["git", "clone", str(bundle), str(second)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        result = memory.search_index(self.base / "memory", second, "Historic")
        self.assertEqual("needs_link", result["outcome"])
        self.assertEqual(root_commit_key, result["previous_key"])

    def test_independent_clones_do_not_share_memory(self) -> None:
        import subprocess

        def git(root: Path, *args: str) -> None:
            subprocess.check_call(["git", "-C", str(root), *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        first = self.base / "clone-a"
        second = self.base / "clone-b"
        for root in (first, second):
            root.mkdir()
            git(root, "init", "-b", "main")
            git(root, "config", "user.name", "Fixture")
            git(root, "config", "user.email", "fixture@example.invalid")
            git(root, "config", "commit.gpgsign", "false")
            (root / "AGENTS.md").write_text("# Contract\n", encoding="utf-8")
            git(root, "add", ".")
            git(root, "commit", "-m", "fixture")
            git(root, "remote", "add", "origin", "https://example.invalid/same.git")
        memory.register_entry(
            self.base / "memory",
            first,
            kind="current_contract",
            topic="Shared remote",
            source="AGENTS.md",
            scope="a",
            keywords=["shared"],
            now=self.now,
        )
        result = memory.search_index(self.base / "memory", second, "Shared remote")
        self.assertEqual("no_index", result["outcome"])

    def test_installers_recognize_current_managed_blocks_without_state(self) -> None:
        installers = {"omp": install_omp, "agy": install_agy, "pi": install_pi}
        for owner, installer in installers.items():
            home = self.base / owner
            home.mkdir()
            for block in installer._manifest()["managed_blocks"]:
                body = (ROOT / block["source"]).read_text(encoding="utf-8")
                rendered = installer.ic._block_text(block["begin"], block["end"], body)
                (home / block["target"]).write_text(rendered, encoding="utf-8")
            for reader, module in installers.items():
                with self.subTest(owner=owner, reader=reader):
                    self.assertEqual(owner, module._managed_block_platform(home))

    def test_follower_rollback_refuses_local_skill_edits(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                home = self.base / f"{name}-skill-edit"
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                skill = home / "skills" / "work-governance" / "SKILL.md"
                skill.write_text(skill.read_text(encoding="utf-8") + "\n# local\n", encoding="utf-8")
                with self.assertRaisesRegex(module.InstallError, "Locally modified"):
                    module.rollback(home)
                self.assertIn("# local", skill.read_text(encoding="utf-8"))

    def test_omp_rollback_keeps_text_outside_managed_block(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                home = self.base / name
                home.mkdir()
                (home / "AGENTS.md").write_text("# Keep me\n", encoding="utf-8")
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                target = home / "AGENTS.md"
                target.write_text(target.read_text(encoding="utf-8") + "\n# user note\n", encoding="utf-8")
                module.rollback(home)
                text = target.read_text(encoding="utf-8")
                self.assertIn("# Keep me", text)
                self.assertIn("# user note", text)
                self.assertNotIn("<!-- personal-harness:begin -->", text)

    def test_corrupt_backup_does_not_clobber_install(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                home = self.base / f"{name}-backup"
                home.mkdir()
                previous = home / "skills" / "work-governance"
                previous.mkdir(parents=True)
                (previous / "SKILL.md").write_text("previous\n", encoding="utf-8")
                plan = module.build_plan(home, ROOT)
                result = module.apply_plan(home, plan["plan_id"], adopt_existing=True, repo_root=ROOT)
                original = (home / "skills" / "work-governance" / "SKILL.md").read_bytes()
                stored = next((Path(result["backup"]) / "directories").rglob("SKILL.md"))
                stored.write_text("corrupt\n", encoding="utf-8")
                with self.assertRaisesRegex(module.InstallError, "corrupt"):
                    module.rollback(home)
                self.assertEqual(original, (home / "skills" / "work-governance" / "SKILL.md").read_bytes())

    def test_backup_metadata_tampering_is_detected(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                home = self.base / f"{name}-metadata-tamper"
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                backup = Path(json.loads((home / module.STATE_NAME).read_text(encoding="utf-8"))["last_backup"])
                metadata = json.loads((backup / "metadata.json").read_text(encoding="utf-8"))
                metadata["previous_state"] = {"harness_version": "0.0.1"}
                (backup / "metadata.json").write_text(
                    json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
                with self.assertRaisesRegex(module.InstallError, "integrity"):
                    module.rollback(home)

    def test_missing_integrity_sidecar_blocks_rollback(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                home = self.base / f"{name}-no-sidecar"
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                backup = Path(json.loads((home / module.STATE_NAME).read_text(encoding="utf-8"))["last_backup"])
                # A current-format backup without its sidecar must not silently fall
                # back to legacy handling, which trusted `created` and deleted paths.
                (backup / "integrity.json").unlink()
                victim = home / "not-managed-by-harness.txt"
                victim.write_text("keep me\n", encoding="utf-8")
                metadata = json.loads((backup / "metadata.json").read_text(encoding="utf-8"))
                metadata["snapshot"].setdefault("created", []).append(victim.name)
                (backup / "metadata.json").write_text(
                    json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )

                with self.assertRaisesRegex(module.InstallError, "missing its integrity sidecar"):
                    module.rollback(home)

                self.assertTrue(victim.exists())

    def test_recover_refuses_edits_after_interrupt(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                home = self.base / f"{name}-recover-edit"
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                result = module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                backup = result["backup"]
                (home / module.TRANSACTION_NAME).write_text(
                    json.dumps(
                        {
                            "schema_version": 1,
                            "backup": backup,
                            "backup_digest": module.ic._sha256(
                                (Path(backup) / "metadata.json").read_bytes()
                            ),
                            "actions": plan["actions"],
                            "committed": False,
                        }
                    ),
                    encoding="utf-8",
                )
                skill = home / "skills" / "work-governance" / "SKILL.md"
                skill.write_text(skill.read_text(encoding="utf-8") + "\n# after interrupt\n", encoding="utf-8")
                with self.assertRaisesRegex(module.InstallError, "changed since interruption"):
                    module.recover(home)
                self.assertIn("# after interrupt", skill.read_text(encoding="utf-8"))

    def test_unfinished_transaction_blocks_plan_until_recover(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                home = self.base / f"{name}-tx"
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                (home / module.TRANSACTION_NAME).write_text(
                    json.dumps(
                        {
                            "schema_version": 1,
                            "backup": "missing",
                            "backup_digest": "0" * 64,
                            "actions": [],
                        }
                    ),
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(module.InstallError, "Unfinished installation transaction"):
                    module.build_plan(home, ROOT)

    def test_omp_rollback_records_restore_targets_and_survives_interrupt(self) -> None:
        home = self.base / "omp-rollback-interrupt"
        home.mkdir()
        (home / "AGENTS.md").write_text("# Keep me\n", encoding="utf-8")
        plan = install_omp.build_plan(home, ROOT)
        install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        backup = Path(json.loads((home / install_omp.STATE_NAME).read_text(encoding="utf-8"))["last_backup"])
        metadata = json.loads((backup / "metadata.json").read_text(encoding="utf-8"))
        target_rel = "skills/work-governance"
        stored = backup / "directories" / target_rel
        if stored.exists():
            shutil.rmtree(stored)
        stored.mkdir(parents=True)
        (stored / "SKILL.md").write_text("old-skill\n", encoding="utf-8")
        old_hash = install_omp.ic._tree_hash(stored)
        metadata["snapshot"]["directories"] = {target_rel: old_hash}
        metadata["snapshot"]["created"] = [
            item for item in metadata["snapshot"].get("created", []) if item != target_rel
        ]
        (backup / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        # Keep the backup internally consistent after the rewrite.
        install_omp.ic._write_backup_integrity(backup, metadata, metadata["snapshot"])

        def partial_restore(home_path: Path, backup_path: Path) -> None:
            snapshot = json.loads((Path(backup_path) / "metadata.json").read_text(encoding="utf-8"))["snapshot"]
            created_dirs = [relative for relative in snapshot.get("created", []) if (home_path / relative).is_dir()]
            if created_dirs:
                shutil.rmtree(home_path / created_dirs[0])
            raise OSError("interrupted rollback")

        with mock.patch.object(install_omp, "_restore_backup", partial_restore):
            with self.assertRaisesRegex(install_omp.InstallError, "Rollback failed"):
                install_omp.rollback(home)

        transaction = json.loads((home / install_omp.TRANSACTION_NAME).read_text(encoding="utf-8"))
        skill_action = next(action for action in transaction["actions"] if action["target"] == target_rel)
        self.assertEqual(old_hash, skill_action["desired"])
        block_action = next(action for action in transaction["actions"] if action["kind"] == "block")
        self.assertEqual("<!-- personal-harness:end -->", block_action.get("end"))
        self.assertTrue(transaction.get("restoring") or transaction.get("phase") == "restore")

        install_omp.recover(home)
        self.assertFalse((home / install_omp.TRANSACTION_NAME).exists())
        agents = (home / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# Keep me", agents)
        self.assertNotIn("personal-harness:begin", agents)
        self.assertEqual("old-skill\n", (home / target_rel / "SKILL.md").read_text(encoding="utf-8"))

    def test_omp_rollback_interrupt_before_write_does_not_duplicate_block(self) -> None:
        home = self.base / "omp-rollback-before-write"
        home.mkdir()
        (home / "AGENTS.md").write_text("# Keep me\n", encoding="utf-8")
        plan = install_omp.build_plan(home, ROOT)
        install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)

        with mock.patch.object(install_omp, "_restore_backup", side_effect=OSError("before write")):
            with self.assertRaisesRegex(install_omp.InstallError, "Rollback failed"):
                install_omp.rollback(home)

        transaction = json.loads((home / install_omp.TRANSACTION_NAME).read_text(encoding="utf-8"))
        block_action = next(action for action in transaction["actions"] if action["kind"] == "block")
        self.assertEqual("<!-- personal-harness:end -->", block_action.get("end"))
        install_omp.recover(home)
        agents = (home / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# Keep me", agents)
        self.assertNotIn("personal-harness:begin", agents)
        self.assertEqual(0, agents.count("<!-- personal-harness:begin -->"))

    def test_committed_cleanup_restore_interrupt_is_not_success(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                home = self.base / f"{name}-committed-restore"
                home.mkdir()
                finish_raised = {"done": False}
                original_finish = module._finish_transaction

                def finish(home_path: Path) -> None:
                    if not finish_raised["done"]:
                        finish_raised["done"] = True
                        raise OSError("cleanup failed")
                    original_finish(home_path)

                def partial_restore(home_path: Path, backup_path: Path) -> None:
                    snapshot = json.loads((Path(backup_path) / "metadata.json").read_text(encoding="utf-8"))["snapshot"]
                    created_dirs = [relative for relative in snapshot.get("created", []) if (home_path / relative).is_dir()]
                    if created_dirs:
                        shutil.rmtree(home_path / created_dirs[0])
                    raise OSError("interrupted restore")

                with mock.patch.object(module, "_finish_transaction", finish):
                    with mock.patch.object(module, "_restore_backup", partial_restore):
                        plan = module.build_plan(home, ROOT)
                        with self.assertRaisesRegex(module.InstallError, "recover"):
                            module.apply_plan(home, plan["plan_id"], repo_root=ROOT)

                transaction = json.loads((home / module.TRANSACTION_NAME).read_text(encoding="utf-8"))
                self.assertTrue(transaction.get("restoring") or transaction.get("phase") == "restore")
                self.assertIsNot(True, transaction.get("committed"))
                recovered = module.recover(home)
                self.assertNotEqual(True, recovered.get("committed"))
                self.assertFalse((home / module.TRANSACTION_NAME).exists())
                self.assertFalse((home / module.STATE_NAME).exists())
                self.assertFalse((home / "skills" / "work-governance").exists())

    def test_old_helper_successive_updates_do_not_share_revision(self) -> None:
        project = self.base / "project-rev"
        project.mkdir()
        subprocess.check_call(["git", "init", "-b", "main"], cwd=project, stdout=subprocess.DEVNULL)
        record = state.create_record(
            self.base / "state",
            project=project,
            goal="work",
            scope="scope",
            next_action="do",
            evidence=["ok"],
        )
        path = self.base / "state" / "records" / f"{record['id']}.json"
        core = json.loads(path.read_text(encoding="utf-8"))
        core["next_action"] = "A"
        core["updated_at"] = "2026-09-13T13:00:00Z"
        path.write_text(json.dumps(core), encoding="utf-8")
        first = state.load_record(self.base / "state", record["id"])
        core = json.loads(path.read_text(encoding="utf-8"))
        core["next_action"] = "B"
        core["updated_at"] = "2026-09-13T14:00:00Z"
        path.write_text(json.dumps(core), encoding="utf-8")
        second = state.load_record(self.base / "state", record["id"])
        self.assertEqual("A", first["next_action"])
        self.assertEqual("B", second["next_action"])
        self.assertNotEqual(first["revision"], second["revision"])
        with self.assertRaisesRegex(state.StateError, "revision conflict"):
            state.update_record(
                self.base / "state",
                record["id"],
                next_action="from-A",
                expected_revision=first["revision"],
            )
        self.assertEqual("B", state.load_record(self.base / "state", record["id"])["next_action"])

    def _linked_clone_pair(self) -> tuple[Path, Path]:
        old = self.base / "old-repo"
        new = self.base / "new-repo"
        old.mkdir()
        (old / "AGENTS.md").write_text("# Root guidance\n", encoding="utf-8")
        (old / "sub").mkdir()
        (old / "sub" / "AGENTS.md").write_text("# Module guidance\n", encoding="utf-8")
        subprocess.check_call(["git", "init", "-b", "main"], cwd=old, stdout=subprocess.DEVNULL)
        subprocess.check_call(
            ["git", "-C", str(old), "-c", "user.name=Fixture", "-c", "user.email=f@example.invalid",
             "-c", "commit.gpgsign=false", "add", "."],
            stdout=subprocess.DEVNULL,
        )
        subprocess.check_call(
            ["git", "-C", str(old), "-c", "user.name=Fixture", "-c", "user.email=f@example.invalid",
             "-c", "commit.gpgsign=false", "commit", "-m", "fixture"],
            stdout=subprocess.DEVNULL,
        )
        subprocess.check_call(
            ["git", "clone", "--no-hardlinks", str(old), str(new)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return old, new

    def _write_legacy_index(self, store: Path, project: Path, anchor: str) -> str:
        key = memory.inspect_workspace(project).legacy_cwd_key
        index = {
            "schema_version": 1,
            "project_key": key,
            "updated_at": "2026-09-13T12:00:00Z",
            "entries": [
                {
                    "id": "c" * 16,
                    "kind": "current_contract",
                    "topic": "Guidance",
                    "keywords": ["guidance"],
                    "source": "AGENTS.md",
                    "anchor": anchor,
                    "scope": "all",
                    "status": "current",
                    "superseded_by": None,
                    "updated_at": "2026-09-13T12:00:00Z",
                }
            ],
        }
        indexes = store / "indexes"
        indexes.mkdir(parents=True)
        (indexes / f"{key}.json").write_text(json.dumps(index), encoding="utf-8")
        return key

    def test_linked_subdirectory_index_keeps_workspace_origin(self) -> None:
        old, new = self._linked_clone_pair()
        store = self.base / "memory"
        key = self._write_legacy_index(store, old / "sub", "Module guidance")
        preview = linker.link("memory", new / "sub", key, state_root=store)
        linker.link(
            "memory",
            new / "sub",
            key,
            state_root=store,
            apply=True,
            expected_key=preview["project_key"],
        )
        stored = json.loads((store / "indexes" / f"{key}.json").read_text(encoding="utf-8"))
        self.assertEqual("repo", stored["entries"][0]["source_base"])
        self.assertEqual("sub/AGENTS.md", stored["entries"][0]["source"])
        (new / "AGENTS.md").unlink()
        self.assertEqual("valid", memory.audit_index(store, new / "sub")["outcome"])
        self.assertEqual("valid", memory.audit_index(store, new)["outcome"])
        result = memory.search_index(store, new / "sub", "Guidance")
        self.assertEqual("matches", result["outcome"])
        self.assertEqual("sub/AGENTS.md", result["results"][0]["source"])
        self.assertFalse(result["degraded"])

    def test_root_origin_index_linked_from_subdirectory_stays_repo(self) -> None:
        old, new = self._linked_clone_pair()
        store = self.base / "root-memory"
        key = self._write_legacy_index(store, old, "Root guidance")
        preview = linker.link("memory", new / "sub", key, state_root=store)
        linker.link(
            "memory",
            new / "sub",
            key,
            state_root=store,
            apply=True,
            expected_key=preview["project_key"],
        )
        stored = json.loads((store / "indexes" / f"{key}.json").read_text(encoding="utf-8"))
        self.assertEqual("repo", stored["entries"][0]["source_base"])
        self.assertEqual("AGENTS.md", stored["entries"][0]["source"])
        audit = memory.audit_index(store, new / "sub")
        self.assertEqual("valid", audit["outcome"], audit)
        (new / "AGENTS.md").unlink()
        missing = memory.search_index(store, new / "sub", "Guidance")
        self.assertIn(missing["outcome"], {"degraded", "no_relevant_records"})
        self.assertNotEqual("matches", missing["outcome"])

    def test_unanchored_root_index_from_subdirectory_is_ambiguous(self) -> None:
        old, new = self._linked_clone_pair()
        store = self.base / "unanchored"
        key = self._write_legacy_index(store, old, "")
        with self.assertRaisesRegex(RuntimeError, "Ambiguous legacy source origin"):
            linker.link("memory", new / "sub", key, state_root=store)
        self.assertFalse((store / "identity-links.json").exists())
        original = (store / "indexes" / f"{key}.json").read_bytes()
        preview = linker.link(
            "memory", new / "sub", key, state_root=store, source_base="repo"
        )
        linker.link(
            "memory",
            new / "sub",
            key,
            state_root=store,
            apply=True,
            expected_key=preview["project_key"],
            source_base="repo",
        )
        stored = json.loads((store / "indexes" / f"{key}.json").read_text(encoding="utf-8"))
        self.assertEqual("repo", stored["entries"][0]["source_base"])
        self.assertEqual("AGENTS.md", stored["entries"][0]["source"])
        self.assertNotEqual(original, (store / "indexes" / f"{key}.json").read_bytes())
        (new / "AGENTS.md").unlink()
        missing = memory.search_index(store, new / "sub", "Guidance")
        self.assertNotEqual("matches", missing["outcome"])

    def test_missing_module_source_is_not_replaced_by_root_homonym(self) -> None:
        old, new = self._linked_clone_pair()
        (new / "sub" / "AGENTS.md").unlink()
        store = self.base / "missing-cwd"
        key = self._write_legacy_index(store, old / "sub", "Module guidance")
        with self.assertRaisesRegex(RuntimeError, "Indexed source is not a normal file"):
            linker.link("memory", new / "sub", key, state_root=store)
        self.assertFalse((store / "identity-links.json").exists())

    def test_oversized_source_migration_does_not_commit_alias(self) -> None:
        old, new = self._linked_clone_pair()
        store = self.base / "bounded"
        key = memory.inspect_workspace(old).legacy_cwd_key
        index = {
            "schema_version": 1,
            "project_key": key,
            "updated_at": "2026-09-13T12:00:00Z",
            "entries": [
                {
                    "id": f"{i:016x}",
                    "kind": "current_contract",
                    "topic": "t" * 160,
                    "keywords": [],
                    "source": "AGENTS.md",
                    "anchor": "a" * 160,
                    "scope": "x",
                    "status": "current",
                    "superseded_by": None,
                    "updated_at": "2026-09-13T12:00:00Z",
                }
                for i in range(128)
            ],
        }
        payload_size = lambda value: len(json.dumps(value, ensure_ascii=False, indent=2).encode()) + 1
        remaining = memory.MAX_INDEX_BYTES - 10 - payload_size(index)
        for entry in index["entries"]:
            delta = min(499, remaining)
            entry["scope"] += "s" * delta
            remaining -= delta
        indexes = store / "indexes"
        indexes.mkdir(parents=True)
        # Match payload_size exactly on Windows too: text writes translate LF to CRLF.
        payload = (json.dumps(index, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        (indexes / f"{key}.json").write_bytes(payload)
        self.assertEqual(memory.MAX_INDEX_BYTES - 10, len(payload))
        preview = linker.link("memory", new, key, state_root=store)
        self.assertEqual("preview", preview["outcome"])
        self.assertFalse((store / "identity-links.json").exists())
        with self.assertRaisesRegex(RuntimeError, "exceeds"):
            linker.link("memory", new, key, state_root=store, apply=True, expected_key=preview["project_key"])
        self.assertFalse((store / "identity-links.json").exists())
        retry = linker.link("memory", new, key, state_root=store)
        self.assertEqual("preview", retry["outcome"])

    def test_old_omp_files_backup_rollback_interrupt_can_recover(self) -> None:
        home = self.base / "omp-legacy-files"
        home.mkdir()
        (home / "AGENTS.md").write_text("# Keep me\n", encoding="utf-8")
        plan = install_omp.build_plan(home, ROOT)
        install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        state_path = home / install_omp.STATE_NAME
        state = json.loads(state_path.read_text(encoding="utf-8"))
        backup = Path(state["last_backup"])
        metadata = json.loads((backup / "metadata.json").read_text(encoding="utf-8"))
        begin = "<!-- personal-harness:begin -->"
        end = "<!-- personal-harness:end -->"
        v1_block = f"{begin}\nv1-block\n{end}"
        stored = backup / "files" / "AGENTS.md"
        stored.parent.mkdir(parents=True, exist_ok=True)
        stored.write_text("# Keep me\n\n" + v1_block + "\n", encoding="utf-8")
        metadata["previous_state"] = {**state, "harness_version": "0.0.1"}
        metadata["snapshot"]["files"] = {"AGENTS.md": install_omp.ic._sha256(stored.read_bytes())}
        metadata["snapshot"]["blocks"] = {}
        # A backup written before the format marker and its sidecar existed.
        metadata.pop("backup_format", None)
        (backup / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (backup / "integrity.json").unlink(missing_ok=True)
        original_write = install_omp.ic._atomic_write

        def write(path: Path, data: bytes, **kwargs) -> None:
            original_write(path, data, **kwargs)
            if Path(path).name == "AGENTS.md":
                raise OSError("interrupted after agents")

        with mock.patch.object(install_omp.ic, "_atomic_write", write):
            with self.assertRaisesRegex(install_omp.InstallError, "Rollback failed"):
                install_omp.rollback(home)
        transaction = json.loads((home / install_omp.TRANSACTION_NAME).read_text(encoding="utf-8"))
        block_action = next(action for action in transaction["actions"] if action["kind"] == "block")
        desired = install_omp.ic._sha256(v1_block.replace("\r\n", "\n").encode("utf-8"))
        self.assertEqual(desired, block_action["desired"])
        self.assertIn("v1-block", (home / "AGENTS.md").read_text(encoding="utf-8"))
        install_omp.recover(home)
        self.assertFalse((home / install_omp.TRANSACTION_NAME).exists())
        agents = (home / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("v1-block", agents)
        self.assertIn("# Keep me", agents)
        self.assertEqual(1, agents.count(begin))

    def test_old_omp_created_agents_file_rolls_back_managed_block(self) -> None:
        home = self.base / "omp-legacy-created"
        home.mkdir()
        plan = install_omp.build_plan(home, ROOT)
        install_omp.apply_plan(home, plan["plan_id"], repo_root=ROOT)
        agents = home / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8") + "\n# user note\n", encoding="utf-8")
        state_path = home / install_omp.STATE_NAME
        backup = Path(json.loads(state_path.read_text(encoding="utf-8"))["last_backup"])
        metadata = json.loads((backup / "metadata.json").read_text(encoding="utf-8"))
        created = list(metadata["snapshot"].get("created", []))
        if "AGENTS.md" not in created:
            created.append("AGENTS.md")
        metadata["snapshot"] = {"directories": {}, "created": created}
        # A backup written before the format marker and its sidecar existed.
        metadata.pop("backup_format", None)
        (backup / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (backup / "integrity.json").unlink(missing_ok=True)
        install_omp.rollback(home)
        self.assertFalse((home / "skills" / "work-governance").exists())
        self.assertFalse((home / install_omp.STATE_NAME).exists())
        self.assertTrue(agents.exists())
        text = agents.read_text(encoding="utf-8")
        self.assertIn("# user note", text)
        self.assertNotIn("personal-harness:begin", text)
        self.assertNotIn("personal-harness:end", text)

    def test_follower_preserves_unmanaged_agents_and_binds_plan_to_home(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                first = self.base / f"{name}-a"
                second = self.base / f"{name}-b"
                first.mkdir()
                second.mkdir()
                plan_a = module.build_plan(first, ROOT)
                plan_b = module.build_plan(second, ROOT)
                self.assertNotEqual(plan_a["plan_id"], plan_b["plan_id"])
                module.apply_plan(first, plan_a["plan_id"], repo_root=ROOT)
                custom = first / "skills" / "work-governance" / "agents" / "custom.yaml"
                custom.parent.mkdir(parents=True)
                custom.write_text("keep: true\n", encoding="utf-8")
                later = module.build_plan(first, ROOT)
                self.assertTrue(all(action["status"] == "unchanged" for action in later["actions"]))
                state = json.loads((first / module.STATE_NAME).read_text(encoding="utf-8"))
                module._installed_matches_state(first, state, module._manifest())
                target = first / "skills" / "work-governance"
                source = self.base / f"{name}-effective-work-governance"
                shutil.copytree(target, source, ignore=shutil.ignore_patterns("agents"))
                module.ic._copy_directory_atomic(
                    source, target, ignored_names={"agents"}, preserve_names={"agents"}
                )
                self.assertEqual("keep: true\n", custom.read_text(encoding="utf-8"))
                self.assertFalse((target / "agents" / "openai.yaml").exists())
                module.rollback(first)
                self.assertTrue(custom.exists())
                self.assertEqual("keep: true\n", custom.read_text(encoding="utf-8"))

    def test_failed_unmanaged_putback_is_recovered(self) -> None:
        for module, name in ((install_omp, "omp-stash"), (install_agy, "agy-stash"), (install_pi, "pi-stash")):
            with self.subTest(installer=name):
                home = self.base / name
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                custom = home / "skills" / "work-governance" / "agents" / "custom.yaml"
                custom.parent.mkdir(parents=True)
                custom.write_text("keep-local\n", encoding="utf-8")
                real = module.ic.preserve_unmanaged_entries
                calls = {"n": 0}

                def wrapped(source: Path, dest: Path, names: set[str] | None, **kwargs) -> None:
                    calls["n"] += 1
                    if calls["n"] >= 2:
                        raise OSError("putback failed")
                    real(source, dest, names, **kwargs)

                with mock.patch.object(module.ic, "preserve_unmanaged_entries", wrapped):
                    with self.assertRaisesRegex(module.InstallError, "recover"):
                        module.rollback(home)
                self.assertFalse(custom.exists())
                self.assertTrue((home / module.TRANSACTION_NAME).exists())
                backup = Path(json.loads((home / module.STATE_NAME).read_text(encoding="utf-8"))["last_backup"])
                self.assertTrue(any(backup.joinpath("unmanaged").rglob("custom.yaml")))
                module.recover(home)
                self.assertTrue(custom.exists())
                self.assertEqual("keep-local\n", custom.read_text(encoding="utf-8"))
                self.assertFalse((home / module.TRANSACTION_NAME).exists())

    def test_unmanaged_putback_complete_compares_file_content(self) -> None:
        ic = install_omp.ic
        stash = self.base / "complete-stash"
        target = self.base / "complete-target"
        (stash / "agents").mkdir(parents=True)
        (target / "agents").mkdir(parents=True)
        (stash / "agents" / "custom.yaml").write_text("keep-local\n", encoding="utf-8")
        (target / "agents" / "custom.yaml").write_bytes(b"keep")
        self.assertFalse(ic.unmanaged_putback_complete(stash, target, {"agents"}))
        (target / "agents" / "custom.yaml").write_text("keep-local\n", encoding="utf-8")
        self.assertTrue(ic.unmanaged_putback_complete(stash, target, {"agents"}))

    def test_partial_unmanaged_putback_is_recovered(self) -> None:
        for module, name in ((install_omp, "omp-partial"), (install_agy, "agy-partial"),
                             (install_pi, "pi-partial")):
            with self.subTest(installer=name):
                home = self.base / name
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                custom = home / "skills" / "work-governance" / "agents" / "custom.yaml"
                custom.parent.mkdir(parents=True)
                custom.write_text("keep-local\n", encoding="utf-8")
                real_copytree = module.ic.shutil.copytree

                def wrapped_copytree(src: Path, dst: Path, *args, **kwargs):
                    dest = Path(dst)
                    if dest.name == "agents" and "unmanaged" not in dest.parts:
                        dest.mkdir(parents=True, exist_ok=True)
                        (dest / "custom.yaml").write_bytes(b"keep")
                        raise OSError("disk write failed")
                    return real_copytree(src, dst, *args, **kwargs)

                with mock.patch.object(module.ic.shutil, "copytree", wrapped_copytree):
                    with self.assertRaisesRegex(module.InstallError, "recover"):
                        module.rollback(home)
                self.assertTrue(custom.exists())
                self.assertEqual(b"keep", custom.read_bytes())
                self.assertTrue((home / module.TRANSACTION_NAME).exists())
                backup = Path(json.loads((home / module.STATE_NAME).read_text(encoding="utf-8"))["last_backup"])
                stash_copy = next(backup.joinpath("unmanaged").rglob("custom.yaml"))
                self.assertEqual("keep-local\n", stash_copy.read_text(encoding="utf-8"))
                module.recover(home)
                self.assertTrue(custom.exists())
                self.assertEqual("keep-local\n", custom.read_text(encoding="utf-8"))
                self.assertFalse((home / module.TRANSACTION_NAME).exists())
                self.assertFalse(any(backup.joinpath("unmanaged").rglob("custom.yaml")))

    def test_partial_unmanaged_putback_does_not_mask_managed_edits(self) -> None:
        for module, name in ((install_omp, "omp-partial-edit"), (install_agy, "agy-partial-edit"),
                             (install_pi, "pi-partial-edit")):
            with self.subTest(installer=name):
                home = self.base / name
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                custom = home / "skills" / "work-governance" / "agents" / "custom.yaml"
                custom.parent.mkdir(parents=True)
                custom.write_text("keep-local\n", encoding="utf-8")
                real_copytree = module.ic.shutil.copytree

                def wrapped_copytree(src: Path, dst: Path, *args, **kwargs):
                    dest = Path(dst)
                    if dest.name == "agents" and "unmanaged" not in dest.parts:
                        dest.mkdir(parents=True, exist_ok=True)
                        (dest / "custom.yaml").write_bytes(b"keep")
                        raise OSError("disk write failed")
                    return real_copytree(src, dst, *args, **kwargs)

                with mock.patch.object(module.ic.shutil, "copytree", wrapped_copytree):
                    with self.assertRaisesRegex(module.InstallError, "recover"):
                        module.rollback(home)
                (home / "skills" / "work-governance" / "SKILL.md").write_text("tampered\n", encoding="utf-8")
                with self.assertRaisesRegex(module.InstallError, "Managed content changed"):
                    module.recover(home)
                self.assertEqual(b"keep", custom.read_bytes())
                self.assertTrue((home / module.TRANSACTION_NAME).exists())
                backup = Path(json.loads((home / module.STATE_NAME).read_text(encoding="utf-8"))["last_backup"])
                self.assertTrue(any(backup.joinpath("unmanaged").rglob("custom.yaml")))

    def test_current_record_does_not_select_another_workspace(self) -> None:
        repo = self.base / "repo"
        repo.mkdir()
        sub = repo / "sub"
        sub.mkdir()
        subprocess.check_call(["git", "init", "-b", "main"], cwd=repo, stdout=subprocess.DEVNULL)
        state_root = self.base / "state"
        root_record = state.create_record(
            state_root, project=repo, goal="root work", scope="root", next_action="edit"
        )
        resolved = state.resolve_current(state_root, sub)
        self.assertEqual("none", resolved["outcome"])
        self.assertIsNone(state.current_record(state_root, sub))
        self.assertEqual(root_record["id"], state.current_record(state_root, repo)["id"])

    def test_update_without_revision_is_rejected(self) -> None:
        project = self.base / "rev-project"
        project.mkdir()
        subprocess.check_call(["git", "init", "-b", "main"], cwd=project, stdout=subprocess.DEVNULL)
        record = state.create_record(
            self.base / "state", project=project, goal="work", scope="scope", next_action="do"
        )
        state.update_record(
            self.base / "state",
            record["id"],
            next_action="newer",
            expected_revision=record["revision"],
        )
        with self.assertRaisesRegex(state.StateError, "expected_revision"):
            state.update_record(self.base / "state", record["id"], next_action="stale")
        loaded = state.load_record(self.base / "state", record["id"])
        self.assertEqual("newer", loaded["next_action"])

    def test_repo_index_does_not_hide_module_memory(self) -> None:
        old, new = self._linked_clone_pair()
        store = self.base / "shadow-memory"
        key = self._write_legacy_index(store, old / "sub", "Module guidance")
        found = memory.search_index(store, old / "sub", "Guidance")
        self.assertEqual("matches", found["outcome"])
        preview = memory.seed_index(store, old)
        root_candidate = next(item for item in preview["candidates"] if item["source"] == "AGENTS.md")
        self.assertFalse(root_candidate["already_indexed"])
        memory.register_entry(
            store,
            old,
            kind="current_contract",
            topic="Root contract",
            source="AGENTS.md",
            scope="root",
            keywords=["root"],
            now=self.now,
        )
        still = memory.search_index(store, old / "sub", "Guidance")
        self.assertEqual("matches", still["outcome"])
        self.assertTrue((store / "indexes" / f"{key}.json").exists())

    def test_git_environment_does_not_retarget_identity(self) -> None:
        first = self.base / "git-a"
        second = self.base / "git-b"
        for repo in (first, second):
            repo.mkdir()
            subprocess.check_call(["git", "init", "-b", "main"], cwd=repo, stdout=subprocess.DEVNULL)
        first_key = state.inspect_workspace(first).repo_key
        env = os.environ.copy()
        env["GIT_DIR"] = str(second / ".git")
        with mock.patch.dict(os.environ, env, clear=False):
            isolated = state.inspect_workspace(first)
        self.assertEqual(first_key, isolated.repo_key)
        fake = self.base / "broken-git"
        fake.mkdir()
        (fake / ".git").mkdir()
        with self.assertRaisesRegex(state.StateError, "could not be established"):
            state.inspect_workspace(fake)

    def test_same_id_keeps_valid_module_pointer(self) -> None:
        old, _new = self._linked_clone_pair()
        store = self.base / "same-id"
        key = self._write_legacy_index(store, old / "sub", "Module guidance")
        entry_id = json.loads((store / "indexes" / f"{key}.json").read_text(encoding="utf-8"))["entries"][0]["id"]
        memory.register_entry(
            store,
            old,
            kind="current_contract",
            topic="Root contract",
            source="AGENTS.md",
            scope="root",
            keywords=["root"],
            now=self.now,
        )
        repo_key = memory.inspect_workspace(old).repo_key
        repo_index = json.loads((store / "indexes" / f"{repo_key}.json").read_text(encoding="utf-8"))
        repo_index["entries"][0]["id"] = entry_id
        repo_index["entries"][0]["source"] = "missing.md"
        (store / "indexes" / f"{repo_key}.json").write_text(json.dumps(repo_index), encoding="utf-8")
        (old / "AGENTS.md").unlink()
        found = memory.search_index(store, old / "sub", "Guidance")
        self.assertEqual("matches", found["outcome"])
        self.assertEqual("AGENTS.md", found["results"][0]["source"])
        retired = memory.retire_entry(
            store, old / "sub", entry_id, status="historical", now=self.now
        )
        self.assertEqual("historical", retired["status"])

    def test_omp_retired_block_uses_backup_markers(self) -> None:
        for name, module in (("omp", install_omp), ("agy", install_agy), ("pi", install_pi)):
            with self.subTest(platform=name):
                home = self.base / f"{name}-retire"
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                original = json.loads((ROOT / f"harness/{name}-manifest.json").read_text(encoding="utf-8"))
                replacement = json.loads(json.dumps(original))
                replacement["managed_blocks"][0]["begin"] = "<!-- other-harness:begin -->"
                replacement["managed_blocks"][0]["end"] = "<!-- other-harness:end -->"
                alt = self.base / f"{name}-manifest-next.json"
                alt.write_text(json.dumps(replacement, indent=2) + "\n", encoding="utf-8")
                previous = module.MANIFEST_PATH
                module.MANIFEST_PATH = alt
                self.addCleanup(setattr, module, "MANIFEST_PATH", previous)
                later = module.build_plan(home, ROOT)
                retired = [
                    action
                    for action in later["actions"]
                    if action["kind"] == "block" and action["status"] == "remove"
                ]
                self.assertEqual(1, len(retired))
                self.assertEqual("<!-- personal-harness:end -->", retired[0].get("end"))
                module.apply_plan(home, later["plan_id"], repo_root=ROOT, allow_removals=True)
                agents = (home / "AGENTS.md").read_text(encoding="utf-8")
                self.assertNotIn("personal-harness:begin", agents)

    def make_directory_link(self, link: Path, outside: Path) -> None:
        if os.name == "nt":
            result = subprocess.run(
                ["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(outside)],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode:
                self.skipTest(f"Cannot create a junction: {result.stderr or result.stdout}")
            self.addCleanup(link.rmdir)
        else:
            link.symlink_to(outside, target_is_directory=True)

    def test_backup_rejects_nested_link_in_unmanaged_agents_before_live_writes(self) -> None:
        outside = self.base / "outside"
        outside.mkdir()
        marker = outside / "outside-marker.txt"
        marker.write_bytes(b"outside fixture")
        for module, name in ((install_omp, "omp"), (install_agy, "agy"), (install_pi, "pi")):
            with self.subTest(platform=name):
                home = self.base / name
                skill = home / "skills/work-governance"
                agents = skill / "agents/custom"
                agents.mkdir(parents=True)
                original = skill / "SKILL.md"
                original.write_bytes(b"existing skill")
                self.make_directory_link(agents / "linked", outside)
                plan = module.build_plan(home, ROOT)
                with self.assertRaisesRegex(module.InstallError, "reparse-point"):
                    module.apply_plan(home, plan["plan_id"], adopt_existing=True, repo_root=ROOT)
                self.assertFalse(any((home / module.ic.BACKUP_DIR_NAME).rglob(marker.name)))
                self.assertEqual(b"existing skill", original.read_bytes())
                self.assertFalse((home / module.TRANSACTION_NAME).exists())
                self.assertFalse((home / module.STATE_NAME).exists())
                self.assertFalse((home / "AGENTS.md").exists())

    def test_rollback_rejects_link_in_retained_skill_before_removing_new_skills(self) -> None:
        for module, name in ((install_omp, "omp"), (install_agy, "agy"), (install_pi, "pi")):
            with self.subTest(platform=name):
                home = self.base / name
                home.mkdir()
                previous = module._manifest()
                previous["harness_version"] = "0.11.0"
                old_targets = {"skills/pah-review": "skills/code-review", "skills/pah-pr": "skills/pr"}
                for item in previous["managed_directories"]:
                    item["target"] = old_targets.get(item["target"], item["target"])
                with mock.patch.object(module, "_manifest", return_value=previous):
                    plan = module.build_plan(home, ROOT)
                    module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                upgrade = module.build_plan(home, ROOT)
                module.apply_plan(home, upgrade["plan_id"], repo_root=ROOT, allow_removals=True)

                sources = [home / path for path in ("skills/pah-review/SKILL.md", "skills/pah-pr/SKILL.md",
                                                    "AGENTS.md", module.STATE_NAME)]
                before = {path: path.read_bytes() for path in sources}
                local = home / "skills/work-governance/agents/custom"
                local.mkdir(parents=True)
                link = local / "linked"
                self.make_directory_link(link, home / "skills/pah-pr")
                with mock.patch.object(module, "_write_transaction", wraps=module._write_transaction) as journal:
                    with self.assertRaisesRegex(module.InstallError, "reparse-point"):
                        module.rollback(home)
                    journal.assert_not_called()
                self.assertEqual(before, {path: path.read_bytes() for path in sources})
                self.assertTrue(link.samefile(home / "skills/pah-pr"))
                self.assertFalse((home / module.TRANSACTION_NAME).exists())

    def test_preserve_unmanaged_rejects_linked_agents(self) -> None:
        target = self.base / "skill"
        outside = self.base / "outside"
        dest = self.base / "dest"
        target.mkdir()
        outside.mkdir()
        dest.mkdir()
        (outside / "secret.txt").write_text("secret\n", encoding="utf-8")
        self.make_directory_link(target / "agents", outside)
        with self.assertRaisesRegex(install_omp.InstallError, "reparse-point"):
            install_omp.ic.preserve_unmanaged_entries(target, dest, {"agents"})
        self.assertFalse((dest / "agents").exists())


if __name__ == "__main__":
    unittest.main()
