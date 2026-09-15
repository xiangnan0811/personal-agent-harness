from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "src" / "codex" / "skills"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


adapter = load("round1_adapter", SKILLS / "project-adapter/scripts/project_adapter.py")
memory = load("round1_memory", SKILLS / "project-memory/scripts/project_memory.py")
state = load("round1_state", SKILLS / "work-governance/scripts/private_work_state.py")


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(root), *args], text=True, stderr=subprocess.STDOUT
    ).strip()


def init_repo(root: Path) -> None:
    root.mkdir(parents=True)
    git(root, "init", "-b", "main")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "config", "commit.gpgsign", "false")


class Round1IdentityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.now = datetime(2026, 9, 12, 12, 0, tzinfo=UTC)

    def test_subdirectory_and_root_keep_separate_adapter_profiles(self) -> None:
        repo = self.base / "repo"
        init_repo(repo)
        (repo / "AGENTS.md").write_text("root rules\n", encoding="utf-8")
        backend = repo / "backend"
        backend.mkdir()
        (backend / "AGENTS.md").write_text("backend rules\n", encoding="utf-8")
        (backend / "package.json").write_text(
            json.dumps({"scripts": {"test": "pytest"}}), encoding="utf-8"
        )
        git(repo, "add", ".")
        git(repo, "commit", "-m", "fixture")

        store = self.base / "adapters"
        root_profile = adapter.discover(store, repo, now=self.now)["profile"]
        backend_profile = adapter.discover(store, backend, now=self.now + timedelta(minutes=1))["profile"]

        self.assertEqual(root_profile["repo_key"], backend_profile["repo_key"])
        self.assertNotEqual(root_profile["project_key"], backend_profile["project_key"])
        self.assertEqual("", root_profile["workspace_rel"])
        self.assertEqual("backend", backend_profile["workspace_rel"])
        self.assertIn("AGENTS.md", root_profile["authority_sources"])
        self.assertIn("backend/AGENTS.md", backend_profile["authority_sources"])
        self.assertIn("backend/package.json", backend_profile["build_sources"])
        self.assertNotEqual(
            adapter.show(store, repo)["profile"]["project_key"],
            adapter.show(store, backend)["profile"]["project_key"],
        )

    def test_worktrees_share_memory_and_keep_separate_recovery(self) -> None:
        repo = self.base / "repo"
        init_repo(repo)
        (repo / "AGENTS.md").write_text("Current contract\n", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "fixture")
        worktree = repo / ".worktrees" / "feature"
        git(repo, "worktree", "add", str(worktree), "-b", "feature", "HEAD")

        memory_root = self.base / "memory"
        memory.register_entry(
            memory_root,
            repo,
            kind="current_contract",
            topic="API compatibility",
            source="AGENTS.md",
            scope="All public API changes",
            keywords=["api"],
            now=self.now,
        )
        found = memory.search_index(memory_root, worktree, "API compatibility")
        self.assertEqual("matches", found["outcome"])
        self.assertEqual(memory.project_key(repo), memory.project_key(worktree))

        state_root = self.base / "state"
        first = state.create_record(
            state_root, project=repo, goal="root change", scope="root", next_action="edit"
        )
        second = state.create_record(
            state_root,
            project=worktree,
            goal="feature change",
            scope="feature",
            next_action="edit",
        )
        self.assertEqual(first["repo_key"], second["repo_key"])
        self.assertNotEqual(first["workspace_key"], second["workspace_key"])
        self.assertEqual(first["id"], state.current_record(state_root, repo)["id"])
        self.assertEqual(second["id"], state.current_record(state_root, worktree)["id"])

    def test_current_record_is_ambiguous_until_goal_or_id(self) -> None:
        project = self.base / "project"
        project.mkdir()
        state_root = self.base / "state"
        first = state.create_record(
            state_root, project=project, goal="one", scope="a", next_action="do"
        )
        state.create_record(
            state_root, project=project, goal="two", scope="b", next_action="do"
        )
        resolved = state.resolve_current(state_root, project)
        self.assertEqual("ambiguous", resolved["outcome"])
        self.assertEqual(2, len(resolved["candidates"]))
        with self.assertRaisesRegex(state.StateError, "Multiple active"):
            state.current_record(state_root, project)
        self.assertEqual(first["id"], state.current_record(state_root, project, goal="one")["id"])
        self.assertEqual(
            first["id"],
            state.current_record(state_root, project, record_id=first["id"])["id"],
        )

    def test_revision_conflict_and_cancel(self) -> None:
        project = self.base / "project"
        project.mkdir()
        state_root = self.base / "state"
        record = state.create_record(
            state_root, project=project, goal="work", scope="scope", next_action="do"
        )
        self.assertEqual(1, record["revision"])
        with self.assertRaisesRegex(state.StateError, "revision conflict"):
            state.update_record(state_root, record["id"], next_action="other", expected_revision=99)
        updated = state.update_record(
            state_root, record["id"], next_action="other", expected_revision=1
        )
        self.assertEqual(2, updated["revision"])
        cancelled = state.cancel_record(state_root, record["id"], expected_revision=2)
        self.assertEqual("cancelled", cancelled["status"])
        with self.assertRaisesRegex(state.StateError, "immutable"):
            state.update_record(state_root, record["id"], next_action="nope", expected_revision=3)

    def test_schema_one_records_remain_readable(self) -> None:
        project = self.base / "project"
        project.mkdir()
        state_root = self.base / "state"
        records = state_root / "records"
        records.mkdir(parents=True)
        record_id = "20260912T120000Z-abcd1234"
        payload = {
            "schema_version": 1,
            "id": record_id,
            "project_key": state.inspect_workspace(project).legacy_cwd_key,
            "goal": "legacy",
            "scope": "old",
            "status": "active",
            "decision_refs": [],
            "next_action": "continue",
            "evidence": ["ok"],
            "blockers": [],
            "created_at": "2026-09-12T12:00:00Z",
            "updated_at": "2026-09-12T12:00:00Z",
            "completed_at": None,
        }
        (records / f"{record_id}.json").write_text(json.dumps(payload), encoding="utf-8")
        loaded = state.load_record(state_root, record_id)
        self.assertEqual(1, loaded["revision"])
        self.assertEqual(payload["project_key"], loaded["repo_key"])
        current = state.current_record(state_root, project)
        self.assertEqual(record_id, current["id"])

    def test_adapter_lock_uses_process_lock(self) -> None:
        source = (SKILLS / "project-adapter/scripts/project_adapter.py").read_text(encoding="utf-8")
        self.assertNotIn("LOCK_STALE", source)
        self.assertIn("process_lock", source)
        lock_source = (SKILLS / "work-governance/scripts/repo_identity.py").read_text(encoding="utf-8")
        self.assertIn("fcntl.flock", lock_source)
        self.assertNotIn("lock.unlink", lock_source)
        self.assertNotIn("LOCK_STALE_SECONDS", lock_source)

    def test_adapter_indexes_decision_files_and_rust_tests(self) -> None:
        repo = self.base / "repo"
        init_repo(repo)
        (repo / "AGENTS.md").write_text("rules\n", encoding="utf-8")
        decisions = repo / "docs" / "decisions"
        decisions.mkdir(parents=True)
        (decisions / "README.md").write_text("# Decisions\n", encoding="utf-8")
        (decisions / "0001-compat.md").write_text("# Compat\n", encoding="utf-8")
        (repo / "docs" / "contracts").mkdir(parents=True)
        (repo / "docs" / "contracts" / "api.md").write_text("# API\n", encoding="utf-8")
        (repo / "Cargo.toml").write_text("[package]\nname='x'\nversion='0.1.0'\n", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "fixture")
        profile = adapter.discover(self.base / "adapters", repo, now=self.now)["profile"]
        self.assertIn("docs/decisions/0001-compat.md", profile["authority_sources"])
        self.assertIn("docs/contracts/api.md", profile["authority_sources"])
        self.assertIn(["cargo", "test"], [command["argv"] for command in profile["commands"]])

    def test_seed_from_subdirectory_uses_repo_authority(self) -> None:
        repo = self.base / "repo"
        init_repo(repo)
        (repo / "AGENTS.md").write_text("# Root contract\n", encoding="utf-8")
        backend = repo / "backend"
        backend.mkdir()
        (backend / "pyproject.toml").write_text("[project]\nname='api'\n", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "fixture")
        preview = memory.seed_index(self.base / "memory", backend)
        sources = {item["source"] for item in preview["candidates"]}
        self.assertIn("AGENTS.md", sources)

    def test_platform_manifests_share_skill_sources(self) -> None:
        def sources(name: str) -> list[str]:
            manifest = json.loads((ROOT / "harness" / name).read_text(encoding="utf-8"))
            return sorted(item["source"] for item in manifest["managed_directories"])

        self.assertEqual(sources("manifest.json"), sources("grok-manifest.json"))
        self.assertEqual(sources("manifest.json"), sources("omp-manifest.json"))

    def test_helpers_resolve_from_skill_root_not_codex_home(self) -> None:
        for relative in (
            "project-memory/SKILL.md",
            "project-adapter/SKILL.md",
            "work-governance/references/private-state.md",
        ):
            text = (SKILLS / relative).read_text(encoding="utf-8")
            self.assertNotIn("$CODEX_HOME", text)
            self.assertIn("loaded skill root", text.lower())


if __name__ == "__main__":
    unittest.main()
