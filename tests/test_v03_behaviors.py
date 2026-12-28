from __future__ import annotations

import importlib.util
import subprocess
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    import sys

    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


private_state = load_module(
    "v03_private_work_state",
    ROOT / "src" / "codex" / "skills" / "work-governance" / "scripts" / "private_work_state.py",
)
project_memory = load_module(
    "v03_project_memory",
    ROOT / "src" / "codex" / "skills" / "project-memory" / "scripts" / "project_memory.py",
)
installer = load_module("v03_installer", ROOT / "scripts" / "install_codex.py")


class V03BehaviorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.project = self.base / "project"
        self.project.mkdir()
        subprocess.check_call(
            ["git", "init", "-b", "main", str(self.project)], stdout=subprocess.DEVNULL
        )
        self.now = datetime(2026, 9, 4, 4, 0, tzinfo=UTC)

    def test_cross_session_recovery_is_bounded_and_project_keyed(self) -> None:
        state_root = self.base / "state"
        record = private_state.create_record(
            state_root,
            project=self.project,
            goal="Continue migration",
            scope="Harness behavior",
            next_action="Run recovery checks",
            decision_refs=["decision:harness-v03"],
            evidence=["static contracts pass"],
            now=self.now,
        )

        recovered = private_state.current_record(state_root, self.project)

        self.assertEqual(record["id"], recovered["id"])
        self.assertTrue({"schema_version", "id", "project_key", "repo_key", "workspace_key",
                         "revision", "goal", "status"}.issubset(set(recovered)))
        self.assertNotIn("abandoned", recovered.get("status", ""))
        serialized = (state_root / "records" / f"{record['id']}.json").read_text(encoding="utf-8")
        self.assertNotIn(str(self.project), serialized)

    def test_upgrade_failure_restores_previous_managed_content(self) -> None:
        home = self.base / "codex"
        home.mkdir()
        (home / "AGENTS.md").write_text("# Existing\n", encoding="utf-8")
        plan = installer.build_plan(home, ROOT)

        original_write = installer._atomic_write
        calls = 0

        def fail_after_first(path: Path, data: bytes, **kwargs) -> None:
            nonlocal calls
            calls += 1
            if calls > 1:
                raise OSError("injected apply failure")
            original_write(path, data, **kwargs)

        with mock.patch.object(installer, "_atomic_write", side_effect=fail_after_first):
            with self.assertRaises(installer.InstallError):
                installer.apply_plan(home, plan["plan_id"], repo_root=ROOT)

        self.assertEqual("# Existing\n", (home / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertFalse((home / "skills" / "work-governance").exists())
        self.assertFalse((home / "install-state.json").exists())

    def test_memory_maintenance_reuses_entry_and_excludes_retired(self) -> None:
        state_root = self.base / "memory"
        source = self.project / "CONTRACT.md"
        source.write_text("Current contract\n", encoding="utf-8")
        first = project_memory.register_entry(
            state_root,
            self.project,
            kind="current_contract",
            topic="Recovery contract",
            source="CONTRACT.md",
            scope="Harness behavior",
            keywords=["recovery", "contract"],
            anchor="Current contract",
            now=self.now,
        )
        second = project_memory.register_entry(
            state_root,
            self.project,
            kind="current_contract",
            topic="Recovery contract",
            source="CONTRACT.md",
            scope="Updated harness behavior",
            keywords=["recovery", "contract", "bounded"],
            anchor="Current contract",
            now=self.now + timedelta(hours=1),
        )

        self.assertEqual(first["entry"]["id"], second["entry"]["id"])
        self.assertFalse(second["created"])
        self.assertEqual(1, second["entry_count"])
        project_memory.retire_entry(
            state_root,
            self.project,
            second["entry"]["id"],
            status="historical",
            now=self.now + timedelta(hours=2),
        )
        self.assertEqual("no_relevant_records", project_memory.search_index(state_root, self.project, "recovery")["outcome"])

    def test_completed_state_is_retained_until_targeted_prune(self) -> None:
        state_root = self.base / "state"
        record = private_state.create_record(
            state_root,
            project=self.project,
            goal="Finish verification",
            scope="Explicit cleanup",
            next_action="Complete",
            evidence=["tests pass"],
            now=self.now,
        )
        completed = private_state.complete_record(
            state_root,
            record["id"],
            expected_revision=record["revision"],
            now=self.now + timedelta(hours=1),
        )

        self.assertEqual("completed", completed["status"])
        self.assertEqual([], private_state.prune_completed(state_root))
        self.assertEqual(completed["revision"], private_state.load_record(state_root, record["id"])["revision"])
        self.assertEqual([record["id"]], private_state.prune_completed(
            state_root, record_id=record["id"], expected_revision=completed["revision"]
        ))
        self.assertIsNone(private_state.current_record(state_root, self.project))


if __name__ == "__main__":
    unittest.main()
