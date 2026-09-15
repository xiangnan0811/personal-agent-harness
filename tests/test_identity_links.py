from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "src/codex/skills"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


linker = load("linker", SKILLS / "work-governance/scripts/link_identity.py")
links = load("links", SKILLS / "work-governance/scripts/identity_links.py")
memory = load("memory", SKILLS / "project-memory/scripts/project_memory.py")
state = load("state", SKILLS / "work-governance/scripts/private_work_state.py")
adapter = load("adapter", SKILLS / "project-adapter/scripts/project_adapter.py")


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.old, self.new = self.base / "old", self.base / "new"
        self.old.mkdir()
        self.new.mkdir()
        for project in (self.old, self.new):
            (project / "CONTRACT.md").write_text("Current contract")
        self.root = self.base / "store"

    def test_memory_move_links_without_copying_records(self):
        entry = memory.register_entry(self.root, self.old, kind="current_contract", topic="contract",
                                      source="CONTRACT.md", scope="shared")
        previous = memory.project_key(self.old)
        preview = linker.link("memory", self.new, previous, state_root=self.root)
        self.assertFalse((self.root / "identity-links.json").exists())
        linker.link("memory", self.new, previous, state_root=self.root, apply=True,
                    expected_key=preview["project_key"])
        self.assertEqual("matches", memory.search_index(self.root, self.new, "contract")["outcome"])
        stored = json.loads((self.root / "indexes" / f"{previous}.json").read_text(encoding="utf-8"))
        self.assertEqual("repo", stored["entries"][0].get("source_base", "repo"))
        self.assertFalse((self.root / "indexes" / f"{preview['project_key']}.json").exists())
        memory.retire_entry(self.root, self.new, entry["entry"]["id"], status="historical")
        self.assertEqual("historical", memory.list_entries(self.root, self.old, include_inactive=True)["entries"][0]["status"])

    def test_work_state_move_preserves_record_identity(self):
        self.root.mkdir()
        record = state.create_record(self.root, project=self.old, goal="finish", scope="test", next_action="verify")
        previous = state.project_key(self.old)
        linker.link("work-state", self.new, previous, state_root=self.root, apply=True,
                    expected_key=state.project_key(self.new))
        self.assertEqual(record["id"], state.current_record(self.root, self.new)["id"])

    def test_work_state_move_governs_a_named_record(self):
        self.root.mkdir()
        record = state.create_record(self.root, project=self.old, goal="finish", scope="test", next_action="verify")

        # A known id does not make another project's record resumable here.
        self.assertEqual(
            "other_project",
            state.resolve_current(self.root, self.new, record_id=record["id"])["outcome"],
        )

        linker.link("work-state", self.new, state.project_key(self.old), state_root=self.root, apply=True,
                    expected_key=state.project_key(self.new))

        resolved = state.resolve_current(self.root, self.new, record_id=record["id"])
        self.assertEqual("current", resolved["outcome"])
        # The association makes the record resumable, but it does not prove that
        # this checkout is the workspace that recorded it.
        self.assertFalse(resolved["workspace_match"])
        self.assertEqual(record["id"], state.current_record(self.root, self.new, record_id=record["id"])["id"])

    def test_adapter_move_keeps_existing_profile(self):
        created = adapter.discover(self.root, self.old)["profile"]
        preview = linker.link("adapter", self.new, created["project_key"], state_root=self.root)
        linker.link("adapter", self.new, created["project_key"], state_root=self.root,
                    apply=True, expected_key=preview["project_key"])
        self.assertEqual(created["project_key"], adapter.show(self.root, self.new)["profile"]["project_key"])
        self.assertEqual("updated", adapter.discover(self.root, self.new)["outcome"])

    def test_occupied_destination_and_invalid_keys_are_refused(self):
        for project in (self.old, self.new):
            memory.register_entry(self.root, project, kind="current_contract", topic="contract",
                                  source="CONTRACT.md", scope="shared")
        with self.assertRaisesRegex(ValueError, "Destination"):
            linker.link("memory", self.new, memory.project_key(self.old), state_root=self.root)
        with self.assertRaisesRegex(ValueError, "Invalid previous"):
            linker.link("memory", self.new, "../outside", state_root=self.root)

    def test_bad_expected_key_and_missing_source_do_not_write(self):
        memory.register_entry(self.root, self.old, kind="current_contract", topic="contract",
                              source="CONTRACT.md", scope="shared")
        with self.assertRaisesRegex(ValueError, "expected-key"):
            linker.link("memory", self.new, memory.project_key(self.old), state_root=self.root,
                        apply=True, expected_key="a" * 24)
        (self.new / "CONTRACT.md").unlink()
        with self.assertRaises(RuntimeError):
            linker.link("memory", self.new, memory.project_key(self.old), state_root=self.root)
        self.assertFalse((self.root / "identity-links.json").exists())

    def test_remote_addition_reuses_root_profile_without_writing(self):
        def git_text(project, *args):
            if args[:2] == ("rev-parse", "--git-common-dir"):
                return str(self.old / ".git-common")
            if args[0] == "config":
                return None
            if args[0] == "rev-list":
                return "abcd1234"
            return None

        def git_text_with_remote(project, *args):
            if args[0] == "config":
                return "https://example.invalid/team/repo"
            return git_text(project, *args)

        with patch.object(adapter, "_git_text", side_effect=git_text):
            created = adapter.discover(self.root, self.old)["profile"]
        before = list(self.root.rglob("*.json"))
        with patch.object(adapter, "_git_text", side_effect=git_text_with_remote):
            self.assertEqual(created["project_key"], adapter.show(self.root, self.old)["profile"]["project_key"])
            self.assertEqual(before, list(self.root.rglob("*.json")))

    def test_alias_cycles_and_corruption_fail_closed(self):
        self.root.mkdir()
        (self.root / "identity-links.json").write_text(json.dumps({"a" * 24: "b" * 24, "b" * 24: "a" * 24}))
        with self.assertRaisesRegex(ValueError, "cycles"):
            links.read_links(self.root)
        (self.root / "identity-links.json").write_text("broken")
        with self.assertRaises(memory.MemoryIndexError):
            memory.search_index(self.root, self.new, "contract")


if __name__ == "__main__":
    unittest.main()
