from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import chdir, redirect_stderr, redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier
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
        self.project = self.base / "project"
        self.project.mkdir()
        self.git(self.project, "init", "--quiet")
        (self.project / ".gitignore").write_text("/.agent-state/\n/.tmp/handoffs/\n", encoding="utf-8")
        self.root = self.project / ".agent-state"
        self.default_root = self.project / ".tmp" / "handoffs"
        self.now = datetime(2026, 9, 3, 12, 0, tzinfo=UTC)

    @staticmethod
    def git(project: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(project), *arguments],
            capture_output=True, text=True, check=True,
            env=private_work_state._repo_identity()._isolated_git_env(),
        )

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

    def test_direct_mutations_use_the_validated_expandable_root(self) -> None:
        home = self.project / "api-home"
        home.mkdir()
        (self.project / ".gitignore").write_text(
            "/.agent-state/\n/api-home/recovery/\n", encoding="utf-8"
        )
        supplied_root = Path("~/recovery")
        actual_root = home / "recovery"
        unchecked_root = self.project / "~"
        terminal_ids = []

        # Both home spellings keep expanduser portable; the fixture is a real
        # nested checkout even when TMPDIR lives in source-local Git scratch.
        with (
            mock.patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home)}),
            chdir(self.project),
        ):
            self.assertEqual(actual_root, supplied_root.expanduser())
            self.assertFalse(actual_root.exists())
            for status in ("completed", "cancelled"):
                with self.subTest(status=status):
                    record = private_work_state.create_record(
                        supplied_root,
                        project=self.project,
                        goal=f"Exercise {status} through the direct API",
                        scope="Expandable recovery root",
                        next_action="Publish a direct update",
                        now=self.now,
                    )
                    record_id = record["id"]
                    core = private_work_state._record_path(actual_root, record_id)
                    extension = private_work_state._extension_path(actual_root, record_id)
                    self.assertTrue(core.is_file())
                    self.assertTrue(extension.is_file())
                    self.assertFalse(unchecked_root.exists())

                    published = {
                        **record,
                        "next_action": "Update through the public API",
                        "revision": record["revision"] + 1,
                    }
                    private_work_state._write_full_record(supplied_root, published)
                    loaded = private_work_state.load_record(actual_root, record_id)
                    self.assertEqual(published["next_action"], loaded["next_action"])
                    self.assertEqual(published["revision"], loaded["revision"])

                    with private_work_state.state_lock(supplied_root):
                        self.assertTrue((actual_root / ".store.lock").is_file())
                        self.assertFalse(unchecked_root.exists())
                        updated = private_work_state.update_record(
                            supplied_root,
                            record_id,
                            next_action="Finish the lifecycle",
                            expected_revision=published["revision"],
                            now=self.now + timedelta(minutes=1),
                        )
                        loaded = private_work_state.load_record(actual_root, record_id)
                        self.assertEqual(updated["next_action"], loaded["next_action"])
                        self.assertEqual(updated["revision"], loaded["revision"])
                        if status == "completed":
                            terminal = private_work_state.complete_record(
                                supplied_root,
                                record_id,
                                evidence=["Direct API lifecycle observed"],
                                expected_revision=updated["revision"],
                                now=self.now + timedelta(minutes=2),
                            )
                        else:
                            terminal = private_work_state.cancel_record(
                                supplied_root,
                                record_id,
                                expected_revision=updated["revision"],
                                now=self.now + timedelta(minutes=2),
                            )
                        self.assertEqual(status, terminal["status"])
                        self.assertEqual(
                            updated["revision"] + 1, terminal["revision"]
                        )
                        loaded = private_work_state.load_record(actual_root, record_id)
                        self.assertEqual(status, loaded["status"])
                        self.assertEqual(terminal["revision"], loaded["revision"])
                    terminal_ids.append((record_id, terminal["revision"]))
                    self.assertFalse(unchecked_root.exists())

            with private_work_state.state_lock(supplied_root):
                self.assertEqual([], private_work_state.prune_completed(supplied_root))
                removed = [removed_id for record_id, revision in terminal_ids
                           for removed_id in private_work_state.prune_completed(
                               supplied_root, record_id=record_id, expected_revision=revision
                           )]
            self.assertCountEqual([record_id for record_id, _ in terminal_ids], removed)
            for record_id, _ in terminal_ids:
                self.assertFalse(private_work_state._record_path(actual_root, record_id).exists())
                self.assertFalse(private_work_state._extension_path(actual_root, record_id).exists())
            self.assertEqual([], private_work_state.list_records(actual_root))
            self.assertFalse(unchecked_root.exists())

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

    def test_default_cli_honors_existing_store_lock(self) -> None:
        self.default_root.mkdir(parents=True)
        (self.default_root / ".store.lock").touch()
        with private_work_state.state_lock(self.default_root):
            self.assertTrue((self.default_root / ".store.lock").is_file())
            writer = subprocess.run(
                [sys.executable, "-B", str(HELPER), "prune", "--project", str(self.project)],
                capture_output=True, text=True, check=False,
            )
            reader = subprocess.run(
                [sys.executable, "-B", str(HELPER), "list", "--project", str(self.project)],
                capture_output=True, text=True, check=False,
            )
        self.assertEqual(2, writer.returncode)
        self.assertIn("busy", writer.stderr.lower())
        self.assertEqual(0, reader.returncode)

    def test_process_lock_refuses_a_dangling_link_and_a_non_file(self) -> None:
        self.root.mkdir()
        lock = self.root / ".store.lock"
        outside = self.base / "outside.lock"
        try:
            lock.symlink_to(outside)
        except OSError as exc:
            self.skipTest(f"Cannot create a symlink: {exc}")
        self.assertFalse(lock.exists())

        with self.assertRaisesRegex(private_work_state.StateError, "not a normal file"):
            with private_work_state.state_lock(self.root):
                self.fail("A dangling lock link must not be acquired")
        # Following the link would have created the target outside the store.
        self.assertFalse(outside.exists())
        self.assertFalse(os.path.lexists(outside))

        lock.unlink()
        lock.mkdir()
        with self.assertRaisesRegex(private_work_state.StateError, "not a normal file"):
            with private_work_state.state_lock(self.root):
                self.fail("A directory lock must not be acquired")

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
        _, legacy_looking = private_work_state._reconcile_snapshot(dict(mixed), dict(extra), stable=True)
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

    def test_current_retries_cancellation_between_core_and_extension_reads(self) -> None:
        record = self.create()
        private_work_state.cancel_record(self.root, record["id"], expected_revision=1,
                                         now=self.now + timedelta(minutes=1))
        pair = private_work_state._read_record_files(self.root, record["id"])
        torn = (private_work_state._schema1_projection(record), pair[1])
        with mock.patch.object(private_work_state, "_read_record_files", side_effect=[torn, pair]):
            result = private_work_state.resolve_current(self.root, self.project,
                                                        record_id=record["id"], persist=False)
        self.assertEqual("inactive", result["outcome"])
        self.assertEqual("cancelled", result["candidates"][0]["status"])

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

    def test_terminal_records_require_targeted_revision_checked_prune(self) -> None:
        record = self.create()
        other = self.create(goal="Other terminal record")
        active = self.create(goal="Still active")
        completed = private_work_state.complete_record(
            self.root, record["id"], evidence=["all checks passed"],
            expected_revision=record["revision"], now=self.now,
        )
        cancelled = private_work_state.cancel_record(
            self.root, other["id"], expected_revision=other["revision"], now=self.now,
        )
        with self.assertRaisesRegex(private_work_state.StateError, "immutable"):
            private_work_state.update_record(self.root, record["id"], next_action="change")
        self.assertEqual([], private_work_state.prune_completed(self.root))
        for record_id, revision in ((record["id"], completed["revision"] - 1),
                                    (active["id"], active["revision"])):
            with self.subTest(record_id=record_id), self.assertRaises(private_work_state.StateError):
                private_work_state.prune_completed(
                    self.root, record_id=record_id, expected_revision=revision
                )
        for record_id in (record["id"], other["id"], active["id"]):
            self.assertTrue(private_work_state._record_path(self.root, record_id).exists())
        self.assertEqual([record["id"]], private_work_state.prune_completed(
            self.root, record_id=record["id"], expected_revision=completed["revision"]
        ))
        self.assertFalse(private_work_state._record_path(self.root, record["id"]).exists())
        self.assertFalse(private_work_state._extension_path(self.root, record["id"]).exists())
        self.assertEqual(cancelled["revision"], private_work_state.load_record(self.root, other["id"])["revision"])
        self.assertEqual(active["revision"], private_work_state.load_record(self.root, active["id"])["revision"])

    def test_targeted_prune_requires_both_id_and_revision(self) -> None:
        record = self.create()
        terminal = private_work_state.cancel_record(
            self.root, record["id"], expected_revision=record["revision"], now=self.now,
        )
        for arguments in (("--id", record["id"]), ("--expected-revision", str(terminal["revision"]))):
            with self.subTest(arguments=arguments):
                result = subprocess.run(
                    [sys.executable, "-B", str(HELPER), "prune", "--state-root", str(self.root), *arguments],
                    capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(0, result.returncode)
                self.assertTrue(private_work_state._record_path(self.root, record["id"]).exists())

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

    def test_mutating_commands_do_not_sweep_terminal_records(self) -> None:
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
        self.assertTrue((self.root / "records" / f"{record['id']}.json").exists())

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
                evidence=[f"{index:02d}" + "x" * 998 for index in range(19)],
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
        self.git(other, "init", "--quiet")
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

    def test_current_by_id_rejects_invalid_cancelled_extension(self) -> None:
        record = self.create()
        private_work_state.cancel_record(self.root, record["id"], expected_revision=1)
        extension = private_work_state._extension_path(self.root, record["id"])
        command = ["current", "--project", str(self.project), "--state-root", str(self.root),
                   "--id", record["id"]]

        def rejected():
            with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as error:
                self.assertEqual(2, private_work_state.main(command))
            self.assertEqual("", output.getvalue())
            self.assertIn("extension", error.getvalue())

        read_text = Path.read_text

        def deny_read(path, *args, **kwargs):
            if path == extension:
                raise PermissionError("unreadable")
            return read_text(path, *args, **kwargs)

        with mock.patch.object(Path, "read_text", deny_read):
            rejected()
        extra = json.loads(extension.read_bytes())
        bad_digest = json.dumps({**extra, "core_digest": "invalid"}).encode()
        digest = extra["core_digest"]
        changed = ("0" if digest[0] != "0" else "1") + digest[1:]
        mismatch = json.dumps({**extra, "core_digest": changed}).encode()
        legacy = {key: value for key, value in extra.items() if key != "core_digest"}
        bad_time = json.dumps({**legacy, "updated_at": "invalid"}).encode()
        for payload in (b"{", b"{}", b"\xff", bad_digest, mismatch, bad_time):
            with self.subTest(payload=payload):
                extension.write_bytes(payload)
                rejected()
        extension.unlink()
        extension.mkdir()
        rejected()
        extension.rmdir()
        target = self.base / "linked-extension"
        target.mkdir()
        self.make_directory_link(extension, target)
        rejected()

    def test_older_writer_can_update_cancelled_projection_with_later_timestamp(self) -> None:
        record = self.create()
        private_work_state.cancel_record(self.root, record["id"], expected_revision=1, now=self.now)
        path = private_work_state._record_path(self.root, record["id"])
        core = json.loads(path.read_bytes())
        core.update(status="active", blockers=[], updated_at=private_work_state.format_time(
            self.now + timedelta(minutes=1)))
        path.write_text(json.dumps(core))
        loaded = private_work_state.load_record(self.root, record["id"], persist=False)
        self.assertEqual("active", loaded["status"])
        self.assertGreater(loaded["revision"], 2)

    def test_current_by_id_accepts_legacy_core_without_extension(self) -> None:
        record = self.create()
        extension = private_work_state._extension_path(self.root, record["id"])
        extension.unlink()
        extension.parent.rmdir()
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(0, private_work_state.main([
                "current", "--project", str(self.project), "--state-root", str(self.root),
                "--id", record["id"],
            ]))
        result = json.loads(output.getvalue())["result"]
        self.assertEqual("current", result["outcome"])
        self.assertEqual(record["id"], result["record"]["id"])
        self.assertFalse(extension.parent.exists())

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

    def test_local_root_shape_allows_dedicated_storage_not_checkout_or_metadata(self) -> None:
        module = self.project / "services" / "api"
        module.mkdir(parents=True)
        self.assertEqual(
            self.root, private_work_state.validate_state_root(self.root, module)
        )
        for root in (self.project, self.project / ".git", self.project / ".git" / "state"):
            with self.subTest(root=root):
                with self.assertRaises(private_work_state.StateError):
                    private_work_state.validate_state_root(root, module)
                with self.assertRaises(private_work_state.StateError):
                    private_work_state.validate_state_root(root)
        with self.assertRaisesRegex(private_work_state.StateError, "ancestor"):
            private_work_state.validate_state_root(self.base, module)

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

    def test_default_root_uses_checkout_and_ignores_global_overrides(self) -> None:
        module = self.project / "services" / "api"
        module.mkdir(parents=True)
        with mock.patch.dict(os.environ, {
            "PERSONAL_AGENT_HARNESS_HOME": str(self.base / "harness-home"),
            "XDG_STATE_HOME": str(self.base / "xdg"),
        }):
            self.assertEqual(self.default_root, private_work_state.default_state_root(self.project))
            self.assertEqual(self.default_root, private_work_state.default_state_root(module))
        self.assertFalse(self.default_root.exists())

    def test_default_root_non_git_unit_branch_uses_explicit_project(self) -> None:
        # A real directory under source-local scratch inherits the source Git repo.
        identity = private_work_state._repo_identity()
        with mock.patch.object(identity, "git_toplevel", return_value=None), mock.patch.object(
            identity, "git_text", return_value=None
        ):
            self.assertEqual(self.default_root, private_work_state.default_state_root(self.project))

    def test_linked_worktree_has_its_own_default_root(self) -> None:
        self.git(self.project, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--quiet", "--allow-empty", "-m", "fixture")
        checkout = self.base / "worktree"
        self.git(self.project, "worktree", "add", "--quiet", "-b", "fixture-worktree", str(checkout))
        self.assertEqual(checkout / ".tmp" / "handoffs", private_work_state.default_state_root(checkout))
        self.assertNotEqual(self.default_root, private_work_state.default_state_root(checkout))

    def test_legacy_reads_and_mixed_store_migration(self) -> None:
        record = self.create()
        source = self.root / "records" / f"{record['id']}.json"
        before = source.read_bytes()
        with redirect_stderr(io.StringIO()) as warnings:
            self.assertEqual(self.root, private_work_state.prepare_default_store(self.project, read_only=True))
        self.assertIn("Legacy", warnings.getvalue())
        self.assertFalse(self.default_root.exists())
        other = private_work_state.create_record(self.default_root, project=self.project,
            goal="Independent", scope="local", next_action="Resume")
        with redirect_stderr(io.StringIO()), self.assertRaisesRegex(private_work_state.StateError, "Mixed"):
            private_work_state.prepare_default_store(self.project, read_only=True)
        self.assertEqual(before, source.read_bytes())
        with private_work_state.state_lock(self.root), self.assertRaisesRegex(private_work_state.StateError, "busy"):
            private_work_state.prepare_default_store(self.project)
        with private_work_state.state_lock(self.default_root), self.assertRaisesRegex(private_work_state.StateError, "busy"):
            private_work_state.prepare_default_store(self.project)
        sentinel = (self.root / ".store.lock").stat()
        for store, key in ((self.root, "a"), (self.default_root, "b")):
            (store / "identity-links.json").write_text(json.dumps({key * 24: "c" * 24}))
        with redirect_stderr(io.StringIO()):
            root = private_work_state.prepare_default_store(self.project)
        self.assertTrue(os.path.samestat(sentinel, (self.root / ".store.lock").stat()))
        self.assertEqual({"a" * 24: "c" * 24, "b" * 24: "c" * 24},
                         json.loads((root / "identity-links.json").read_text()))
        self.assertEqual(before, (root / "records" / source.name).read_bytes())
        self.assertFalse(source.exists())
        self.assertEqual({record['id'], other['id']}, {r['id'] for r in private_work_state.list_records(root)})

    def test_conflict_and_interrupted_record_publication(self) -> None:
        record = self.create()
        expected = private_work_state.load_record(self.root, record["id"], persist=False)
        source = self.root / "records" / f"{record['id']}.json"
        dest = self.default_root / "records" / source.name
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"conflicting data")
        with self.assertRaisesRegex(private_work_state.StateError, "Conflicting"):
            private_work_state.prepare_default_store(self.project)
        self.assertEqual(b"conflicting data", dest.read_bytes())
        dest.unlink()
        with mock.patch.object(private_work_state, "MAX_STORE_BYTES", 1), self.assertRaisesRegex(
                private_work_state.StateError, "exceeds"):
            private_work_state.prepare_default_store(self.project)
        link = os.link

        def interrupt(src, dst):
            if dst == dest:
                raise OSError("interrupted")
            link(src, dst)

        with mock.patch.object(os, "link", interrupt), self.assertRaisesRegex(OSError, "interrupted"):
            private_work_state.prepare_default_store(self.project)
        self.assertTrue(source.exists())
        self.assertFalse(dest.exists())
        with redirect_stderr(io.StringIO()):
            private_work_state.prepare_default_store(self.project)
        self.assertEqual(expected, private_work_state.load_record(self.default_root, record["id"]))

    def test_legacy_commit_recovery_and_unknown_preservation(self) -> None:
        record = self.create()
        expected = private_work_state.load_record(self.root, record["id"], persist=False)
        marker = self.root / "staging" / f"{record['id']}.commit"
        marker.write_text("1")
        core = self.root / "records" / f"{record['id']}.json"
        core.rename(marker.with_suffix(".core"))
        unknown = self.root / "personal.txt"
        unknown.write_bytes(b"keep")
        with redirect_stderr(io.StringIO()) as warnings:
            root = private_work_state.prepare_default_store(self.project)
        self.assertEqual(b"keep", unknown.read_bytes())
        self.assertIn(unknown.name, warnings.getvalue())
        self.assertEqual(expected, private_work_state.load_record(root, record["id"]))

    def test_legacy_markdown_migrates_on_prepare_and_rejects_unsafe_storage(self) -> None:
        source = self.root / "handoffs" / ("a" * 32 + ".md")
        source.parent.mkdir(parents=True)
        source.write_bytes(b"old")
        (self.project / ".gitignore").write_text("/.agent-state/\n")
        self.assert_handoff_error(self.run_handoff(b"new", "--project", str(self.project)), "ignored")
        self.assertEqual(b"old", source.read_bytes())
        (self.project / ".gitignore").write_text("/.agent-state/\n/.tmp/\n")
        result = self.run_handoff(b"new", "--project", str(self.project))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(source.exists())
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(0, private_work_state.main(["prepare", "--project", str(self.project)]))
        self.assertEqual(b"old", (self.default_root / source.name).read_bytes())
        self.assertEqual(b"new", Path(json.loads(result.stdout)["result"]["path"]).read_bytes())
        self.assertFalse(self.root.exists())

    @unittest.skipUnless(os.name == "posix", "POSIX open descriptor semantics")
    def test_markdown_collision_and_interrupted_unlink_preserve_open_writer(self) -> None:
        source = self.root / "handoffs" / ("b" * 32 + ".md")
        source.parent.mkdir(parents=True)
        self.default_root.mkdir(parents=True)
        occupied = self.default_root / source.name
        occupied.write_bytes(b"keep")
        with source.open("wb", buffering=0) as writer, redirect_stderr(io.StringIO()) as messages:
            writer.write(b"start")
            with mock.patch.object(Path, "unlink", side_effect=OSError("interrupted")), self.assertRaises(OSError):
                private_work_state.prepare_default_store(self.project)
            private_work_state.prepare_default_store(self.project)
            writer.write(b" end")
        self.assertEqual(b"keep", occupied.read_bytes())
        migrated, = set(self.default_root.glob("*.md")) - {occupied}
        self.assertEqual(b"start end", migrated.read_bytes())
        self.assertEqual("legacy-" + source.name, migrated.name)
        self.assertIn(str(migrated), messages.getvalue())
        self.assertFalse(self.root.exists())

    @unittest.skipUnless(os.name == "posix", "POSIX directory locking")
    def test_delayed_writer_cannot_use_retired_directory_lock(self) -> None:
        self.default_root.mkdir(parents=True)
        descriptor = os.open(self.default_root, os.O_RDONLY | os.O_DIRECTORY)
        self.default_root.rmdir()
        self.default_root.mkdir()
        with private_work_state.state_lock(self.default_root):
            with mock.patch.object(os, "open", return_value=descriptor), self.assertRaisesRegex(
                    private_work_state.StateError, "changed"):
                with private_work_state._store_mutex(self.default_root):
                    self.fail("A descriptor from a retired directory must not admit another writer")

    def test_read_rejects_migration_between_selection_and_lookup(self) -> None:
        self.create()
        resolve = private_work_state.resolve_current

        def migrate_before_lookup(*args, **kwargs):
            private_work_state.prepare_default_store(self.project)
            return resolve(*args, **kwargs)

        with (mock.patch.object(private_work_state, "resolve_current", migrate_before_lookup),
              redirect_stderr(io.StringIO()) as error, redirect_stdout(io.StringIO()) as output):
            self.assertEqual(2, private_work_state.main(["current", "--project", str(self.project)]))
        self.assertIn("changed during lookup", error.getvalue())
        self.assertEqual("", output.getvalue())
        (self.project / ".gitignore").write_text("/.tmp/\n")
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(0, private_work_state.main(["current", "--project", str(self.project)]))
        self.assertEqual("current", json.loads(output.getvalue())["result"]["outcome"])
        self.assertTrue((self.root / ".store.lock").is_file())

    def test_export_and_targeted_prune_leave_unrelated_legacy_data_in_place(self) -> None:
        record = self.create()
        old = self.root / "records" / f"{record['id']}.json"
        before = old.read_bytes()
        result = self.run_handoff(b"other task", "--project", str(self.project))
        self.assertEqual(0, result.returncode, result.stderr)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(2, private_work_state.main(["prune", "--project", str(self.project),
                "--id", record["id"], "--expected-revision", "1"]))
        self.assertEqual(before, old.read_bytes())
        self.assertFalse((self.default_root / "records").exists())

    def test_targeted_prune_requires_prepare_after_interrupted_migration(self) -> None:
        for folder in ("records", "extensions"):
            with self.subTest(interrupted_before_unlink=folder):
                record = self.create()
                terminal = private_work_state.cancel_record(self.root, record["id"], expected_revision=1)
                name = f"{record['id']}.json"
                source = self.root / folder / name
                unlink = Path.unlink

                def interrupt(path, *args, **kwargs):
                    if path == source:
                        raise OSError("interrupted")
                    return unlink(path, *args, **kwargs)

                with mock.patch.object(Path, "unlink", interrupt), self.assertRaisesRegex(OSError, "interrupted"):
                    private_work_state.prepare_default_store(self.project)
                self.assertEqual(folder == "records", (self.root / "records" / name).exists())
                self.assertTrue((self.root / "extensions" / name).is_file())
                command = ["prune", "--id", record["id"], "--expected-revision", str(terminal["revision"])]
                for selector in (["--project", str(self.project)], ["--state-root", str(self.default_root)]):
                    with redirect_stderr(io.StringIO()) as error:
                        self.assertEqual(2, private_work_state.main([*command, *selector]))
                    self.assertIn("prepare", error.getvalue())
                    self.assertTrue(source.exists())
                    self.assertTrue((self.default_root / "records" / name).is_file())
                    self.assertTrue((self.default_root / "extensions" / name).is_file())
                with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                    private_work_state.prepare_default_store(self.project)
                    self.assertEqual(0, private_work_state.main([*command, "--project", str(self.project)]))
                    private_work_state.prepare_default_store(self.project)
                for store in (self.root, self.default_root):
                    for part in ("records", "extensions"):
                        self.assertFalse((store / part / name).exists())

    def test_targeted_prune_ignores_unrelated_legacy_record(self) -> None:
        old = self.create()
        source = private_work_state._record_path(self.root, old["id"])
        before = source.read_bytes()
        other = private_work_state.create_record(self.default_root, project=self.project,
            goal="Independent", scope="local", next_action="Resume")
        terminal = private_work_state.cancel_record(self.default_root, other["id"], expected_revision=1)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, private_work_state.main(["prune", "--project", str(self.project),
                "--id", other["id"], "--expected-revision", str(terminal["revision"])]))
        self.assertEqual(before, source.read_bytes())
        self.assertFalse((self.default_root / "records" / source.name).exists())

    def test_interrupted_retirement_recovers_only_the_selected_pair(self) -> None:
        self.recover_retirement(targeted=False)

    def test_interrupted_retirement_accepts_matching_targeted_retry(self) -> None:
        self.recover_retirement(targeted=True)

    def recover_retirement(self, *, targeted: bool) -> None:
        record = self.create()
        active = self.create(goal="Unrelated")
        terminal = private_work_state.cancel_record(self.root, record["id"], expected_revision=1)
        extension = private_work_state._extension_path(self.root, record["id"])
        unlink = Path.unlink

        def interrupt(path, *args, **kwargs):
            if path == extension:
                raise OSError("interrupted")
            return unlink(path, *args, **kwargs)

        with (private_work_state.state_lock(self.root), mock.patch.object(Path, "unlink", interrupt),
              self.assertRaisesRegex(OSError, "interrupted")):
            private_work_state.prune_completed(self.root, record_id=record["id"], expected_revision=terminal["revision"])
        self.assertTrue(extension.exists())
        self.assertTrue(private_work_state._unfinished_writes(self.root))
        command = ["prune", "--state-root", str(self.root)]
        if targeted:
            command.extend(["--id", record["id"], "--expected-revision"])
            with redirect_stderr(io.StringIO()):
                self.assertEqual(2, private_work_state.main([*command, "1"]))
            self.assertTrue(extension.exists())
            command.append(str(terminal["revision"]))
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(0, private_work_state.main(command))
        if targeted:
            self.assertEqual([record["id"]], json.loads(output.getvalue())["result"]["removed"])
        self.assertFalse(extension.exists())
        self.assertFalse(private_work_state._unfinished_writes(self.root))
        self.assertEqual([active["id"]], [r["id"] for r in private_work_state.list_records(self.root)])

    def test_collision_retry_after_independent_target_was_consumed(self) -> None:
        source = self.root / "handoffs" / ("e" * 32 + ".md")
        source.parent.mkdir(parents=True)
        source.write_bytes(b"pending")
        self.default_root.mkdir(parents=True)
        alternate = self.default_root / ("legacy-" + source.name)
        os.link(source, alternate)
        with redirect_stderr(io.StringIO()):
            private_work_state.prepare_default_store(self.project)
        self.assertEqual([alternate], list(self.default_root.glob("*.md")))
        self.assertEqual(b"pending", alternate.read_bytes())
        self.assertFalse(source.exists())

    def test_first_file_mutex_acquisition_survives_sentinel_free_retirement(self) -> None:
        lock = self.default_root / ".store.lock"
        real_open = Path.open
        retired = False

        def retire_once(path, *args, **kwargs):
            nonlocal retired
            if path == lock and not retired:
                self.default_root.rmdir()
                retired = True
            return real_open(path, *args, **kwargs)

        with mock.patch.object(Path, "open", retire_once), private_work_state._file_mutex(self.default_root):
            self.assertTrue(retired)
            self.assertTrue(lock.is_file())
            with self.assertRaisesRegex(private_work_state.StateError, "busy"):
                with private_work_state._file_mutex(self.default_root):
                    self.fail("acquired the same file lock twice")
        self.assertTrue(lock.is_file())

    @unittest.skipUnless(os.name == "posix", "POSIX directory retirement")
    def test_tidy_excludes_writers_and_export_survives_retirement(self) -> None:
        with private_work_state.state_lock(self.default_root):
            with self.assertRaisesRegex(private_work_state.StateError, "busy"):
                private_work_state.tidy_store(self.project)
            self.assertTrue(self.default_root.exists())
        real_open = os.open
        retired = False

        def retire_before_open(path, flags, *args, **kwargs):
            nonlocal retired
            if flags & os.O_EXCL and not retired:
                retired = True
                private_work_state.tidy_store(self.project)
                self.assertFalse(self.default_root.exists())
            return real_open(path, flags, *args, **kwargs)

        with mock.patch.object(os, "open", retire_before_open):
            result = private_work_state.export_handoff(self.project, b"keep")
        self.assertTrue(retired)
        private_work_state.tidy_store(self.project)
        self.assertEqual(b"keep", Path(result["path"]).read_bytes())

    def test_default_cli_reads_are_absent_without_creating_any_store(self) -> None:
        before = sorted(path.relative_to(self.project) for path in self.project.rglob("*"))
        for command in (["current"], ["list"]):
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(0, private_work_state.main(
                    [*command, "--project", str(self.project)]
                ))
            result = json.loads(output.getvalue())["result"]
            self.assertEqual("none" if command == ["current"] else [],
                             result["outcome"] if command == ["current"] else result)
        self.assertEqual(before, sorted(path.relative_to(self.project) for path in self.project.rglob("*")))

    def test_cli_default_lifecycle_and_module_store_share_records(self) -> None:
        def run(*arguments: str) -> object:
            result = subprocess.run(
                [sys.executable, "-B", str(HELPER), *arguments],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(0, result.returncode, result.stderr)
            return json.loads(result.stdout)["result"]

        record = run("create", "--project", str(self.project), "--goal", "CLI default",
                     "--scope", "local", "--next-action", "Continue")
        self.assertTrue((self.default_root / "records" / f"{record['id']}.json").is_file())
        if os.name == "posix":
            self.assertFalse((self.default_root / ".store.lock").exists())
        module = self.project / "module"
        module.mkdir()
        listing = run("list", "--project", str(module))
        self.assertEqual([record["id"]], [item["id"] for item in listing])
        shown = run("show", record["id"], "--project", str(module))
        self.assertEqual(record["id"], shown["id"])
        updated = run("update", record["id"], "--project", str(self.project),
                      "--expected-revision", "1", "--next-action", "Updated")
        self.assertEqual(2, updated["revision"])
        terminal = run("cancel", record["id"], "--project", str(self.project), "--expected-revision", "2")
        run("prune", "--project", str(self.project))
        self.assertTrue((self.default_root / "records" / f"{record['id']}.json").exists())
        result = run("prune", "--project", str(self.project), "--id", record["id"],
                     "--expected-revision", str(terminal["revision"]))
        self.assertEqual([record["id"]], result["removed"])
        self.assertFalse((self.default_root / "records" / f"{record['id']}.json").exists())

    def run_handoff(self, payload: bytes, *arguments: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [sys.executable, "-B", str(HELPER), "export-handoff", *arguments],
            input=payload,
            capture_output=True,
            check=False,
        )

    def assert_handoff_error(self, result: subprocess.CompletedProcess[bytes], reason: str) -> None:
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(b"", result.stdout)
        error = result.stderr.decode("utf-8", errors="replace")
        self.assertTrue(error.startswith("ERROR:"), error)
        self.assertNotIn("Traceback", error)
        self.assertRegex(error.lower(), reason)

    def recovery_snapshot(self) -> dict[str, bytes | None]:
        return {
            str(path.relative_to(self.default_root)): path.read_bytes() if path.is_file() else None
            for path in self.default_root.rglob("*")
            if path.suffix != ".md" and path.name != ".store.lock"
        }

    def test_export_handoff_preserves_exact_utf8_boundary_and_recovery_state(self) -> None:
        record = private_work_state.create_record(
            self.default_root, project=self.project, goal="Export current work",
            scope="Recovery", next_action="Continue", now=self.now,
        )
        payload = b"# " + "é".encode("utf-8") * 16383
        self.assertEqual(32768, len(payload))
        before = self.recovery_snapshot()
        result = self.run_handoff(payload, "--project", str(self.project))
        self.assertEqual(0, result.returncode, result.stderr)
        output = json.loads(result.stdout)
        handoff_id = output["result"]["id"]
        self.assertRegex(handoff_id, r"^[0-9a-f]{32}$")
        self.assertNotEqual(record["id"], handoff_id)
        expected = self.default_root.resolve() / f"{handoff_id}.md"
        self.assertEqual({"result": {"id": handoff_id, "path": str(expected)}, "pruned": []}, output)
        self.assertEqual(payload, expected.read_bytes())
        self.assertEqual(before, self.recovery_snapshot())

    def test_export_handoff_defaults_to_checkout_root_and_generates_fresh_ids(self) -> None:
        module = self.project / "services" / "api"
        module.mkdir(parents=True)
        results = []
        for payload in ("# First\nRésumé\n".encode(), "# Second\n東京\n".encode()):
            result = self.run_handoff(payload, "--project", str(module))
            self.assertEqual(0, result.returncode, result.stderr)
            output = json.loads(result.stdout)
            self.assertEqual([], output["pruned"])
            handoff_id = output["result"]["id"]
            self.assertRegex(handoff_id, r"^[0-9a-f]{32}$")
            expected = self.default_root.resolve() / f"{handoff_id}.md"
            self.assertEqual(str(expected), output["result"]["path"])
            self.assertEqual(payload, expected.read_bytes())
            results.append(handoff_id)
        self.assertNotEqual(*results)
        self.assertFalse((module / ".tmp").exists())

    def test_export_handoff_reports_non_ascii_path_with_ascii_stdout(self) -> None:
        project = self.base / "réservé"
        project.mkdir()
        self.git(project, "init", "--quiet")
        (project / ".gitignore").write_text("/.tmp/handoffs/\n", encoding="utf-8")
        payload = "# Handoff\nRésumé\n".encode("utf-8")
        result = subprocess.run(
            [sys.executable, "-B", str(HELPER), "export-handoff", "--project", str(project)],
            input=payload, capture_output=True, check=False,
            env={**os.environ, "PYTHONIOENCODING": "ascii", "PYTHONUTF8": "0"},
        )
        self.assertEqual(0, result.returncode, result.stderr)
        output = json.loads(result.stdout)
        handoff_id = output["result"]["id"]
        destination = project.resolve() / ".tmp" / "handoffs" / f"{handoff_id}.md"
        self.assertEqual(str(destination), output["result"]["path"])
        self.assertEqual(payload, destination.read_bytes())

    def test_export_handoff_collision_never_clobbers_or_falls_back(self) -> None:
        self.default_root.mkdir(parents=True)
        handoff_id = "0123456789abcdef0123456789abcdef"
        destination = self.default_root / f"{handoff_id}.md"
        destination.write_bytes(b"existing handoff\n")
        with mock.patch.object(private_work_state.uuid, "uuid4") as generate:
            generate.return_value.hex = handoff_id
            with self.assertRaisesRegex(private_work_state.StateError, "exist|already|occup"):
                private_work_state.export_handoff(self.project, b"replacement\n")
        self.assertEqual(b"existing handoff\n", destination.read_bytes())
        self.assertEqual([destination], list(destination.parent.iterdir()))

    def test_export_handoff_rejects_invalid_input_before_writing(self) -> None:
        cases = (
            (b"", r"empty|nonempty|content|input"),
            (b" \n\t", r"empty|blank|content|input"),
            (b"# contains\x00nul", r"nul|zero|content|input"),
            (b"# invalid utf-8: \xff", r"utf|encod"),
            (b"# " + "é".encode("utf-8") * 16383 + b"x", r"32768|32.?ki?b|size|large|limit|exceed"),
        )
        for payload, reason in cases:
            with self.subTest(payload=payload[:30], reason=reason):
                result = self.run_handoff(payload, "--project", str(self.project))
                self.assert_handoff_error(result, reason)
                self.assertFalse(self.default_root.exists())

    def test_export_handoff_rejects_removed_options(self) -> None:
        for arguments in (("--id", "20260903T120000Z-12345678"),
                          ("--state-root", str(self.root))):
            with self.subTest(arguments=arguments):
                result = self.run_handoff(b"# handoff\n", "--project", str(self.project), *arguments)
                self.assertNotEqual(0, result.returncode)
                self.assertEqual(b"", result.stdout)
                self.assertIn(b"unrecognized arguments", result.stderr)
                self.assertFalse(self.default_root.exists())

    def test_export_rejects_markdown_exception_in_ignored_directory(self) -> None:
        (self.project / ".gitignore").write_text("/.tmp/handoffs/*\n!/.tmp/handoffs/*.md\n")
        result = self.run_handoff(b"private", "--project", str(self.project))
        self.assert_handoff_error(result, "ignor")
        self.assertFalse(list(self.default_root.glob("*.md")))

    def test_migration_checks_actual_collision_destination(self) -> None:
        source = self.root / "handoffs" / ("a" * 32 + ".md")
        source.parent.mkdir(parents=True)
        source.write_bytes(b"private")
        self.default_root.mkdir(parents=True)
        occupied = self.default_root / source.name
        occupied.write_bytes(b"keep")
        (self.project / ".gitignore").write_text(
            "/.agent-state/\n/.tmp/handoffs/*\n!/.tmp/handoffs/legacy-*.md\n"
        )
        with self.assertRaisesRegex(private_work_state.StateError, "ignor"):
            private_work_state.prepare_default_store(self.project)
        self.assertEqual(b"private", source.read_bytes())
        self.assertEqual(b"keep", occupied.read_bytes())
        self.assertFalse((self.default_root / f"legacy-{source.name}").exists())

    def test_recovery_rejects_exposed_files_before_publication(self) -> None:
        for folder, pattern in (("records", "*.json"), ("extensions", "*.json"),
                                ("staging", "*.core"), ("staging", ".*.core.*"), ("staging", "*.commit")):
            with self.subTest(folder=folder, pattern=pattern):
                (self.project / ".gitignore").write_text(
                    f"/.agent-state/*\n!/.agent-state/{folder}/\n/.agent-state/{folder}/*\n"
                    f"!/.agent-state/{folder}/{pattern}\n"
                )
                with self.assertRaisesRegex(private_work_state.StateError, "ignor"):
                    self.create()
                self.assertFalse(list(self.root.glob("*/*.json")))
                self.assertFalse(list((self.root / folder).glob(pattern)))

    def test_custom_prune_does_not_consult_module_legacy_store(self) -> None:
        module = self.project / "module"
        module.mkdir()
        (self.project / ".gitignore").write_text("/module/.tmp/\n")
        self.root = module / ".tmp" / "handoffs"
        self.make_directory_link(module / ".agent-state", self.base)
        record = self.create()
        terminal = private_work_state.cancel_record(self.root, record["id"], expected_revision=1)
        with private_work_state.state_lock(self.root, recover=False):
            self.assertEqual([record["id"]], private_work_state.prune_completed(
                self.root, record_id=record["id"], expected_revision=terminal["revision"]))

    def test_migration_rechecks_both_destinations_before_retiring_legacy_extension(self) -> None:
        record = self.create()
        name = f"{record['id']}.json"
        for folder in ("records", "extensions"):
            (self.default_root / folder).mkdir(parents=True)
            os.link(self.root / folder / name, self.default_root / folder / name)
        (self.root / "records" / name).unlink()
        source = self.root / "extensions" / name
        before = source.read_bytes()
        for folder in ("records", "extensions"):
            with self.subTest(folder=folder):
                (self.project / ".gitignore").write_text(
                    f"/.agent-state/\n/.tmp/handoffs/*\n!/.tmp/handoffs/{folder}/\n")
                with self.assertRaisesRegex(private_work_state.StateError, "ignor"):
                    private_work_state.prepare_default_store(self.project)
                self.assertEqual(before, source.read_bytes())

    def test_json_migration_rejects_exposed_core_before_linking_extension(self) -> None:
        record = self.create()
        originals = {self.root / folder / f"{record['id']}.json" for folder in ("records", "extensions")}
        before = {path: path.read_bytes() for path in originals}
        (self.project / ".gitignore").write_text(
            "/.agent-state/\n/.tmp/handoffs/*\n!/.tmp/handoffs/records/\n"
        )
        with self.assertRaisesRegex(private_work_state.StateError, "ignor"):
            private_work_state.prepare_default_store(self.project)
        self.assertFalse(list(self.default_root.glob("*/*.json")))
        self.assertEqual(before, {path: path.read_bytes() for path in originals})

    def test_export_handoff_rejects_unignored_or_tracked_default(self) -> None:
        (self.project / ".gitignore").write_text("", encoding="utf-8")
        result = self.run_handoff(b"# handoff\n", "--project", str(self.project))
        self.assert_handoff_error(result, r"ignor")
        self.assertFalse(self.default_root.exists())

        (self.project / ".gitignore").write_text("/.tmp/handoffs/\n", encoding="utf-8")
        self.default_root.mkdir(parents=True)
        tracked = self.default_root / "tracked.md"
        tracked.write_bytes(b"tracked\n")
        self.git(self.project, "add", "--force", "--", ".tmp/handoffs/tracked.md")
        result = self.run_handoff(b"# handoff\n", "--project", str(self.project))
        self.assert_handoff_error(result, r"track")
        self.assertEqual(b"tracked\n", tracked.read_bytes())
        self.assertEqual([tracked], list(self.default_root.iterdir()))

    def test_export_handoff_rejects_unsafe_default_without_writes(self) -> None:
        target = self.base / "outside"
        target.mkdir()
        self.make_directory_link(self.project / ".tmp", target)
        result = self.run_handoff(b"# handoff\n", "--project", str(self.project))
        self.assert_handoff_error(result, r"reparse|link")
        self.assertEqual([], list(target.iterdir()))

    def test_export_handoff_simultaneous_exports_are_independent(self) -> None:
        barrier = Barrier(2)
        payloads = (b"# First handoff\n", b"# Second handoff\n")

        def export(payload: bytes) -> subprocess.CompletedProcess[bytes]:
            barrier.wait()
            return self.run_handoff(payload, "--project", str(self.project))

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(export, payloads))
        paths = []
        for payload, result in zip(payloads, results):
            self.assertEqual(0, result.returncode, result.stderr)
            path = Path(json.loads(result.stdout)["result"]["path"])
            self.assertEqual(self.default_root, path.parent)
            self.assertEqual(payload, path.read_bytes())
            paths.append(path)
        self.assertNotEqual(*paths)

    def test_export_handoff_simultaneous_uuid_collision_has_one_winner(self) -> None:
        barrier = Barrier(2)
        handoff_id = "0123456789abcdef0123456789abcdef"
        payloads = (b"# First handoff\n", b"# Second handoff\n")

        def export(payload: bytes):
            barrier.wait()
            try:
                return private_work_state.export_handoff(self.project, payload)
            except private_work_state.StateError as exc:
                return exc

        with mock.patch.object(private_work_state.uuid, "uuid4") as generate:
            generate.return_value.hex = handoff_id
            with ThreadPoolExecutor(max_workers=2) as executor:
                results = list(executor.map(export, payloads))
        winners = [index for index, result in enumerate(results) if isinstance(result, dict)]
        self.assertEqual(1, len(winners), results)
        self.assertIsInstance(results[1 - winners[0]], private_work_state.StateError)
        destination = self.default_root / f"{handoff_id}.md"
        self.assertEqual(payloads[winners[0]], destination.read_bytes())
        self.assertEqual([destination], list(self.default_root.iterdir()))

    def test_cli_never_infers_project_from_cwd(self) -> None:
        record_id = "20260903T120000Z-12345678"
        commands = (
            ["show", record_id], ["list"], ["prune"],
            ["update", record_id, "--expected-revision", "1", "--next-action", "x"],
            ["complete", record_id, "--expected-revision", "1"],
            ["cancel", record_id, "--expected-revision", "1"],
        )
        for command in commands:
            with self.subTest(command=command):
                error = io.StringIO()
                with redirect_stderr(error), self.assertRaises(SystemExit) as raised:
                    private_work_state.main(command)
                self.assertEqual(2, raised.exception.code)
                self.assertIn("Default recovery storage requires --project", error.getvalue())
        self.assertFalse(self.root.exists())

    def test_create_and_current_require_project_even_with_explicit_root(self) -> None:
        for command in (
            ["current"],
            ["create", "--goal", "x", "--scope", "x", "--next-action", "x"],
        ):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
                private_work_state.main([*command, "--state-root", str(self.root)])
            self.assertEqual(2, raised.exception.code)
        self.assertFalse(self.root.exists())

    def test_explicit_root_does_not_bypass_project_validation(self) -> None:
        error = io.StringIO()
        with redirect_stderr(error):
            self.assertEqual(2, private_work_state.main([
                "list", "--state-root", str(self.root),
                "--project", str(self.base / "missing"),
            ]))
        self.assertIn("Project path is not a directory", error.getvalue())
        self.assertFalse(self.root.exists())

    def test_unignored_mutations_and_existing_reads_fail_without_changes(self) -> None:
        (self.project / ".gitignore").write_text("", encoding="utf-8")
        with self.assertRaisesRegex(private_work_state.StateError, "ignored"):
            self.create()
        with self.assertRaisesRegex(private_work_state.StateError, "ignored"):
            with private_work_state.state_lock(self.root):
                self.fail("Unsafe store lock acquired")
        self.assertFalse(self.root.exists())
        self.root.mkdir()
        before = list(self.root.iterdir())
        with self.assertRaisesRegex(private_work_state.StateError, "ignored"):
            private_work_state.list_records(self.root, persist=False)
        self.assertEqual(before, list(self.root.iterdir()))

    def test_direct_create_rejects_unsafe_project_containment_before_writing(self) -> None:
        self.root = self.project
        before = sorted(self.project.iterdir())
        with self.assertRaises(private_work_state.StateError):
            self.create()
        self.assertEqual(before, sorted(self.project.iterdir()))

    def test_existing_mutators_recheck_root_before_any_persistence(self) -> None:
        record = self.create()
        before = {p.relative_to(self.root): p.read_bytes()
                  for p in self.root.rglob("*") if p.is_file()}
        (self.project / ".gitignore").write_text("", encoding="utf-8")
        operations = (
            lambda: private_work_state.update_record(
                self.root, record["id"], expected_revision=1, next_action="changed"),
            lambda: private_work_state.complete_record(self.root, record["id"], expected_revision=1),
            lambda: private_work_state.cancel_record(self.root, record["id"], expected_revision=1),
            lambda: private_work_state.prune_completed(self.root),
        )
        for operation in operations:
            with self.assertRaisesRegex(private_work_state.StateError, "ignored"):
                operation()
        self.assertEqual(before, {p.relative_to(self.root): p.read_bytes()
                                 for p in self.root.rglob("*") if p.is_file()})

    def test_indexed_deleted_descendants_are_rejected(self) -> None:
        self.root.mkdir()
        tracked = self.root / "secret.json"
        tracked.write_text("private", encoding="utf-8")
        self.git(self.project, "add", "--force", "--", ".agent-state/secret.json")
        tracked.unlink()
        with self.assertRaisesRegex(private_work_state.StateError, "tracked"):
            private_work_state.assert_writable_state_root(self.root)
        self.assertEqual([], list(self.root.iterdir()))

    def test_indexed_root_file_is_rejected_even_when_deleted(self) -> None:
        self.root.write_text("indexed root", encoding="utf-8")
        self.git(self.project, "add", "--force", "--", ".agent-state")
        self.root.unlink()
        with self.assertRaisesRegex(private_work_state.StateError, "tracked"):
            private_work_state.assert_writable_state_root(self.root)
        self.assertFalse(self.root.exists())

    def test_literal_root_pathspec_does_not_match_neighbor(self) -> None:
        special = self.project / "state[1]"
        neighbor = self.project / "state1"
        neighbor.mkdir()
        (neighbor / "tracked").write_text("public", encoding="utf-8")
        self.git(self.project, "add", "--", "state1/tracked")
        (self.project / ".gitignore").write_text("/state[[]1]/\n", encoding="utf-8")
        private_work_state.assert_writable_state_root(special, self.project)
        self.assertFalse(special.exists())

    def test_file_only_ignore_is_not_a_directory_boundary(self) -> None:
        (self.project / ".gitignore").write_text("/.agent-state/*.json\n", encoding="utf-8")
        with self.assertRaisesRegex(private_work_state.StateError, "ignored"):
            private_work_state.assert_writable_state_root(self.root)
        self.assertFalse(self.root.exists())

    def test_outer_ignore_does_not_replace_nested_worktree_rules(self) -> None:
        nested = self.root / "nested"
        nested.mkdir(parents=True)
        self.git(nested, "init", "--quiet")
        destination = nested / ".agent-state"
        with self.assertRaisesRegex(private_work_state.StateError, "ignored"):
            private_work_state.assert_writable_state_root(destination, nested)
        self.assertFalse(destination.exists())
        (nested / ".gitignore").write_text("/.agent-state/\n", encoding="utf-8")
        private_work_state.assert_writable_state_root(destination, nested)
        self.assertFalse(destination.exists())

    def test_malformed_nested_git_metadata_never_falls_back_to_outer_ignore(self) -> None:
        nested = self.root / "nested"
        nested.mkdir(parents=True)
        (nested / ".git").write_text("not Git metadata", encoding="utf-8")
        destination = nested / "recovery"
        with self.assertRaises(private_work_state.StateError):
            private_work_state.assert_writable_state_root(destination)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(2, private_work_state.main(["list", "--state-root", str(destination)]))
        self.assertFalse(destination.exists())

    def test_dangling_and_linked_git_markers_are_rejected_lexically(self) -> None:
        for name, dangling in (("dangling", True), ("linked", False)):
            with self.subTest(name=name):
                nested = self.root / name
                nested.mkdir(parents=True)
                marker = nested / ".git"
                target = self.base / f"{name}-target"
                if dangling:
                    try:
                        marker.symlink_to(target, target_is_directory=True)
                    except OSError as exc:
                        self.skipTest(f"Cannot create symlink: {exc}")
                    self.addCleanup(marker.unlink, missing_ok=True)
                else:
                    target.mkdir()
                    self.make_directory_link(marker, target)
                with self.assertRaisesRegex(private_work_state.StateError, "reparse-point"):
                    private_work_state.default_state_root(nested)
                with self.assertRaisesRegex(private_work_state.StateError, "reparse-point"):
                    private_work_state.assert_writable_state_root(nested / "recovery")

    def test_git_command_failures_cannot_be_confused_with_empty_success(self) -> None:
        identity = private_work_state._repo_identity()
        real_run = identity.subprocess.run
        for command in ("rev-parse", "check-ignore", "ls-files"):
            for failure in (subprocess.CompletedProcess([], 128, "", "failed"),
                            FileNotFoundError("git unavailable"),
                            subprocess.TimeoutExpired("git", 5)):
                with self.subTest(command=command, failure=type(failure).__name__):
                    def fail_selected(arguments, **kwargs):
                        if command in arguments:
                            if isinstance(failure, Exception):
                                raise failure
                            return failure
                        return real_run(arguments, **kwargs)
                    with mock.patch.object(identity.subprocess, "run", side_effect=fail_selected):
                        with self.assertRaises(identity.IdentityError):
                            identity.assert_ignored_untracked(self.root)
                    self.assertFalse(self.root.exists())

    def test_shared_safety_isolates_git_environment_and_uses_literal_arguments(self) -> None:
        identity = private_work_state._repo_identity()
        real_run = identity.subprocess.run
        with mock.patch.dict(os.environ, {
            "GIT_DIR": str(self.base / "bogus"), "GIT_WORK_TREE": str(self.base),
            "GIT_INDEX_FILE": str(self.base / "bogus-index"),
        }), mock.patch.object(identity.subprocess, "run", wraps=real_run) as run:
            identity.assert_ignored_untracked(self.root)
        for call in run.call_args_list:
            self.assertNotIn("GIT_DIR", call.kwargs["env"])
            self.assertNotIn("GIT_WORK_TREE", call.kwargs["env"])
            self.assertNotIn("GIT_INDEX_FILE", call.kwargs["env"])
        arguments = [call.args[0] for call in run.call_args_list]
        self.assertTrue(any(args[-2:] == ["--", ".agent-state/"] for args in arguments))
        self.assertTrue(any(args[-2:] == ["--", ":(literal).agent-state"] for args in arguments))
        self.assertFalse(self.root.exists())

    def test_non_git_safety_unit_branch_never_requires_git_binary(self) -> None:
        identity = private_work_state._repo_identity()
        # Explicitly unit-test discovery's non-Git result; source-local temp is Git-contained.
        with mock.patch.object(identity, "git_toplevel", return_value=None), mock.patch.object(
            identity.subprocess, "run", side_effect=FileNotFoundError("git")
        ) as run:
            identity.assert_ignored_untracked(self.base / "missing")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
