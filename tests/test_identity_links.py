from __future__ import annotations

import importlib.util
import json
import subprocess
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
            subprocess.check_call(
                ["git", "init", "-b", "main", str(project)], stdout=subprocess.DEVNULL
            )
            (project / "CONTRACT.md").write_text("Current contract")
        self.root = self.base / "store"

    def test_ignored_file_uses_nearest_worktree_even_before_creation(self):
        identity = state._repo_identity()
        nested = self.new / "nested"
        (self.new / ".gitignore").write_text("/nested/\n", encoding="utf-8")
        subprocess.check_call(["git", "init", "-q", "-b", "main", str(nested)])
        target = nested / "missing" / "record.json"
        with self.assertRaisesRegex(identity.IdentityError, "ignored"):
            identity.assert_ignored_file(target)
        (nested / ".gitignore").write_text("/missing/record.json\n", encoding="utf-8")
        identity.assert_ignored_file(target)
        self.assertFalse(target.parent.exists())
        with self.assertRaises(identity.IdentityError):
            identity.assert_ignored_untracked(target.parent)
        target.parent.mkdir()
        (target.parent / ".git").write_text("invalid", encoding="utf-8")
        with self.assertRaises(identity.IdentityError):
            identity.assert_ignored_file(target)

    def test_ignored_file_refuses_tracked_path_even_when_missing(self):
        identity = state._repo_identity()
        target = self.new / "record[1].json"
        (self.new / ".gitignore").write_text("/*.json\n", encoding="utf-8")
        target.write_text("{}", encoding="utf-8")
        subprocess.check_call(["git", "-C", str(self.new), "add", "-f", "--", target.name])
        target.unlink()
        with self.assertRaisesRegex(identity.IdentityError, "tracked"):
            identity.assert_ignored_file(target)
        identity.assert_ignored_file(self.new / "record1.json")

    def test_identity_link_refuses_negated_destination_or_temporary(self):
        root = self.new / "store"
        root.mkdir()
        destination = root / "identity-links.json"
        destination.write_bytes(b"{}\n")
        for name in ("identity-links.json", ".identity-*"):
            with self.subTest(name=name):
                (self.new / ".gitignore").write_text(f"/store/*\n!/store/{name}\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "ignored"):
                    links.add_link(root, "a" * 24, "b" * 24)
                self.assertEqual(b"{}\n", destination.read_bytes())
                self.assertEqual([destination], list(root.iterdir()))

    def test_negated_lock_is_not_created(self):
        identity = state._repo_identity()
        root = self.new / "store"
        (self.new / ".gitignore").write_text("/store/*\n!/store/.store.lock\n", encoding="utf-8")
        with self.assertRaisesRegex(state.StateError, "ignored"):
            with identity.process_lock(root, error_type=state.StateError):
                self.fail("An unignored lock must not be acquired")
        self.assertFalse((root / ".store.lock").exists())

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

    def test_work_state_preview_and_rejected_apply_preserve_every_byte(self):
        record = state.create_record(
            self.root, project=self.old, goal="finish", scope="test", next_action="verify"
        )
        extension = self.root / "extensions" / f"{record['id']}.json"
        stale = json.loads(extension.read_text(encoding="utf-8"))
        stale.pop("core_digest", None)
        stale["updated_at"] = "2000-01-01T00:00:00+00:00"
        stale["status"] = "blocked"
        extension.write_text(json.dumps(stale), encoding="utf-8")

        def snapshot():
            return {
                path.relative_to(self.root).as_posix(): path.read_bytes() if path.is_file() else None
                for path in self.root.rglob("*")
            }

        before = snapshot()
        previous = state.project_key(self.old)
        preview = linker.link("work-state", self.new, previous, state_root=self.root)
        self.assertEqual("preview", preview["outcome"])
        self.assertEqual(before, snapshot())
        with self.assertRaisesRegex(ValueError, "expected-key"):
            linker.link(
                "work-state", self.new, previous, state_root=self.root, apply=True,
                expected_key="0" * 24,
            )
        self.assertEqual(before, snapshot())

        result = linker.link(
            "work-state", self.new, previous, state_root=self.root, apply=True,
            expected_key=preview["project_key"],
        )
        self.assertFalse(result["records_moved"])
        after = snapshot()
        for path, content in before.items():
            self.assertEqual(content, after[path], path)
        self.assertEqual(
            {".store.lock", "identity-links.json"}, set(after) - set(before)
        )

    def test_rejected_work_state_merge_preserves_stale_records(self):
        source = state.create_record(
            self.root, project=self.old, goal="source", scope="test", next_action="verify"
        )
        state.create_record(
            self.root, project=self.new, goal="destination", scope="test", next_action="verify"
        )
        core = self.root / "records" / f"{source['id']}.json"
        old_helper = json.loads(core.read_text(encoding="utf-8"))
        old_helper["next_action"] = "old helper changed this"
        old_helper["updated_at"] = "2026-10-01T00:00:00Z"
        core.write_text(json.dumps(old_helper), encoding="utf-8")
        before = {
            path.relative_to(self.root).as_posix(): path.read_bytes() if path.is_file() else None
            for path in self.root.rglob("*")
        }
        with self.assertRaisesRegex(ValueError, "Destination"):
            linker.link(
                "work-state", self.new, state.project_key(self.old), state_root=self.root,
                apply=True, expected_key=state.project_key(self.new),
            )
        after = {
            path.relative_to(self.root).as_posix(): path.read_bytes() if path.is_file() else None
            for path in self.root.rglob("*")
        }
        self.assertEqual(before, after)

    def test_work_state_link_uses_project_local_default_only(self):
        (self.new / ".gitignore").write_text("/.tmp/handoffs/\n", encoding="utf-8")
        root = state.default_state_root(self.new)
        self.assertEqual(self.new / ".tmp" / "handoffs", root)
        record = state.create_record(
            root, project=self.old, goal="relocated", scope="test", next_action="verify"
        )
        preview = linker.link("work-state", self.new, state.project_key(self.old))
        linker.link(
            "work-state", self.new, state.project_key(self.old), apply=True,
            expected_key=preview["project_key"],
        )
        self.assertEqual(record["id"], state.current_record(root, self.new, record_id=record["id"])["id"])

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


class ChainedMoveTests(unittest.TestCase):
    """Auto-discovery (no record id) after a repository moves old -> mid -> new."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.old, self.mid, self.new = (self.base / name for name in ("old", "mid", "new"))
        for project in (self.old, self.mid, self.new):
            project.mkdir()
            self.git(project, "init", "-b", "main")
            (project / "sub").mkdir()
        (self.new / "CONTRACT.md").write_text("Current contract")
        self.git(self.new, "add", ".")
        self.git(self.new, "commit", "-m", "fixture")
        self.root = self.base / "store"
        self.root.mkdir()

    @staticmethod
    def git(project, *args):
        subprocess.check_call(
            ["git", "-C", str(project), "-c", "user.name=Fixture",
             "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", *args],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    def create(self, project, goal):
        return state.create_record(self.root, project=project, goal=goal, scope="test", next_action="verify")

    def move(self, source, destination):
        linker.link("work-state", destination, state.project_key(source), state_root=self.root,
                    apply=True, expected_key=state.project_key(destination))

    def complete(self, record):
        state.complete_record(self.root, record["id"], evidence=["done"],
                              expected_revision=record["revision"])

    def test_record_from_the_intermediate_location_is_discovered(self):
        r1 = self.create(self.old, "first location")
        self.move(self.old, self.mid)
        r2 = self.create(self.mid, "second location")
        self.move(self.mid, self.new)

        resolved = state.resolve_current(self.root, self.new)
        self.assertEqual("ambiguous", resolved["outcome"])
        self.assertEqual({r1["id"], r2["id"]}, {item["id"] for item in resolved["candidates"]})

        self.complete(r1)
        resolved = state.resolve_current(self.root, self.new)
        self.assertEqual("current", resolved["outcome"])
        self.assertEqual(r2["id"], resolved["record"]["id"])
        self.assertFalse(resolved["workspace_match"])

    def test_intermediate_subdirectory_maps_to_the_same_subdirectory(self):
        # A link needs a record under the previous identity; finished history suffices.
        self.complete(self.create(self.old, "first location"))
        self.move(self.old, self.mid)
        record = self.create(self.mid / "sub", "module work")
        self.move(self.mid, self.new)

        resolved = state.resolve_current(self.root, self.new / "sub")
        self.assertEqual("current", resolved["outcome"])
        self.assertEqual(record["id"], resolved["record"]["id"])
        self.assertFalse(resolved["workspace_match"])
        self.assertEqual("none", state.resolve_current(self.root, self.new)["outcome"])

    def test_record_of_the_current_checkout_stays_out_of_a_sibling_worktree(self):
        worktree = self.base / "new-feature"
        self.git(self.new, "worktree", "add", str(worktree), "-b", "feature", "HEAD")
        r1 = self.create(self.old, "first location")
        self.move(self.old, self.mid)
        r2 = self.create(self.mid, "second location")
        self.move(self.mid, self.new)
        self.complete(r1)
        self.complete(r2)
        r3 = self.create(self.new, "current location")

        at_new = state.resolve_current(self.root, self.new)
        self.assertEqual(r3["id"], at_new["record"]["id"])
        self.assertTrue(at_new["workspace_match"])
        # r3 resolves to the same oldest key, but it was recorded by the primary
        # checkout under this repository's current key, not by a previous location.
        self.assertEqual("none", state.resolve_current(self.root, worktree)["outcome"])


if __name__ == "__main__":
    unittest.main()
