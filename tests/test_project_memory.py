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
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "src" / "codex" / "skills" / "project-memory" / "scripts" / "project_memory.py"
SPEC = importlib.util.spec_from_file_location("project_memory", HELPER)
assert SPEC and SPEC.loader
project_memory = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = project_memory
SPEC.loader.exec_module(project_memory)


class ProjectMemoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "private-project-memory"
        self.project = self.base / "project"
        self.project.mkdir()
        subprocess.check_call(
            ["git", "init", "-b", "main", str(self.project)], stdout=subprocess.DEVNULL
        )
        (self.project / "AGENTS.md").write_text("Current project contract\n", encoding="utf-8")
        decisions = self.project / "docs" / "decisions"
        decisions.mkdir(parents=True)
        (decisions / "api-compatibility.md").write_text("Omit optional fields.\n", encoding="utf-8")
        self.now = datetime(2026, 9, 3, 14, 0, tzinfo=UTC)

    def register(self, **overrides: object) -> dict[str, object]:
        values: dict[str, object] = {
            "kind": "current_contract",
            "topic": "API compatibility",
            "source": "AGENTS.md",
            "scope": "All public API changes",
            "keywords": ["api", "compatibility", "optional fields"],
            "anchor": "Current project contract",
            "now": self.now,
        }
        values.update(overrides)
        return project_memory.register_entry(self.root, self.project, **values)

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

    def test_register_stores_only_pointer_metadata_and_searches_current_entries(self) -> None:
        registered = self.register()
        key = project_memory.project_key(self.project)
        serialized = (self.root / "indexes" / f"{key}.json").read_text(encoding="utf-8")

        self.assertNotIn(str(self.project), serialized)
        self.assertNotIn("Current project contract\n", serialized)
        self.assertTrue(registered["created"])
        result = project_memory.search_index(self.root, self.project, "API optional fields", now=self.now)
        self.assertEqual("matches", result["outcome"])
        self.assertEqual("AGENTS.md", result["results"][0]["source"])

    def test_re_register_replaces_the_same_entry_without_growth(self) -> None:
        first = self.register()
        second = self.register(scope="Public and partner API changes")

        self.assertEqual(first["entry"]["id"], second["entry"]["id"])
        self.assertFalse(second["created"])
        self.assertEqual(1, second["entry_count"])
        listing = project_memory.list_entries(self.root, self.project)
        self.assertEqual("Public and partner API changes", listing["entries"][0]["scope"])

    def test_no_index_and_no_relevant_records_are_distinct(self) -> None:
        no_index = project_memory.search_index(self.root, self.project, "anything", now=self.now)
        self.assertEqual("no_index", no_index["outcome"])

        self.register()
        no_match = project_memory.search_index(self.root, self.project, "database migration", now=self.now)
        self.assertEqual("no_relevant_records", no_match["outcome"])

    def test_malformed_entry_types_return_controlled_errors_without_writes(self) -> None:
        self.register()
        path = self.root / "indexes" / f"{project_memory.project_key(self.project)}.json"
        index = json.loads(path.read_text(encoding="utf-8"))
        for field, invalid in (
            ("kind", []), ("status", {}), ("source_base", []),
            ("keywords", [42]), ("keywords", [None]), ("keywords", ["api", False]),
        ):
            with self.subTest(field=field, invalid=invalid):
                damaged = json.loads(json.dumps(index))
                damaged["entries"][0][field] = invalid
                path.write_text(json.dumps(damaged), encoding="utf-8")
                before = path.read_bytes()
                output, error = io.StringIO(), io.StringIO()
                with redirect_stdout(output), redirect_stderr(error):
                    code = project_memory.main(
                        ["list", "--state-root", str(self.root), "--project", str(self.project)]
                    )
                self.assertEqual(2, code)
                self.assertEqual("", output.getvalue())
                self.assertEqual("error", json.loads(error.getvalue())["status"])
                self.assertEqual(before, path.read_bytes())

    def test_malformed_keyword_containers_return_cli_errors_without_writes(self) -> None:
        self.register()
        path = self.root / "indexes" / f"{project_memory.project_key(self.project)}.json"
        index = json.loads(path.read_text(encoding="utf-8"))
        invalid_values = (42, "api", {"api": True}, False, 0, None, True, 1.5, "", {})
        commands = (("list",), ("search", "--query", "api"), ("audit",))
        for invalid in invalid_values:
            for command in commands:
                with self.subTest(invalid=invalid, command=command):
                    damaged = json.loads(json.dumps(index))
                    damaged["entries"][0]["keywords"] = invalid
                    path.write_bytes(json.dumps(damaged).encode("utf-8"))
                    before = {
                        file.relative_to(self.base): file.read_bytes()
                        for file in self.base.rglob("*") if file.is_file()
                    }
                    result = subprocess.run(
                        [sys.executable, "-B", str(HELPER), *command,
                         "--state-root", str(self.root), "--project", str(self.project)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(2, result.returncode, result.stderr)
                    self.assertEqual("", result.stdout)
                    self.assertNotIn("Traceback", result.stderr)
                    error = json.loads(result.stderr)
                    self.assertEqual("error", error["status"])
                    self.assertIn("keywords", error["error"])
                    after = {
                        file.relative_to(self.base): file.read_bytes()
                        for file in self.base.rglob("*") if file.is_file()
                    }
                    self.assertEqual(before, after)

    def test_empty_keyword_list_remains_valid(self) -> None:
        registered = self.register(keywords=[])
        self.assertEqual([], registered["entry"]["keywords"])
        listing = project_memory.list_entries(self.root, self.project)
        self.assertEqual([], listing["entries"][0]["keywords"])

    def test_non_success_outcomes_carry_an_actionable_hint(self) -> None:
        empty = project_memory.search_index(self.root, self.project, "anything", now=self.now)
        self.assertIn("seed --project", empty["hint"])
        self.assertEqual("no_index", project_memory.list_entries(self.root, self.project)["outcome"])
        self.assertIn("seed --project", project_memory.list_entries(self.root, self.project)["hint"])

        self.register()
        matched = project_memory.search_index(self.root, self.project, "partner API", now=self.now)
        self.assertEqual("matches", matched["outcome"])
        self.assertIsNone(matched["hint"])

        unmatched = project_memory.search_index(self.root, self.project, "database migration", now=self.now)
        self.assertEqual("no_relevant_records", unmatched["outcome"])
        self.assertIn("authority directly", unmatched["hint"])
        self.assertNotIn("seed --project", unmatched["hint"])

    def test_inflected_query_terms_match_lexically(self) -> None:
        self.register()
        for query in ("APIs", "compatibilities"):
            with self.subTest(query=query):
                result = project_memory.search_index(self.root, self.project, query, now=self.now)
                self.assertEqual("matches", result["outcome"])
        # Retrieval stays lexical: a paraphrase with no shared term does not match.
        unmatched = project_memory.search_index(self.root, self.project, "unrelated topic", now=self.now)
        self.assertEqual("no_relevant_records", unmatched["outcome"])

    def test_search_rejects_anchor_substrings_but_accepts_an_explicit_source_path(self) -> None:
        frontend = self.project / "docs" / "frontend-index.md"
        frontend.write_text("Frontend release contract.\n", encoding="utf-8")
        self.register(
            topic="Frontend release",
            source="docs/frontend-index.md",
            scope="Vue management UI",
            keywords=["vue", "browser"],
            anchor="Guidelines Index",
        )

        unrelated = project_memory.search_index(self.root, self.project, "index age", now=self.now)
        self.assertEqual("no_relevant_records", unrelated["outcome"])

        path_match = project_memory.search_index(self.root, self.project, "docs/frontend-index.md", now=self.now)
        self.assertEqual("matches", path_match["outcome"])
        self.assertEqual("docs/frontend-index.md", path_match["results"][0]["source"])

    def test_search_score_is_stable_across_hash_seeds_and_field_boundaries(self) -> None:
        entry = {
            "topic": "unrelated alpha",
            "keywords": ["noise"],
            "anchor": "",
            "scope": "beta scope",
            "source": "docs/x.md",
        }
        code = (
            "import runpy; "
            f"module=runpy.run_path({str(HELPER)!r}); "
            f"entry={entry!r}; "
            "print(module['_score'](entry, 'alpha beta'))"
        )
        scores: list[str] = []
        for seed in ("1", "5", "11"):
            environment = {**os.environ, "PYTHONHASHSEED": seed}
            result = subprocess.run(
                [sys.executable, "-B", "-c", code],
                capture_output=True,
                text=True,
                env=environment,
                check=False,
            )
            self.assertEqual(0, result.returncode, result.stderr)
            scores.append(result.stdout.strip())
        self.assertEqual(["8", "8", "8"], scores)

    def test_search_matches_registered_chinese_keywords_inside_a_natural_query(self) -> None:
        self.register(
            topic="规则执行合同",
            scope="年龄证据与违规判断",
            keywords=["年龄", "缺失年龄", "证据不足"],
        )

        result = project_memory.search_index(
            self.root,
            self.project,
            "年龄缺失时是否能判定违规",
            now=self.now,
        )

        self.assertEqual("matches", result["outcome"])
        self.assertEqual("规则执行合同", result["results"][0]["topic"])

    def test_retired_entries_are_excluded_from_normal_search(self) -> None:
        registered = self.register()
        entry_id = registered["entry"]["id"]
        project_memory.retire_entry(
            self.root,
            self.project,
            entry_id,
            status="historical",
            now=self.now,
        )

        result = project_memory.search_index(self.root, self.project, "API compatibility", now=self.now)
        self.assertEqual("no_relevant_records", result["outcome"])
        self.assertEqual([], project_memory.list_entries(self.root, self.project)["entries"])
        self.assertEqual(1, len(project_memory.list_entries(self.root, self.project, include_inactive=True)["entries"]))

    def test_missing_matching_source_is_a_retrieval_failure(self) -> None:
        self.register()
        second = self.project / "docs" / "decisions" / "api-compatibility.md"
        self.register(
            topic="Optional field omission",
            source="docs/decisions/api-compatibility.md",
            scope="API responses",
            keywords=["omit", "optional"],
            anchor="Omit optional fields.",
        )
        (self.project / "AGENTS.md").unlink()

        result = project_memory.search_index(self.root, self.project, "API compatibility", now=self.now)
        self.assertEqual("matches", result["outcome"])
        self.assertTrue(result["degraded"])
        self.assertEqual(1, len(result["stale_pointers"]))
        self.assertEqual("docs/decisions/api-compatibility.md", result["results"][0]["source"])
        self.assertIn("incomplete", result["hint"])
        second.unlink()
        empty = project_memory.search_index(self.root, self.project, "API compatibility", now=self.now)
        self.assertEqual("degraded", empty["outcome"])
        self.assertEqual([], empty["results"])
        self.assertIn("incomplete", empty["hint"])
        audit = project_memory.audit_index(self.root, self.project)
        self.assertEqual("issues", audit["outcome"])
        self.assertIn("Repair or retire", audit["hint"])
        self.assertGreaterEqual(len(audit["issues"]), 1)

    def test_seed_previews_authority_files_and_skips_task_history(self) -> None:
        trellis = self.project / ".trellis" / "tasks"
        trellis.mkdir(parents=True)
        (trellis / "old-task.md").write_text("# Old task journal\n", encoding="utf-8")
        (self.project / "README.md").write_text("# Product readme\n", encoding="utf-8")
        preview = project_memory.seed_index(self.root, self.project)
        sources = {item["source"] for item in preview["candidates"]}
        self.assertEqual("preview", preview["outcome"])
        self.assertIn("AGENTS.md", sources)
        self.assertIn("docs/decisions/api-compatibility.md", sources)
        self.assertNotIn("README.md", sources)
        self.assertFalse(any("trellis" in item["source"].casefold() for item in preview["candidates"]))
        self.assertFalse((self.root / "indexes").exists())

        applied = project_memory.seed_index(self.root, self.project, apply=True, now=self.now)
        self.assertEqual("seeded", applied["outcome"])
        self.assertGreaterEqual(len(applied["registered"]), 2)
        second = project_memory.seed_index(self.root, self.project, apply=True, now=self.now)
        self.assertEqual([], second["registered"])
        found = project_memory.search_index(self.root, self.project, "API compatibility")
        self.assertEqual("matches", found["outcome"])

    def seed_candidate(self, name: str, text: str) -> dict[str, object]:
        contracts = self.project / "docs" / "contracts"
        contracts.mkdir(parents=True, exist_ok=True)
        (contracts / name).write_text(text, encoding="utf-8")
        preview = project_memory.seed_index(self.root, self.project)
        return next(
            item for item in preview["candidates"] if item["source"] == f"docs/contracts/{name}"
        )

    def test_seed_keywords_drop_duplicate_and_oversized_heading_tokens(self) -> None:
        duplicate = self.seed_candidate("dup.md", "# API api Compatibility API rules\n")
        self.assertEqual("API api Compatibility API rules", duplicate["topic"])
        self.assertEqual(["api", "compatibility", "rules"], duplicate["keywords"])

        long_token = "x" * 81
        oversized = self.seed_candidate("long-token.md", f"# {long_token} retention\n")
        self.assertEqual(["retention"], oversized["keywords"])
        only_oversized = self.seed_candidate("only-token.md", f"# {long_token}\n")
        self.assertEqual([], only_oversized["keywords"])

        applied = project_memory.seed_index(self.root, self.project, apply=True, now=self.now)
        self.assertEqual("seeded", applied["outcome"])
        self.assertEqual("valid", project_memory.audit_index(self.root, self.project)["outcome"])
        found = project_memory.search_index(self.root, self.project, "retention", now=self.now)
        self.assertEqual("docs/contracts/long-token.md", found["results"][0]["source"])

    def test_seed_heading_beyond_anchor_limit_keeps_topic_and_skips_anchor(self) -> None:
        words = " ".join(f"clause{number}" for number in range(30))
        heading = f"Retention policy {words}"
        self.assertGreater(len(heading), project_memory.FIELD_LIMITS["anchor"])
        candidate = self.seed_candidate("retention.md", f"# {heading}\n\nBody.\n")
        self.assertEqual("", candidate["anchor"])
        self.assertEqual(heading[: project_memory.FIELD_LIMITS["topic"]].strip(), candidate["topic"])
        self.assertEqual(8, len(candidate["keywords"]))

        project_memory.seed_index(self.root, self.project, apply=True, now=self.now)
        audit = project_memory.audit_index(self.root, self.project)
        self.assertEqual("valid", audit["outcome"], audit["issues"])
        found = project_memory.search_index(self.root, self.project, "retention policy", now=self.now)
        self.assertEqual("matches", found["outcome"])
        self.assertEqual("docs/contracts/retention.md", found["results"][0]["source"])

    def test_seed_skips_whitespace_only_headings(self) -> None:
        later = self.seed_candidate("blank-first.md", "#   \n\n## Release gates\n")
        self.assertEqual("Release gates", later["topic"])
        self.assertEqual("Release gates", later["anchor"])
        fallback = self.seed_candidate("deploy-window.md", "#   \nNo headings here.\n")
        self.assertEqual("deploy window", fallback["topic"])
        self.assertEqual("", fallback["anchor"])

        applied = project_memory.seed_index(self.root, self.project, apply=True, now=self.now)
        self.assertEqual("seeded", applied["outcome"])
        self.assertEqual("valid", project_memory.audit_index(self.root, self.project)["outcome"])

    def test_seed_apply_writes_nothing_when_any_candidate_fails(self) -> None:
        self.seed_candidate("zz-broken.md", "# Broken pointer\n")
        original = project_memory._store_source

        def failing_store_source(project: Path, source: str) -> tuple[str, str]:
            if source.endswith("zz-broken.md"):
                raise project_memory.MemoryIndexError("simulated invalid candidate")
            return original(project, source)

        with mock.patch.object(project_memory, "_store_source", side_effect=failing_store_source):
            with self.assertRaisesRegex(project_memory.MemoryIndexError, "simulated"):
                project_memory.seed_index(self.root, self.project, apply=True, now=self.now)
        self.assertFalse((self.root / "indexes").exists())

        previous_entries = project_memory.MAX_ENTRIES
        project_memory.MAX_ENTRIES = 1
        self.addCleanup(setattr, project_memory, "MAX_ENTRIES", previous_entries)
        with self.assertRaisesRegex(project_memory.MemoryIndexError, "exceeds 1 entries"):
            project_memory.seed_index(self.root, self.project, apply=True, now=self.now)
        self.assertFalse((self.root / "indexes").exists())

    def test_symlinked_project_path_is_refused(self) -> None:
        link = self.base / "linked-project"
        self.make_directory_link(link, self.project)

        with self.assertRaisesRegex(project_memory.MemoryIndexError, "reparse-point project path"):
            project_memory.search_index(self.root, link, "API compatibility", now=self.now)
        with self.assertRaisesRegex(project_memory.MemoryIndexError, "reparse-point project path"):
            project_memory.register_entry(
                self.root,
                link,
                kind="current_contract",
                topic="API compatibility",
                source="AGENTS.md",
                scope="All public API changes",
                now=self.now,
            )
        self.assertFalse(self.root.exists())

    def test_source_must_be_a_normal_file_inside_the_project(self) -> None:
        outside = self.base / "outside.md"
        outside.write_text("outside\n", encoding="utf-8")

        with self.assertRaisesRegex(project_memory.MemoryIndexError, "Unsafe project-relative source"):
            self.register(source="../outside.md")
        with self.assertRaisesRegex(project_memory.MemoryIndexError, "not a normal file"):
            self.register(source="missing.md")

    def test_entry_count_and_store_capacity_are_bounded(self) -> None:
        previous_entries = project_memory.MAX_ENTRIES
        project_memory.MAX_ENTRIES = 1
        self.addCleanup(setattr, project_memory, "MAX_ENTRIES", previous_entries)
        self.register()

        with self.assertRaisesRegex(project_memory.MemoryIndexError, "exceeds 1 entries"):
            self.register(
                kind="major_decision",
                topic="API decision rationale",
                source="docs/decisions/api-compatibility.md",
                anchor="",
            )

    def test_boolean_index_schema_version_is_not_accepted_as_version_one(self) -> None:
        self.register()
        key = project_memory.project_key(self.project)
        path = self.root / "indexes" / f"{key}.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["schema_version"] = True
        path.write_text(json.dumps(value), encoding="utf-8")

        with self.assertRaisesRegex(project_memory.MemoryIndexError, "Unsupported project-memory index"):
            project_memory.list_entries(self.root, self.project)

    def test_search_list_and_audit_do_not_write_state(self) -> None:
        no_index = project_memory.search_index(self.root, self.project, "secret query phrase", now=self.now)
        self.assertEqual("no_index", no_index["outcome"])
        self.assertFalse(self.root.exists())

        self.register()
        before = {
            path.relative_to(self.root).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in self.root.rglob("*")
            if path.is_file()
        }
        project_memory.search_index(self.root, self.project, "api", now=self.now)
        project_memory.list_entries(self.root, self.project)
        project_memory.audit_index(self.root, self.project)
        after = {
            path.relative_to(self.root).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in self.root.rglob("*")
            if path.is_file()
        }

        self.assertEqual(before, after)
        self.assertFalse((self.root / "metrics").exists())

    def test_ascii_keyword_matching_uses_boundaries(self) -> None:
        self.register(keywords=["api"])

        unrelated = project_memory.search_index(self.root, self.project, "capital allocation", now=self.now)
        related = project_memory.search_index(self.root, self.project, "public API change", now=self.now)

        self.assertEqual("no_relevant_records", unrelated["outcome"])
        self.assertEqual("matches", related["outcome"])

    def test_invalid_timestamps_and_extra_fields_are_retrieval_failures(self) -> None:
        self.register()
        key = project_memory.project_key(self.project)
        path = self.root / "indexes" / f"{key}.json"
        original = json.loads(path.read_text(encoding="utf-8"))

        for mutate in (
            lambda value: value.update(updated_at="not-a-time"),
            lambda value: value["entries"][0].update(updated_at="not-a-time"),
            lambda value: value.update(prompt="must not survive"),
            lambda value: value["entries"][0].update(summary="must not survive"),
        ):
            value = json.loads(json.dumps(original))
            mutate(value)
            path.write_text(json.dumps(value), encoding="utf-8")
            error = io.StringIO()
            with redirect_stderr(error):
                code = project_memory.main(
                    ["search", "--state-root", str(self.root), "--project", str(self.project), "--query", "api"]
                )
            self.assertEqual(2, code)
            self.assertEqual("error", json.loads(error.getvalue())["status"])

    def test_module_cannot_store_memory_anywhere_in_target_checkout(self) -> None:
        module = self.project / "services" / "api"
        module.mkdir(parents=True)
        (self.project / ".gitignore").write_text("/.tmp/\n", encoding="utf-8")
        for root in (self.project, self.project / ".tmp" / "memory", module / ".memory"):
            with self.subTest(root=root):
                with self.assertRaisesRegex(project_memory.MemoryIndexError, "outside the project"):
                    project_memory.validate_state_root(root, module)
        self.assertFalse((self.project / ".tmp").exists())

    def test_unrelated_checkout_cache_requires_ignored_untracked_boundary(self) -> None:
        checkout = self.base / "cache-checkout"
        subprocess.check_call(["git", "init", str(checkout)], stdout=subprocess.DEVNULL)
        cache = checkout / ".cache"
        with self.assertRaises(project_memory.MemoryIndexError):
            project_memory.validate_state_root(cache, self.project)
        self.assertFalse(cache.exists())
        (checkout / ".gitignore").write_text("/.cache/\n", encoding="utf-8")
        self.assertEqual(cache, project_memory.validate_state_root(cache, self.project))
        self.assertEqual("no_index", project_memory.list_entries(cache, self.project)["outcome"])
        self.assertFalse(cache.exists())
        cache.mkdir()
        tracked = cache / "private.json"
        tracked.write_bytes(b"private")
        subprocess.check_call(["git", "-C", str(checkout), "add", "-f", str(tracked)])
        tracked.unlink()
        with self.assertRaises(project_memory.MemoryIndexError):
            project_memory.validate_state_root(cache, self.project)
        self.assertFalse(tracked.exists())

    def test_malformed_cache_checkout_is_not_treated_as_non_git(self) -> None:
        checkout = self.base / "broken-checkout"
        (checkout / ".git").mkdir(parents=True)
        with self.assertRaises(project_memory.MemoryIndexError):
            project_memory.validate_state_root(checkout / "memory", self.project)
        self.assertFalse((checkout / "memory").exists())

    def test_state_root_reparse_point_or_reparse_ancestor_is_rejected(self) -> None:
        target = self.base / "redirected"
        target.mkdir()
        link = self.base / "linked-state"
        self.make_directory_link(link, target)

        with self.assertRaisesRegex(project_memory.MemoryIndexError, "reparse-point"):
            project_memory.validate_state_root(link, self.project)
        with self.assertRaisesRegex(project_memory.MemoryIndexError, "reparse-point"):
            project_memory.validate_state_root(link / "nested", self.project)

    def test_cli_returns_distinct_success_and_error_json(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            code = project_memory.main(
                [
                    "search",
                    "--state-root",
                    str(self.root),
                    "--project",
                    str(self.project),
                    "--query",
                    "existing decision",
                ]
            )
        self.assertEqual(0, code)
        self.assertEqual("no_index", json.loads(output.getvalue())["result"]["outcome"])

        error = io.StringIO()
        with redirect_stderr(error):
            code = project_memory.main(
                [
                    "search",
                    "--state-root",
                    str(self.project / ".memory"),
                    "--project",
                    str(self.project),
                    "--query",
                    "existing decision",
                ]
            )
        self.assertEqual(2, code)
        self.assertEqual("error", json.loads(error.getvalue())["status"])

    def test_default_root_uses_harness_home_override(self) -> None:
        previous = os.environ.get("PERSONAL_AGENT_HARNESS_HOME")
        os.environ["PERSONAL_AGENT_HARNESS_HOME"] = str(self.base / "home")
        self.addCleanup(self._restore_env, "PERSONAL_AGENT_HARNESS_HOME", previous)

        self.assertEqual(self.base / "home" / "project-memory", project_memory.default_state_root())

    def test_default_root_avoids_runtime_specific_windows_localappdata(self) -> None:
        harness_home = os.environ.pop("PERSONAL_AGENT_HARNESS_HOME", None)
        xdg_home = os.environ.pop("XDG_STATE_HOME", None)
        self.addCleanup(self._restore_env, "PERSONAL_AGENT_HARNESS_HOME", harness_home)
        self.addCleanup(self._restore_env, "XDG_STATE_HOME", xdg_home)

        with mock.patch.object(project_memory.Path, "home", return_value=self.base / "profile"):
            self.assertEqual(
                self.base / "profile" / ".local" / "state" / "personal-agent-harness" / "project-memory",
                project_memory.default_state_root(),
            )

    @staticmethod
    def _restore_env(name: str, value: str | None) -> None:
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value


if __name__ == "__main__":
    unittest.main()
