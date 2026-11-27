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
HELPER = ROOT / "src" / "codex" / "skills" / "project-adapter" / "scripts" / "project_adapter.py"
SPEC = importlib.util.spec_from_file_location("project_adapter", HELPER)
assert SPEC and SPEC.loader
project_adapter = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = project_adapter
SPEC.loader.exec_module(project_adapter)
LINKER_SPEC = importlib.util.spec_from_file_location(
    "project_adapter_linker",
    ROOT / "src/codex/skills/work-governance/scripts/link_identity.py",
)
assert LINKER_SPEC and LINKER_SPEC.loader
linker = importlib.util.module_from_spec(LINKER_SPEC)
LINKER_SPEC.loader.exec_module(linker)


class ProjectAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "private-adapters"
        self.project = self.base / "project"
        self.project.mkdir()
        subprocess.check_call(
            ["git", "init", "-b", "main", str(self.project)], stdout=subprocess.DEVNULL
        )
        (self.project / "AGENTS.md").write_text("Nearest project rules\n", encoding="utf-8")
        (self.project / "README.md").write_text("Private project name\n", encoding="utf-8")
        (self.project / "package.json").write_text(
            json.dumps(
                {
                    "name": "private-project-name",
                    "scripts": {
                        "test": "secret-test-command --token hidden",
                        "build": "secret-build-command",
                        "lint": "secret-lint-command",
                    },
                }
            ),
            encoding="utf-8",
        )
        self.now = datetime(2026, 9, 4, 3, 0, tzinfo=UTC)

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

    def profile_path(self, project: Path | None = None, explicit_id: str | None = None) -> Path:
        key, _ = project_adapter.stored_identity(self.root, project or self.project, explicit_id)
        return self.root / "profiles" / f"{key}.json"

    def test_discovery_is_private_bounded_and_does_not_modify_project(self) -> None:
        before = {path.relative_to(self.project).as_posix() for path in self.project.rglob("*")}
        result = project_adapter.discover(self.root, self.project, now=self.now)
        after = {path.relative_to(self.project).as_posix() for path in self.project.rglob("*")}
        serialized = self.profile_path().read_text(encoding="utf-8")
        profile = result["profile"]

        self.assertEqual(before, after)
        self.assertEqual("created", result["outcome"])
        self.assertEqual(["AGENTS.md", "README.md"], profile["authority_sources"])
        self.assertEqual(["package.json"], profile["build_sources"])
        self.assertEqual(["node"], profile["stacks"])
        self.assertEqual(
            [
                {"kind": "test", "argv": ["npm", "run", "test"], "source": "package.json"},
                {"kind": "build", "argv": ["npm", "run", "build"], "source": "package.json"},
                {"kind": "lint", "argv": ["npm", "run", "lint"], "source": "package.json"},
            ],
            profile["commands"],
        )
        self.assertNotIn(str(self.project), serialized)
        self.assertNotIn("private-project-name", serialized)
        self.assertNotIn("secret-test-command", serialized)
        self.assertNotIn("hidden", serialized)

    def test_repeat_discovery_replaces_one_profile_and_preserves_discovery_time(self) -> None:
        first = project_adapter.discover(self.root, self.project, now=self.now)
        later = self.now + timedelta(hours=1)
        second = project_adapter.discover(self.root, self.project, now=later)

        self.assertEqual("updated", second["outcome"])
        self.assertEqual(first["profile"]["discovered_at"], second["profile"]["discovered_at"])
        self.assertNotEqual(first["profile"]["updated_at"], second["profile"]["updated_at"])
        self.assertEqual(1, len(list((self.root / "profiles").glob("*.json"))))

    def test_show_no_adapter_and_stale_audit_are_distinct(self) -> None:
        self.assertEqual("no_adapter", project_adapter.show(self.root, self.project)["outcome"])
        self.assertFalse(self.root.exists())
        project_adapter.discover(self.root, self.project, now=self.now)
        before_show = {
            path.relative_to(self.root).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in self.root.rglob("*")
            if path.is_file()
        }
        self.assertEqual("profile", project_adapter.show(self.root, self.project)["outcome"])
        self.assertEqual("valid", project_adapter.audit(self.root, self.project)["outcome"])
        after_show = {
            path.relative_to(self.root).as_posix(): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in self.root.rglob("*")
            if path.is_file()
        }
        self.assertEqual(before_show, after_show)
        (self.project / "package.json").unlink()

        shown = project_adapter.show(self.root, self.project)
        audited = project_adapter.audit(self.root, self.project)

        self.assertEqual("profile", shown["outcome"])
        self.assertEqual("stale", audited["outcome"])
        self.assertIn("Build-source pointers are stale", audited["issues"])
        refreshed = project_adapter.discover(self.root, self.project, now=self.now + timedelta(hours=1))
        self.assertEqual([], refreshed["profile"]["build_sources"])
        self.assertEqual("valid", project_adapter.audit(self.root, self.project)["outcome"])

    def test_identity_uses_a_local_hash_and_does_not_merge_remotes(self) -> None:
        other = self.base / "other"
        other.mkdir()
        # Unit coverage: isolate non-Git discovery despite source-local TMPDIR.
        with mock.patch.object(project_adapter._repo_identity(), "git_toplevel", return_value=None), mock.patch.object(
            project_adapter,
            "_git_text",
            side_effect=lambda _p, *args: "SSH://Secret/Repo.git" if args[0] == "config" else None,
        ):
            first, first_kind = project_adapter.project_identity(self.project)
            second, second_kind = project_adapter.project_identity(other)
            again, _ = project_adapter.project_identity(self.project)
        self.assertEqual(first, again)
        self.assertNotEqual(first, second)
        self.assertEqual("local_path", first_kind)
        self.assertEqual(first_kind, second_kind)
        self.assertNotIn("Secret", first)

    def test_explicit_identity_is_not_stored(self) -> None:
        explicit_id = "customer-secret-project"
        result = project_adapter.discover(self.root, self.project, explicit_id=explicit_id, now=self.now)
        serialized = self.profile_path(explicit_id=explicit_id).read_text(encoding="utf-8")

        self.assertEqual("explicit", result["profile"]["identity_kind"])
        self.assertNotIn(explicit_id, serialized)

    def test_corrupt_profile_is_a_controlled_error_but_audit_reports_issues(self) -> None:
        project_adapter.discover(self.root, self.project, now=self.now)
        path = self.profile_path()
        value = json.loads(path.read_text(encoding="utf-8"))
        value["schema_version"] = True
        path.write_text(json.dumps(value), encoding="utf-8")

        with self.assertRaisesRegex(project_adapter.AdapterError, "Unsupported project-adapter schema"):
            project_adapter.show(self.root, self.project)
        audited = project_adapter.audit(self.root, self.project)
        self.assertEqual("issues", audited["outcome"])

        path.write_bytes(b"{")
        with self.assertRaisesRegex(project_adapter.AdapterError, "Cannot read project-adapter record"):
            project_adapter.discover(self.root, self.project, now=self.now)
        self.assertEqual(b"{", path.read_bytes())
        path.write_bytes(b"\xff")
        error = io.StringIO()
        with redirect_stderr(error):
            code = project_adapter.main(
                ["show", "--state-root", str(self.root), "--project", str(self.project)]
            )
        self.assertEqual(2, code)
        self.assertEqual("error", json.loads(error.getvalue())["status"])

    def test_malformed_profile_types_return_errors_without_modifying_the_cache(self) -> None:
        profile = project_adapter.discover(self.root, self.project, now=self.now)["profile"]
        path = self.profile_path()
        for changes in (
            {"identity_kind": []},
            {"authority_sources": [["AGENTS.md"]]},
            {"build_sources": [{"source": "package.json"}]},
            {"stacks": [[]]},
            {"commands": [{"kind": [], "argv": ["npm", "test"], "source": "package.json"}]},
        ):
            with self.subTest(changes=changes):
                path.write_text(json.dumps({**profile, **changes}), encoding="utf-8")
                before = path.read_bytes()
                output, error = io.StringIO(), io.StringIO()
                with redirect_stdout(output), redirect_stderr(error):
                    code = project_adapter.main(
                        ["show", "--state-root", str(self.root), "--project", str(self.project)]
                    )
                self.assertEqual(2, code)
                self.assertEqual("", output.getvalue())
                self.assertEqual("error", json.loads(error.getvalue())["status"])
                self.assertEqual("issues", project_adapter.audit(self.root, self.project)["outcome"])
                self.assertEqual(before, path.read_bytes())

    def test_legacy_root_commit_profile_needs_link_and_is_not_overwritten(self) -> None:
        repo = self.base / "legacy-clone"
        repo.mkdir()
        subprocess.check_call(["git", "init", "-b", "main"], cwd=repo, stdout=subprocess.DEVNULL)
        (repo / "README.md").write_text("legacy\n", encoding="utf-8")
        subprocess.check_call(["git", "-C", str(repo), "-c", "user.name=F", "-c", "user.email=f@example.invalid",
                               "-c", "commit.gpgsign=false", "add", "."], stdout=subprocess.DEVNULL)
        subprocess.check_call(["git", "-C", str(repo), "-c", "user.name=F", "-c", "user.email=f@example.invalid",
                               "-c", "commit.gpgsign=false", "commit", "-m", "init"], stdout=subprocess.DEVNULL)
        identity = project_adapter.inspect_workspace(repo)
        self.assertIsNotNone(identity.root_commit_key)
        path = project_adapter._record_path(self.root, identity.root_commit_key)
        path.parent.mkdir(parents=True)
        path.write_text("{}", encoding="utf-8")
        shown = project_adapter.show(self.root, repo)
        self.assertEqual("needs_link", shown["outcome"])
        discovered = project_adapter.discover(self.root, repo, now=self.now)
        self.assertEqual("needs_link", discovered["outcome"])
        self.assertEqual("{}", path.read_text(encoding="utf-8"))
        self.assertFalse(project_adapter._record_path(self.root, identity.workspace_key).exists())

    def test_needs_link_results_name_the_adapter_link_command(self) -> None:
        remote_repo = self.base / "remote-clone"
        remote_repo.mkdir()
        subprocess.check_call(["git", "init", "-b", "main"], cwd=remote_repo, stdout=subprocess.DEVNULL)
        subprocess.check_call(
            ["git", "-C", str(remote_repo), "remote", "add", "origin", "https://example.invalid/team/repo.git"]
        )
        commit_repo = self.base / "commit-clone"
        commit_repo.mkdir()
        subprocess.check_call(["git", "init", "-b", "main"], cwd=commit_repo, stdout=subprocess.DEVNULL)
        (commit_repo / "README.md").write_text("legacy\n", encoding="utf-8")
        git_identity = ["-c", "user.name=F", "-c", "user.email=f@example.invalid", "-c", "commit.gpgsign=false"]
        subprocess.check_call(["git", "-C", str(commit_repo), *git_identity, "add", "."], stdout=subprocess.DEVNULL)
        subprocess.check_call(
            ["git", "-C", str(commit_repo), *git_identity, "commit", "-m", "init"], stdout=subprocess.DEVNULL
        )
        for repo, attribute in ((remote_repo, "remote_key"), (commit_repo, "root_commit_key")):
            with self.subTest(identity=attribute):
                identity = project_adapter.inspect_workspace(repo)
                legacy_key = getattr(identity, attribute)
                self.assertIsNotNone(legacy_key)
                path = project_adapter._record_path(self.root, legacy_key)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("{}", encoding="utf-8")
                self.addCleanup(path.unlink, missing_ok=True)
                for result in (
                    project_adapter.show(self.root, repo),
                    project_adapter.discover(self.root, repo, now=self.now),
                ):
                    self.assertEqual("needs_link", result["outcome"])
                    self.assertEqual(legacy_key, result["previous_key"])
                    self.assertIn("link_identity.py --kind adapter", result["hint"])
                path.unlink()

    def test_needs_link_can_be_applied_and_then_reads_old_profile(self) -> None:
        repo = self.base / "linkable"
        repo.mkdir()
        subprocess.check_call(["git", "init", "-b", "main"], cwd=repo, stdout=subprocess.DEVNULL)
        (repo / "README.md").write_text("legacy\n", encoding="utf-8")
        subprocess.check_call(["git", "-C", str(repo), "-c", "user.name=F", "-c", "user.email=f@example.invalid",
                               "-c", "commit.gpgsign=false", "add", "."], stdout=subprocess.DEVNULL)
        subprocess.check_call(["git", "-C", str(repo), "-c", "user.name=F", "-c", "user.email=f@example.invalid",
                               "-c", "commit.gpgsign=false", "commit", "-m", "init"], stdout=subprocess.DEVNULL)
        identity = project_adapter.inspect_workspace(repo)
        old_key = identity.root_commit_key
        assert old_key is not None
        path = project_adapter._record_path(self.root, old_key)
        path.parent.mkdir(parents=True)
        path.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "project_key": old_key,
                    "identity_kind": "git_root_commit",
                    "status": "current",
                    "authority_sources": [],
                    "build_sources": [],
                    "stacks": [],
                    "commands": [],
                    "discovered_at": "2026-09-13T12:00:00Z",
                    "updated_at": "2026-09-13T12:00:00Z",
                }
            ),
            encoding="utf-8",
        )
        shown = project_adapter.show(self.root, repo)
        self.assertEqual("needs_link", shown["outcome"])
        preview = linker.link("adapter", repo, old_key, state_root=self.root)
        self.assertEqual("preview", preview["outcome"])
        self.assertEqual(identity.workspace_key, preview["project_key"])
        linker.link(
            "adapter",
            repo,
            old_key,
            state_root=self.root,
            apply=True,
            expected_key=preview["project_key"],
        )
        loaded = project_adapter.show(self.root, repo)
        self.assertEqual("profile", loaded["outcome"])
        self.assertEqual(old_key, loaded["profile"]["project_key"])
        self.assertIn(
            project_adapter.discover(self.root, repo, now=self.now)["outcome"],
            {"profile", "updated"},
        )

    def test_cli_success_is_json_and_contains_no_project_path(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            code = project_adapter.main(
                ["discover", "--state-root", str(self.root), "--project", str(self.project)]
            )
        serialized = output.getvalue()
        self.assertEqual(0, code)
        self.assertEqual("created", json.loads(serialized)["result"]["outcome"])
        self.assertNotIn(str(self.project), serialized)

    def test_module_cannot_store_profiles_in_target_checkout_or_its_ancestor(self) -> None:
        module = self.project / "services" / "api"
        module.mkdir(parents=True)
        (self.project / ".gitignore").write_text("/.tmp/\n", encoding="utf-8")
        for root in (self.project, self.project / ".tmp" / "profiles", module / ".adapter", self.base):
            with self.subTest(root=root):
                with self.assertRaisesRegex(project_adapter.AdapterError, "outside the project"):
                    project_adapter.validate_state_root(root, module)
        self.assertFalse((self.project / ".tmp").exists())

    def test_unrelated_checkout_cache_requires_ignored_untracked_boundary(self) -> None:
        checkout = self.base / "cache-checkout"
        subprocess.check_call(["git", "init", str(checkout)], stdout=subprocess.DEVNULL)
        cache = checkout / ".cache"
        with self.assertRaises(project_adapter.AdapterError):
            project_adapter.validate_state_root(cache, self.project)
        self.assertFalse(cache.exists())
        (checkout / ".gitignore").write_text("/.cache/\n", encoding="utf-8")
        self.assertEqual(cache, project_adapter.validate_state_root(cache, self.project))
        self.assertEqual("no_adapter", project_adapter.show(cache, self.project)["outcome"])
        self.assertFalse(cache.exists())
        cache.mkdir()
        tracked = cache / "private.json"
        tracked.write_bytes(b"private")
        subprocess.check_call(["git", "-C", str(checkout), "add", "-f", str(tracked)])
        tracked.unlink()
        with self.assertRaises(project_adapter.AdapterError):
            project_adapter.validate_state_root(cache, self.project)
        self.assertFalse(tracked.exists())

    def test_malformed_cache_checkout_is_not_treated_as_non_git(self) -> None:
        checkout = self.base / "broken-checkout"
        (checkout / ".git").mkdir(parents=True)
        with self.assertRaises(project_adapter.AdapterError):
            project_adapter.validate_state_root(checkout / "profiles", self.project)
        self.assertFalse((checkout / "profiles").exists())

    def test_state_root_reparse_point_or_reparse_ancestor_is_rejected(self) -> None:

        target = self.base / "redirected"
        target.mkdir()
        link = self.base / "linked-state"
        self.make_directory_link(link, target)
        with self.assertRaisesRegex(project_adapter.AdapterError, "reparse-point"):
            project_adapter.validate_state_root(link, self.project)
        with self.assertRaisesRegex(project_adapter.AdapterError, "reparse-point"):
            project_adapter.validate_state_root(link / "nested", self.project)

    def test_profile_and_total_capacity_are_enforced(self) -> None:
        previous_records = project_adapter.MAX_RECORDS
        project_adapter.MAX_RECORDS = 0
        self.addCleanup(setattr, project_adapter, "MAX_RECORDS", previous_records)
        with self.assertRaisesRegex(project_adapter.AdapterError, "exceeds 0 profiles"):
            project_adapter.discover(self.root, self.project, now=self.now)

        project_adapter.MAX_RECORDS = previous_records
        previous_store = project_adapter.MAX_STORE_BYTES
        project_adapter.MAX_STORE_BYTES = 1
        self.addCleanup(setattr, project_adapter, "MAX_STORE_BYTES", previous_store)
        with self.assertRaisesRegex(project_adapter.AdapterError, "store exceeds 1 bytes"):
            project_adapter.discover(self.root, self.project, now=self.now)

    def test_default_root_uses_stable_harness_state(self) -> None:
        previous = os.environ.get("PERSONAL_AGENT_HARNESS_HOME")
        os.environ["PERSONAL_AGENT_HARNESS_HOME"] = str(self.base / "home")
        self.addCleanup(self._restore_env, "PERSONAL_AGENT_HARNESS_HOME", previous)
        self.assertEqual(self.base / "home" / "project-adapters", project_adapter.default_state_root())

        os.environ.pop("PERSONAL_AGENT_HARNESS_HOME", None)
        xdg_home = os.environ.pop("XDG_STATE_HOME", None)
        self.addCleanup(self._restore_env, "XDG_STATE_HOME", xdg_home)
        with mock.patch.object(project_adapter.Path, "home", return_value=self.base / "profile"):
            self.assertEqual(
                self.base / "profile" / ".local" / "state" / "personal-agent-harness" / "project-adapters",
                project_adapter.default_state_root(),
            )

    @staticmethod
    def _restore_env(name: str, value: str | None) -> None:
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value


if __name__ == "__main__":
    unittest.main()
