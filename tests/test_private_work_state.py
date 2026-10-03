from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "src" / "codex" / "skills" / "work-governance" / "scripts" / "private_work_state.py"
SPEC = importlib.util.spec_from_file_location("private_work_state", HELPER)
assert SPEC and SPEC.loader
private_work_state = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = private_work_state
SPEC.loader.exec_module(private_work_state)


class PrivateWorkStateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "codex-private-state"
        self.project = self.base / "project"
        self.project.mkdir()
        self.now = datetime(2026, 9, 3, 12, 0, tzinfo=UTC)

    def create(self, **overrides: object) -> dict[str, object]:
        values: dict[str, object] = {
            "project": self.project,
            "goal": "Verify the migration",
            "scope": "Only the private state helper",
            "next_action": "Run focused tests",
            "decision_refs": ["decision:private-state-v1"],
            "evidence": ["static contracts pass"],
            "blockers": [],
            "now": self.now,
        }
        values.update(overrides)
        return private_work_state.create_record(self.root, **values)

    def published_store_bytes(self) -> int:
        return sum(
            item.stat().st_size
            for folder in ("records", "extensions")
            for item in (self.root / folder).glob("*.json")
        )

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

    def test_process_lock_rejects_a_second_writer_but_not_a_reader(self) -> None:
        self.create()
        with private_work_state.state_lock(self.root):
            writer = subprocess.run(
                [sys.executable, "-B", str(HELPER), "prune", "--state-root", str(self.root)],
                capture_output=True,
                text=True,
                check=False,
            )
            reader = subprocess.run(
                [sys.executable, "-B", str(HELPER), "list", "--state-root", str(self.root)],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(2, writer.returncode)
        self.assertIn("busy", writer.stderr.lower())
        # Read commands never take the write lock, so a writer does not block them.
        self.assertEqual(0, reader.returncode)

    def test_read_commands_do_not_create_the_store(self) -> None:
        missing = self.base / "absent-state"

        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, private_work_state.main(["list", "--state-root", str(missing)]))

        self.assertFalse(missing.exists())

    def test_malformed_record_types_return_controlled_errors_without_writes(self) -> None:
        record = self.create()
        path = private_work_state._record_path(self.root, record["id"])
        core = json.loads(path.read_text(encoding="utf-8"))
        extension = private_work_state._extension_path(self.root, record["id"])
        extra = json.loads(extension.read_text(encoding="utf-8"))
        for field, invalid in (("status", []), ("status", {}), ("cancelled_at", [])):
            with self.subTest(field=field, invalid=invalid):
                damaged = {**core, field: invalid}
                path.write_text(json.dumps(damaged), encoding="utf-8")
                # Bind the pair so validation is tested independently of legacy reconciliation.
                extension.write_text(
                    json.dumps({**extra, field: invalid,
                                "core_digest": private_work_state._core_digest(damaged)}),
                    encoding="utf-8",
                )
                before = (path.read_bytes(), extension.read_bytes())
                output, error = io.StringIO(), io.StringIO()
                with redirect_stdout(output), redirect_stderr(error):
                    code = private_work_state.main(
                        ["show", record["id"], "--state-root", str(self.root)]
                    )
                self.assertEqual(2, code)
                self.assertEqual("", output.getvalue())
                self.assertTrue(error.getvalue().startswith("ERROR:"))
                self.assertNotIn("Traceback", error.getvalue())
                self.assertEqual(before, (path.read_bytes(), extension.read_bytes()))

    def test_malformed_record_shapes_fail_closed_without_writes(self) -> None:
        record = self.create()
        core = private_work_state._record_path(self.root, record["id"])
        extension = private_work_state._extension_path(self.root, record["id"])
        original = (core.read_bytes(), extension.read_bytes())
        commands = (
            ["show", record["id"]],
            ["current", "--project", str(self.project)],
            ["list"],
        )
        for path in (core, extension):
            for invalid in (None, [], 42, "broken"):
                with self.subTest(path=path.name, folder=path.parent.name, invalid=invalid):
                    core.write_bytes(original[0])
                    extension.write_bytes(original[1])
                    path.write_text(json.dumps(invalid), encoding="utf-8")
                    before = (core.read_bytes(), extension.read_bytes())
                    for command in commands:
                        output, error = io.StringIO(), io.StringIO()
                        with redirect_stdout(output), redirect_stderr(error):
                            code = private_work_state.main(
                                [*command, "--state-root", str(self.root)]
                            )
                        self.assertEqual(2, code)
                        self.assertEqual("", output.getvalue())
                        self.assertTrue(error.getvalue().startswith("ERROR:"))
                        self.assertNotIn("Traceback", error.getvalue())
                        self.assertEqual(before, (core.read_bytes(), extension.read_bytes()))

    def test_stable_old_helper_update_with_digest_is_read_without_writing(self) -> None:
        record = self.create()
        path = private_work_state._record_path(self.root, record["id"])
        core = json.loads(path.read_text(encoding="utf-8"))
        core["next_action"] = "Continue the old helper's update"
        core["updated_at"] = private_work_state.format_time(self.now + timedelta(minutes=5))
        path.write_text(json.dumps(core), encoding="utf-8")
        extension = private_work_state._extension_path(self.root, record["id"])
        before = (path.read_bytes(), extension.read_bytes())
        output = io.StringIO()
        with mock.patch.object(
            private_work_state, "_read_record_files", wraps=private_work_state._read_record_files
        ) as reader, redirect_stdout(output):
            code = private_work_state.main(["show", record["id"], "--state-root", str(self.root)])
        loaded = json.loads(output.getvalue())["result"]
        self.assertEqual(0, code)
        self.assertEqual(2, reader.call_count)
        self.assertEqual(core["next_action"], loaded["next_action"])
        self.assertGreater(loaded["revision"], record["revision"])
        self.assertEqual(before, (path.read_bytes(), extension.read_bytes()))

    def test_read_reports_an_unfinished_write_instead_of_repairing_it(self) -> None:
        record = self.create()
        staged = dict(record)
        staged["next_action"] = "new"
        staged["revision"] = record["revision"] + 1
        staging = private_work_state._staging_dir(self.root)
        staging.mkdir(parents=True, exist_ok=True)
        (staging / f"{record['id']}.core").write_text(
            json.dumps(private_work_state._schema1_projection(staged)), encoding="utf-8"
        )
        (staging / f"{record['id']}.commit").write_text("{}", encoding="utf-8")

        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code = private_work_state.main(["list", "--state-root", str(self.root)])

        self.assertEqual(2, code)
        stored = json.loads((self.root / "records" / f"{record['id']}.json").read_text(encoding="utf-8"))
        self.assertEqual(record["next_action"], stored["next_action"])
        self.assertTrue((staging / f"{record['id']}.commit").exists())

        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, private_work_state.main(["prune", "--state-root", str(self.root)]))
        recovered = json.loads((self.root / "records" / f"{record['id']}.json").read_text(encoding="utf-8"))
        self.assertEqual("new", recovered["next_action"])

    def test_reads_do_not_repair_a_stale_legacy_extension(self) -> None:
        record = self.create()
        extension = self.root / "extensions" / f"{record['id']}.json"
        stale = json.loads(extension.read_text(encoding="utf-8"))
        # An extension written before the core digest existed binds only by timestamp.
        stale.pop("core_digest", None)
        stale["updated_at"] = "2000-01-01T00:00:00+00:00"
        stale["status"] = "blocked"
        extension.write_text(json.dumps(stale), encoding="utf-8")
        before = extension.read_bytes()

        with redirect_stdout(io.StringIO()):
            self.assertEqual(
                0,
                private_work_state.main(["show", record["id"], "--state-root", str(self.root)]),
            )
        self.assertEqual(before, extension.read_bytes())

        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, private_work_state.main(["prune", "--state-root", str(self.root)]))
        self.assertNotEqual(before, extension.read_bytes())

        # The repaired extension binds the core as it exists, so it is not
        # repaired again on every later read.
        repaired = extension.read_bytes()
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, private_work_state.main(["prune", "--state-root", str(self.root)]))
        self.assertEqual(repaired, extension.read_bytes())

    def test_writer_paused_between_replacements_is_not_a_legacy_record(self) -> None:
        record = self.create()
        core_path = self.root / "records" / f"{record['id']}.json"
        old_core = core_path.read_bytes()
        completed = private_work_state.complete_record(
            self.root,
            record["id"],
            evidence=["all checks passed"],
            expected_revision=record["revision"],
            now=self.now + timedelta(minutes=5),
        )
        # The writer replaced the extension but not yet the core, and its commit
        # marker is still present, so the mixed pair is stable on disk.
        core_path.write_bytes(old_core)
        staging = private_work_state._staging_dir(self.root)
        staging.mkdir(parents=True, exist_ok=True)
        (staging / f"{record['id']}.commit").write_text("1", encoding="utf-8")

        # A data-only check sees a stable mismatch, which is exactly why the
        # commit marker and the core digest have to decide.
        mixed = json.loads(core_path.read_text(encoding="utf-8"))
        extra = json.loads(
            (self.root / "extensions" / f"{record['id']}.json").read_text(encoding="utf-8")
        )
        _, legacy_looking = private_work_state._reconcile_snapshot(dict(mixed), dict(extra))
        self.assertTrue(legacy_looking)

        with self.assertRaisesRegex(private_work_state.StateError, "unfinished write"):
            private_work_state.load_record(self.root, record["id"], persist=False)
        self.assertEqual(old_core, core_path.read_bytes())
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(
                2,
                private_work_state.main(["show", record["id"], "--state-root", str(self.root)]),
            )
        self.assertEqual(old_core, core_path.read_bytes())

        # Once the writer finishes, the committed state is what a read returns.
        core_path.write_bytes(
            json.dumps(
                private_work_state._schema1_projection(completed), ensure_ascii=False
            ).encode("utf-8")
        )
        (staging / f"{record['id']}.commit").unlink()
        loaded = private_work_state.load_record(self.root, record["id"], persist=False)
        self.assertEqual("completed", loaded["status"])
        self.assertEqual(completed["revision"], loaded["revision"])
        self.assertEqual(completed["completed_at"], loaded["completed_at"])

    def test_torn_read_is_retried_and_not_treated_as_a_legacy_record(self) -> None:
        record = self.create()
        completed = private_work_state.complete_record(
            self.root,
            record["id"],
            evidence=["all checks passed"],
            expected_revision=record["revision"],
            now=self.now + timedelta(minutes=5),
        )
        # A writer replaces the extension before the core, so one read can pair
        # the old content with the new metadata.
        old_core = private_work_state._schema1_projection(record)
        new_extra = json.loads(
            (self.root / "extensions" / f"{record['id']}.json").read_text(encoding="utf-8")
        )
        real_read = private_work_state._read_record_files
        calls = {"count": 0}

        def torn(root: Path, record_id: str):
            calls["count"] += 1
            if calls["count"] == 1:
                return dict(old_core), dict(new_extra)
            return real_read(root, record_id)

        with mock.patch.object(private_work_state, "_read_record_files", torn):
            loaded = private_work_state.load_record(self.root, record["id"], persist=False)

        self.assertEqual(2, calls["count"])
        self.assertEqual("completed", loaded["status"])
        self.assertEqual(completed["revision"], loaded["revision"])
        self.assertEqual(completed["completed_at"], loaded["completed_at"])

    def test_persistent_tearing_is_reported_instead_of_fabricated(self) -> None:
        record = self.create()
        private_work_state.complete_record(
            self.root,
            record["id"],
            evidence=["all checks passed"],
            expected_revision=record["revision"],
            now=self.now + timedelta(minutes=5),
        )
        old_core = private_work_state._schema1_projection(record)
        seen = {"count": 0}

        def always_torn(root: Path, record_id: str):
            seen["count"] += 1
            extra = json.loads((root / "extensions" / f"{record_id}.json").read_text(encoding="utf-8"))
            mixed = dict(old_core)
            mixed["next_action"] = f"attempt {seen['count']}"
            return mixed, extra

        with mock.patch.object(private_work_state, "_read_record_files", always_torn):
            with self.assertRaisesRegex(private_work_state.StateError, "kept changing"):
                private_work_state.load_record(self.root, record["id"], persist=False)

        self.assertEqual(private_work_state.READ_ATTEMPTS, seen["count"])

    def test_create_stores_a_project_key_but_not_the_project_path(self) -> None:
        record = self.create()
        path = self.root / "records" / f"{record['id']}.json"
        serialized = path.read_text(encoding="utf-8")

        self.assertEqual("active", record["status"])
        self.assertNotIn(str(self.project), serialized)
        self.assertEqual(private_work_state.project_key(self.project), record["project_key"])
        self.assertEqual(record["id"], private_work_state.current_record(self.root, self.project)["id"])

    def test_blocker_transition_replaces_fields_without_append_growth(self) -> None:
        record = self.create()
        blocked = private_work_state.update_record(
            self.root,
            record["id"],
            blockers=["External service unavailable"],
            evidence=["check A failed"],
            expected_revision=record["revision"],
            now=self.now + timedelta(hours=1),
        )
        active = private_work_state.update_record(
            self.root,
            record["id"],
            blockers=[],
            evidence=["check B passed"],
            next_action="Complete verification",
            expected_revision=blocked["revision"],
            now=self.now + timedelta(hours=2),
        )

        self.assertEqual("blocked", blocked["status"])
        self.assertEqual("active", active["status"])
        self.assertEqual([], active["blockers"])
        self.assertEqual(["check B passed"], active["evidence"])

    def test_completed_records_are_immutable_and_pruned_after_seven_days(self) -> None:
        record = self.create()
        completed = private_work_state.complete_record(
            self.root,
            record["id"],
            evidence=["all checks passed"],
            expected_revision=record["revision"],
            now=self.now,
        )

        self.assertEqual("completed", completed["status"])
        with self.assertRaisesRegex(private_work_state.StateError, "immutable"):
            private_work_state.update_record(self.root, record["id"], next_action="change")
        self.assertEqual([], private_work_state.prune_completed(self.root, now=self.now + timedelta(days=6)))
        self.assertEqual(
            [record["id"]],
            private_work_state.prune_completed(self.root, now=self.now + timedelta(days=7)),
        )
        self.assertFalse((self.root / "records" / f"{record['id']}.json").exists())

    def test_read_only_commands_never_delete_records(self) -> None:
        record = self.create()
        private_work_state.complete_record(
            self.root,
            record["id"],
            evidence=["all checks passed"],
            expected_revision=record["revision"],
            now=self.now,
        )
        expired = self.now + timedelta(days=30)
        with mock.patch.object(private_work_state, "utc_now", return_value=expired):
            for command in (
                ["list"],
                ["show", record["id"]],
                ["current", "--project", str(self.project)],
            ):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(
                        0,
                        private_work_state.main([*command, "--state-root", str(self.root)]),
                    )
        self.assertTrue((self.root / "records" / f"{record['id']}.json").exists())

    def test_mutating_commands_apply_retention(self) -> None:
        record = self.create()
        private_work_state.complete_record(
            self.root,
            record["id"],
            evidence=["all checks passed"],
            expected_revision=record["revision"],
            now=self.now,
        )
        expired = self.now + timedelta(days=30)
        with mock.patch.object(private_work_state, "utc_now", return_value=expired):
            with redirect_stdout(io.StringIO()):
                code = private_work_state.main(
                    [
                        "create",
                        "--project",
                        str(self.project),
                        "--goal",
                        "Next task",
                        "--scope",
                        "Another change",
                        "--next-action",
                        "Start",
                        "--state-root",
                        str(self.root),
                    ]
                )
        self.assertEqual(0, code)
        self.assertFalse((self.root / "records" / f"{record['id']}.json").exists())

    def test_limits_reject_unbounded_or_duplicate_content(self) -> None:
        with self.assertRaisesRegex(private_work_state.StateError, "goal exceeds"):
            self.create(goal="x" * 501)
        with self.assertRaisesRegex(private_work_state.StateError, "duplicate"):
            self.create(evidence=["same", "same"])
        with self.assertRaisesRegex(private_work_state.StateError, "goal must be text"):
            self.create(goal=123)
        with self.assertRaisesRegex(private_work_state.StateError, "exceeds 32768 bytes"):
            self.create(
                goal="large bounded record",
                scope="large record capacity test",
                evidence=[f"{index:02d}" + "x" * 998 for index in range(20)],
                decision_refs=[f"{index:02d}" + "y" * 498 for index in range(20)],
                blockers=[f"{index:02d}" + "z" * 998 for index in range(10)],
            )

    def test_matching_active_record_is_rejected(self) -> None:
        first = self.create()

        with self.assertRaisesRegex(private_work_state.StateError, first["id"]):
            self.create(now=self.now + timedelta(minutes=1))

    def test_update_cannot_create_a_duplicate_active_record(self) -> None:
        first = self.create()
        second = self.create(
            goal="Review another change",
            scope="A distinct scope",
            now=self.now + timedelta(minutes=1),
        )

        with self.assertRaisesRegex(private_work_state.StateError, first["id"]):
            private_work_state.update_record(
                self.root,
                second["id"],
                goal=first["goal"],
                scope=first["scope"],
                expected_revision=second["revision"],
                now=self.now + timedelta(minutes=2),
            )
        self.assertEqual("Review another change", private_work_state.load_record(self.root, second["id"])["goal"])

    def test_total_store_capacity_is_enforced(self) -> None:
        previous = private_work_state.MAX_STORE_BYTES
        private_work_state.MAX_STORE_BYTES = 100
        self.addCleanup(setattr, private_work_state, "MAX_STORE_BYTES", previous)

        with self.assertRaisesRegex(private_work_state.StateError, "store exceeds 100 bytes"):
            self.create()

    def test_record_capacity_counts_core_and_extension_before_staging(self) -> None:
        record = self.create()
        core = private_work_state._record_path(self.root, record["id"])
        extension = private_work_state._extension_path(self.root, record["id"])
        limit = core.stat().st_size + extension.stat().st_size - 1
        self.assertGreater(limit, max(core.stat().st_size, extension.stat().st_size))
        core.unlink()
        extension.unlink()
        previous = private_work_state.MAX_RECORD_BYTES
        private_work_state.MAX_RECORD_BYTES = limit
        self.addCleanup(setattr, private_work_state, "MAX_RECORD_BYTES", previous)
        with self.assertRaisesRegex(private_work_state.StateError, "record exceeds"):
            self.create()
        self.assertEqual([], list((self.root / "records").glob("*.json")))
        self.assertEqual([], list((self.root / "extensions").glob("*.json")))
        self.assertEqual([], list(private_work_state._staging_dir(self.root).iterdir()))

    def test_extension_only_growth_respects_the_whole_record_limit(self) -> None:
        record = self.create()
        core = private_work_state._record_path(self.root, record["id"])
        extension = private_work_state._extension_path(self.root, record["id"])
        before = (core.read_bytes(), extension.read_bytes())
        previous = private_work_state.MAX_RECORD_BYTES
        private_work_state.MAX_RECORD_BYTES = sum(len(part) for part in before)
        self.addCleanup(setattr, private_work_state, "MAX_RECORD_BYTES", previous)
        extra = json.loads(extension.read_text(encoding="utf-8"))
        extra["revision"] = 1000000
        with self.assertRaisesRegex(private_work_state.StateError, "record exceeds"):
            private_work_state._atomic_json_write(extension, extra)
        self.assertEqual(before, (core.read_bytes(), extension.read_bytes()))

    def test_two_staged_halves_cannot_overshoot_the_store_budget(self) -> None:
        record = self.create()
        core_size = (self.root / "records" / f"{record['id']}.json").stat().st_size
        extension_size = (self.root / "extensions" / f"{record['id']}.json").stat().st_size
        for folder in ("records", "extensions"):
            for item in (self.root / folder).glob("*.json"):
                item.unlink()

        previous = private_work_state.MAX_STORE_BYTES
        # Each half fits on its own, so only the whole-record projection fits.
        private_work_state.MAX_STORE_BYTES = max(core_size, extension_size) + 5
        self.addCleanup(setattr, private_work_state, "MAX_STORE_BYTES", previous)

        with self.assertRaisesRegex(private_work_state.StateError, "store exceeds"):
            self.create()
        # The rejected write published nothing.
        self.assertEqual([], list((self.root / "records").glob("*.json")))
        self.assertEqual([], list((self.root / "extensions").glob("*.json")))

    def test_update_that_shrinks_is_not_refused_by_the_store_budget(self) -> None:
        record = self.create(scope="x" * 400)
        before = self.published_store_bytes()
        updated = private_work_state.update_record(
            self.root, record["id"], scope="tiny", expected_revision=record["revision"]
        )
        after = self.published_store_bytes()
        self.assertLess(after, before)

        previous = private_work_state.MAX_STORE_BYTES
        # Below the current published size: only the replaced files may be
        # deducted, otherwise a shrinking update is refused.
        private_work_state.MAX_STORE_BYTES = after + 10
        self.addCleanup(setattr, private_work_state, "MAX_STORE_BYTES", previous)

        private_work_state.update_record(
            self.root, updated["id"], next_action="smaller", expected_revision=updated["revision"]
        )
        self.assertLessEqual(self.published_store_bytes(), private_work_state.MAX_STORE_BYTES)

    def test_named_record_from_another_project_is_not_current(self) -> None:
        other = self.base / "other-project"
        other.mkdir()
        record = self.create()

        resolved = private_work_state.resolve_current(self.root, other, record_id=record["id"])

        self.assertEqual("other_project", resolved["outcome"])
        self.assertIsNone(resolved["record"])
        self.assertEqual(record["id"], resolved["candidates"][0]["id"])
        self.assertIsNone(
            private_work_state.current_record(self.root, other, record_id=record["id"])
        )
        # The same id still resolves where it belongs.
        self.assertEqual(
            record["id"],
            private_work_state.current_record(self.root, self.project, record_id=record["id"])["id"],
        )

    def test_terminal_record_is_not_resolved_as_current_by_id(self) -> None:
        record = self.create()
        private_work_state.cancel_record(
            self.root, record["id"], expected_revision=record["revision"]
        )

        resolved = private_work_state.resolve_current(
            self.root, self.project, record_id=record["id"]
        )

        self.assertEqual("inactive", resolved["outcome"])
        self.assertIsNone(resolved["record"])
        self.assertEqual(record["id"], resolved["candidates"][0]["id"])
        self.assertIsNone(
            private_work_state.current_record(self.root, self.project, record_id=record["id"])
        )

    def test_completion_requires_compact_evidence(self) -> None:
        record = self.create(evidence=[])

        with self.assertRaisesRegex(private_work_state.StateError, "requires at least one evidence"):
            private_work_state.complete_record(
                self.root, record["id"], evidence=[], expected_revision=record["revision"]
            )

    def test_status_and_blockers_must_remain_consistent(self) -> None:
        record = self.create()

        with self.assertRaisesRegex(private_work_state.StateError, "must contain a blocker"):
            private_work_state.update_record(
                self.root, record["id"], status="blocked", expected_revision=record["revision"]
            )

    def test_state_root_inside_project_or_git_repository_is_rejected(self) -> None:
        (self.project / ".git").mkdir()
        nested = self.project / ".private-state"

        with self.assertRaisesRegex(private_work_state.StateError, "outside the project"):
            private_work_state.validate_state_root(nested, self.project)
        with self.assertRaisesRegex(private_work_state.StateError, "Git repository"):
            private_work_state.validate_state_root(nested)

    def test_state_root_reparse_point_or_reparse_ancestor_is_rejected(self) -> None:
        target = self.base / "redirected"
        target.mkdir()
        link = self.base / "linked-state"
        self.make_directory_link(link, target)

        with self.assertRaisesRegex(private_work_state.StateError, "reparse-point"):
            private_work_state.validate_state_root(link, self.project)
        with self.assertRaisesRegex(private_work_state.StateError, "reparse-point"):
            private_work_state.validate_state_root(link / "nested", self.project)

    def test_invalid_project_and_records_path_are_rejected(self) -> None:
        with self.assertRaisesRegex(private_work_state.StateError, "Project path is not a directory"):
            private_work_state.project_key(self.base / "missing-project")

        records = self.root / "records"
        records.parent.mkdir(parents=True)
        records.write_text("not a directory", encoding="utf-8")
        with self.assertRaisesRegex(private_work_state.StateError, "Records path is not a normal directory"):
            self.create()

    def test_cli_reports_non_utf8_record_as_a_controlled_error(self) -> None:
        record = self.create()
        (self.root / "records" / f"{record['id']}.json").write_bytes(b"\xff")
        error = io.StringIO()

        with redirect_stderr(error):
            code = private_work_state.main(["list", "--state-root", str(self.root)])

        self.assertEqual(2, code)
        self.assertIn("Cannot read private state record", error.getvalue())
        self.assertNotIn("Traceback", error.getvalue())

    def test_boolean_schema_version_is_not_accepted_as_version_one(self) -> None:
        record = self.create()
        path = self.root / "records" / f"{record['id']}.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["schema_version"] = True
        path.write_text(json.dumps(value), encoding="utf-8")

        with self.assertRaisesRegex(private_work_state.StateError, "Unsupported private state record"):
            private_work_state.load_record(self.root, record["id"])

    def test_cli_lifecycle_returns_json_and_supports_clearing_blockers(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            code = private_work_state.main(
                [
                    "create",
                    "--state-root",
                    str(self.root),
                    "--project",
                    str(self.project),
                    "--goal",
                    "CLI verification",
                    "--scope",
                    "temporary test root",
                    "--next-action",
                    "remove blocker",
                    "--blocker",
                    "temporary blocker",
                ]
            )
        self.assertEqual(0, code)
        self.assertEqual("blocked", json.loads(output.getvalue())["result"]["status"])
        record = private_work_state.current_record(self.root, self.project)
        assert record is not None
        output = io.StringIO()
        with redirect_stdout(output):
            code = private_work_state.main(
                [
                    "update",
                    "--state-root",
                    str(self.root),
                    record["id"],
                    "--clear-blockers",
                    "--expected-revision",
                    str(record["revision"]),
                ]
            )
        self.assertEqual(0, code)
        self.assertEqual("active", json.loads(output.getvalue())["result"]["status"])
        self.assertEqual("active", private_work_state.load_record(self.root, record["id"])["status"])

    def test_default_root_uses_harness_home_override(self) -> None:
        previous = os.environ.get("PERSONAL_AGENT_HARNESS_HOME")
        os.environ["PERSONAL_AGENT_HARNESS_HOME"] = str(self.base / "home")
        self.addCleanup(self._restore_env, "PERSONAL_AGENT_HARNESS_HOME", previous)

        self.assertEqual(self.base / "home" / "private-work-state", private_work_state.default_state_root())

    def test_default_root_avoids_runtime_specific_windows_localappdata(self) -> None:
        harness_home = os.environ.pop("PERSONAL_AGENT_HARNESS_HOME", None)
        xdg_home = os.environ.pop("XDG_STATE_HOME", None)
        self.addCleanup(self._restore_env, "PERSONAL_AGENT_HARNESS_HOME", harness_home)
        self.addCleanup(self._restore_env, "XDG_STATE_HOME", xdg_home)

        with mock.patch.object(private_work_state.Path, "home", return_value=self.base / "profile"):
            self.assertEqual(
                self.base / "profile" / ".local" / "state" / "personal-agent-harness" / "private-work-state",
                private_work_state.default_state_root(),
            )

    @staticmethod
    def _restore_env(name: str, value: str | None) -> None:
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value


if __name__ == "__main__":
    unittest.main()
