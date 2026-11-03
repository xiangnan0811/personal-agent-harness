from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock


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
linker = load("round1_linker", SKILLS / "work-governance/scripts/link_identity.py")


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
        init_repo(project)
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

    def test_named_record_from_a_sibling_worktree_is_flagged_not_denied(self) -> None:
        repo = self.base / "repo"
        init_repo(repo)
        (repo / "AGENTS.md").write_text("rules\n", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "fixture")
        worktree = repo / ".worktrees" / "feature"
        git(repo, "worktree", "add", str(worktree), "-b", "feature", "HEAD")
        state_root = self.base / "state"

        feature = state.create_record(
            state_root, project=worktree, goal="feature change", scope="feature", next_action="edit"
        )
        resolved = state.resolve_current(state_root, repo, record_id=feature["id"])

        # A sibling worktree is a continuation of the same repository, but the
        # caller must not assume this workspace's paths or change set.
        self.assertEqual("current", resolved["outcome"])
        self.assertFalse(resolved["workspace_match"])
        self.assertEqual(feature["id"], resolved["record"]["id"])

    def test_named_record_from_an_independent_clone_is_other_project(self) -> None:
        origin = self.base / "origin"
        init_repo(origin)
        (origin / "AGENTS.md").write_text("rules\n", encoding="utf-8")
        git(origin, "add", ".")
        git(origin, "commit", "-m", "fixture")
        clone = self.base / "clone"
        subprocess.check_output(
            ["git", "clone", str(origin), str(clone)], text=True, stderr=subprocess.STDOUT
        )
        state_root = self.base / "state"
        head = git(origin, "rev-parse", "HEAD")[:12]
        record = state.create_record(
            state_root,
            project=origin,
            goal="origin work",
            scope="origin",
            next_action="edit",
            evidence=[f"baseline:head={head}"],
        )

        resolved = state.resolve_current(state_root, clone, record_id=record["id"])

        self.assertEqual("other_project", resolved["outcome"])
        self.assertIsNone(resolved["record"])
        # An identical HEAD is not a reason to resume another checkout's work.
        self.assertTrue(resolved["head_matches"])
        self.assertIsNone(state.current_record(state_root, clone, record_id=record["id"]))

    def test_head_matches_proves_only_head_equality(self) -> None:
        repo = self.base / "repo"
        init_repo(repo)
        tracked = repo / "tracked.txt"
        tracked.write_text("committed\n", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "fixture")
        state_root = self.base / "state"
        head = git(repo, "rev-parse", "HEAD")[:12]
        record = state.create_record(
            state_root,
            project=repo,
            goal="dirty tree",
            scope="dirty",
            next_action="edit",
            evidence=[f"baseline:head={head}"],
        )

        self.assertTrue(
            state.resolve_current(state_root, repo, record_id=record["id"])["head_matches"]
        )

        tracked.write_text("modified after the baseline\n", encoding="utf-8")
        self.assertNotEqual("", git(repo, "status", "--porcelain"))
        # HEAD still matches on a dirty tree, so the field must not be read as
        # "the recorded baseline still applies".
        self.assertTrue(
            state.resolve_current(state_root, repo, record_id=record["id"])["head_matches"]
        )

        bare = state.create_record(
            state_root, project=repo, goal="no baseline", scope="no-baseline", next_action="edit"
        )
        self.assertTrue(
            state.resolve_current(state_root, repo, record_id=bare["id"])["head_matches"]
        )

        # Unit coverage: explicitly isolate non-Git discovery and probes because
        # a plain source-scratch directory otherwise belongs to the source repo.
        plain = self.base / "plain"
        plain.mkdir()
        identity = state._repo_identity()
        git_toplevel, git_text = identity.git_toplevel, identity.git_text
        with mock.patch.object(
            identity, "git_toplevel", side_effect=lambda path: None if path == plain else git_toplevel(path)
        ), mock.patch.object(
            identity, "git_text", side_effect=lambda path, *args: None if path == plain else git_text(path, *args)
        ):
            plain_record = state.create_record(
                state_root, project=plain, goal="no baseline at all", scope="plain", next_action="edit"
            )
            self.assertIsNone(
                state.resolve_current(state_root, plain, record_id=plain_record["id"])["head_matches"]
            )

    def test_schema_one_record_is_current_by_id_in_its_own_checkout(self) -> None:
        repo = self.base / "repo"
        init_repo(repo)
        (repo / "AGENTS.md").write_text("rules\n", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "fixture")
        state_root = self.base / "state"
        record_id = "20260912T120000Z-abcd1234"
        records = state_root / "records"
        records.mkdir(parents=True)
        (records / f"{record_id}.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "id": record_id,
                    "project_key": state.inspect_workspace(repo).legacy_cwd_key,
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
            ),
            encoding="utf-8",
        )

        self.assertEqual("current", state.resolve_current(state_root, repo)["outcome"])

        # An explicit id must agree with auto-discovery about the same checkout.
        # A legacy record's project key is a path hash, not a repository key.
        resolved = state.resolve_current(state_root, repo, record_id=record_id)
        self.assertEqual("current", resolved["outcome"])
        self.assertEqual(record_id, resolved["record"]["id"])
        self.assertTrue(resolved["workspace_match"])

        # A legacy record from another directory is still another project.
        other = self.base / "other"
        init_repo(other)
        self.assertEqual(
            "other_project",
            state.resolve_current(state_root, other, record_id=record_id)["outcome"],
        )

        # The same checkout's subdirectory is a continuation, not this workspace:
        # a legacy path key still distinguishes the directory that recorded it.
        subdirectory = repo / "sub"
        subdirectory.mkdir()
        at_subdirectory = state.resolve_current(state_root, subdirectory, record_id=record_id)
        self.assertEqual("current", at_subdirectory["outcome"])
        self.assertFalse(at_subdirectory["workspace_match"])

    def test_repository_link_does_not_claim_the_source_worktree(self) -> None:
        origin = self.base / "origin"
        init_repo(origin)
        (origin / "AGENTS.md").write_text("rules\n", encoding="utf-8")
        git(origin, "add", ".")
        git(origin, "commit", "-m", "fixture")
        origin_worktree = origin / ".worktrees" / "feature"
        git(origin, "worktree", "add", str(origin_worktree), "-b", "feature", "HEAD")
        clone = self.base / "clone"
        subprocess.check_output(
            ["git", "clone", str(origin), str(clone)], text=True, stderr=subprocess.STDOUT
        )
        state_root = self.base / "state"
        state_root.mkdir()

        record = state.create_record(
            state_root,
            project=origin_worktree,
            goal="feature work",
            scope="feature",
            next_action="edit",
        )
        # Associate the clone with the origin's records, as a relocation would.
        linker.link(
            "work-state",
            clone,
            state.project_key(origin),
            state_root=state_root,
            apply=True,
            expected_key=state.project_key(clone),
        )

        resolved = state.resolve_current(state_root, clone, record_id=record["id"])
        self.assertEqual("current", resolved["outcome"])
        # A repository-level association does not say which checkout recorded
        # the work, so it cannot claim the clone's workspace.
        self.assertFalse(resolved["workspace_match"])
        # The auto-discovery path must not claim it either.
        auto = state.resolve_current(state_root, clone)
        self.assertEqual("current", auto["outcome"])
        self.assertFalse(auto["workspace_match"])

    def test_linked_repository_keeps_worktrees_as_separate_workspaces(self) -> None:
        origin = self.base / "origin"
        init_repo(origin)
        (origin / "AGENTS.md").write_text("rules\n", encoding="utf-8")
        git(origin, "add", ".")
        git(origin, "commit", "-m", "fixture")
        clone = self.base / "clone"
        subprocess.check_output(
            ["git", "clone", str(origin), str(clone)], text=True, stderr=subprocess.STDOUT
        )
        worktree = clone / ".worktrees" / "feature"
        git(clone, "worktree", "add", str(worktree), "-b", "feature", "HEAD")
        state_root = self.base / "state"
        state_root.mkdir()

        # Associate the clone with the origin's records, as a relocation would.
        state.create_record(
            state_root, project=origin, goal="origin work", scope="origin", next_action="edit"
        )
        linker.link(
            "work-state",
            clone,
            state.project_key(origin),
            state_root=state_root,
            apply=True,
            expected_key=state.project_key(clone),
        )
        record = state.create_record(
            state_root, project=clone, goal="clone work", scope="clone", next_action="edit"
        )

        at_clone = state.resolve_current(state_root, clone, record_id=record["id"])
        self.assertEqual("current", at_clone["outcome"])
        self.assertTrue(at_clone["workspace_match"])

        # The linked repository is shared, but a worktree of that same checkout
        # is still a different workspace.
        at_worktree = state.resolve_current(state_root, worktree, record_id=record["id"])
        self.assertEqual("current", at_worktree["outcome"])
        self.assertFalse(at_worktree["workspace_match"])

    def test_revision_conflict_and_cancel(self) -> None:
        project = self.base / "project"
        init_repo(project)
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
        init_repo(project)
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
        self.assertEqual(sources("manifest.json"), sources("agy-manifest.json"))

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
