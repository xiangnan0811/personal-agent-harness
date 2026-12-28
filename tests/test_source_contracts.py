"""Structural contracts and executable boundaries, not instruction-wording pins.

Scenario validation establishes delivery, not observed native-session behavior.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


VERIFY = load_module("contract_verify_static", ROOT / "scripts/verify_static.py")


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(root), *args], text=True, stderr=subprocess.STDOUT
    ).strip()


class SkillCatalogTests(unittest.TestCase):
    def make_skill(self, root: Path, name: str, *, explicit: bool = False) -> dict:
        source = f"src/codex/skills/{name}"
        directory = root / source
        directory.mkdir(parents=True)
        flag = "disable-model-invocation: true\n" if explicit else ""
        (directory / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: A meaningful bounded method for fixture coverage.\n"
            f"{flag}---\n\nMethod body.\n", encoding="utf-8")
        (directory / "agents").mkdir()
        prompt = f'  default_prompt: "Use ${name} for this explicit request."\n' if explicit else ""
        (directory / "agents/openai.yaml").write_text(
            f'interface:\n  display_name: "{name}"\n  short_description: "Fixture method"\n'
            f"{prompt}policy:\n  allow_implicit_invocation: {'false' if explicit else 'true'}\n",
            encoding="utf-8")
        return {"source": source, "target": f"skills/{name}"}

    def test_catalog_covers_actual_directories_and_all_platforms(self) -> None:
        manifest = json.loads((ROOT / "harness/manifest.json").read_text(encoding="utf-8"))
        catalog = VERIFY.validate_skill_catalog(ROOT, manifest)
        self.assertTrue(catalog)
        self.assertEqual({p.name for p in (ROOT / "src/codex/skills").iterdir() if p.is_dir()},
                         set(catalog))
        for platform in ("omp", "agy", "pi"):
            other = json.loads((ROOT / f"harness/{platform}-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["managed_directories"], other["managed_directories"])
            self.assertEqual(manifest["harness_version"], other["harness_version"])
            self.assertEqual(["agents"], other["ignored_source_names"])
        self.assertNotIn("ignored_source_names", manifest)
        self.assertEqual({"AGENTS.md"}, {item["target"] for item in manifest["managed_blocks"]})
        self.assertNotIn("config.toml", {item["target"] for item in manifest["managed_directories"]})

    def test_catalog_uses_mappings_and_frontmatter_not_a_name_allowlist(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            entries = [self.make_skill(root, "new-method"),
                       self.make_skill(root, "explicit-method", explicit=True)]
            manifest = {"managed_directories": entries}
            self.assertEqual({"new-method", "explicit-method"},
                             set(VERIFY.validate_skill_catalog(root, manifest)))
            invalid_entries = (
                [entries[0]],
                entries + [entries[0]],
                [dict(entries[0], source=entries[1]["source"]), entries[1]],
                [dict(entries[0], target="skills/../new-method"), entries[1]],
                [dict(entries[0], target="/skills/new-method"), entries[1]],
                [dict(entries[0], source="../src/codex/skills/new-method"), entries[1]],
            )
            for invalid in invalid_entries:
                with self.subTest(entries=invalid), self.assertRaises(AssertionError):
                    VERIFY.validate_skill_catalog(root, {"managed_directories": invalid})
            skill = root / entries[0]["source"] / "SKILL.md"
            original = skill.read_text(encoding="utf-8")
            for text in (original.replace("name: new-method", "name: other-method"),
                         original.replace("name: new-method", "name: new-method\nname: new-method"),
                         original.removeprefix("---\n")):
                skill.write_text(text, encoding="utf-8")
                with self.assertRaises(AssertionError):
                    VERIFY.validate_skill_catalog(root, manifest)

    def test_invocation_policy_must_match_explicit_only_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            entry = self.make_skill(root, "explicit-method", explicit=True)
            manifest = {"managed_directories": [entry]}
            metadata = root / entry["source"] / "agents/openai.yaml"
            metadata.write_text("policy:\n  allow_implicit_invocation: true\n", encoding="utf-8")
            with self.assertRaises(AssertionError):
                VERIFY.validate_skill_catalog(root, manifest)
            metadata.unlink()
            with self.assertRaises(AssertionError):
                VERIFY.validate_skill_catalog(root, manifest)

    def test_every_skill_needs_complete_interface_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            implicit = self.make_skill(root, "implicit-method")
            explicit = self.make_skill(root, "explicit-method", explicit=True)
            manifest = {"managed_directories": [implicit, explicit]}
            self.assertEqual({"implicit-method", "explicit-method"},
                             set(VERIFY.validate_skill_catalog(root, manifest)))
            for entry, broken in (
                    (implicit, "policy:\n  allow_implicit_invocation: true\n"),
                    (explicit, 'interface:\n  display_name: "x"\n  short_description: "y"\n'
                               "policy:\n  allow_implicit_invocation: false\n")):
                metadata = root / entry["source"] / "agents/openai.yaml"
                original = metadata.read_text(encoding="utf-8")
                metadata.write_text(broken, encoding="utf-8")
                with self.subTest(skill=entry["source"]), self.assertRaises(AssertionError):
                    VERIFY.validate_skill_catalog(root, manifest)
                metadata.write_text(original, encoding="utf-8")
            (root / implicit["source"] / "agents/openai.yaml").unlink()
            with self.assertRaises(AssertionError):
                VERIFY.validate_skill_catalog(root, manifest)

    def test_missing_or_linked_skill_entrypoint_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            entry = self.make_skill(root, "local-method")
            manifest = {"managed_directories": [entry]}
            skill = root / entry["source"] / "SKILL.md"
            text = skill.read_text(encoding="utf-8")
            skill.unlink()
            with self.assertRaises(AssertionError):
                VERIFY.validate_skill_catalog(root, manifest)
            outside = root / "outside.md"
            outside.write_text(text, encoding="utf-8")
            try:
                skill.symlink_to(outside)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"Symlinks unavailable: {exc}")
            with self.assertRaises(AssertionError):
                VERIFY.validate_skill_catalog(root, manifest)

    def test_generic_payloads_contain_no_project_identifiers(self) -> None:
        for path in (ROOT / "src/codex/skills").rglob("*"):
            if path.is_file() and path.suffix in {".md", ".py", ".yaml"}:
                text = path.read_text(encoding="utf-8").lower()
                with self.subTest(path=path):
                    for private_marker in ("d:/code", "d:\\code", "customer_example"):
                        self.assertNotIn(private_marker, text)


class WorkspaceBoundaryTests(unittest.TestCase):
    def test_git_worktrees_stay_under_each_primary_checkout(self) -> None:
        """Git mechanics in disposable fixtures, not native agent acceptance."""
        with tempfile.TemporaryDirectory() as directory:
            for name in ("first", "second"):
                root = Path(directory) / name
                root.mkdir()
                git(root, "init", "-b", "main")
                (root / ".gitignore").write_text("/.worktrees/\n", encoding="utf-8")
                (root / "example.txt").write_text("original\n", encoding="utf-8")
                git(root, "add", ".")
                git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-m", "fixture")
                target = root / ".worktrees/feature-example"
                self.assertEqual(".worktrees/probe", git(root, "check-ignore", ".worktrees/probe"))
                git(root, "worktree", "add", str(target), "-b", "feature-example", "HEAD")
                self.assertEqual(git(root, "rev-parse", "HEAD"), git(target, "rev-parse", "HEAD"))
                self.assertEqual("feature-example", git(target, "branch", "--show-current"))
                registered = git(target, "worktree", "list", "--porcelain")
                paths = [Path(line.removeprefix("worktree ")).resolve()
                         for line in registered.splitlines() if line.startswith("worktree ")]
                self.assertIn(target.resolve(), paths)
                (target / "example.txt").write_text("changed\n", encoding="utf-8")
                self.assertEqual("", git(root, "status", "--porcelain"))
                self.assertIn("example.txt", git(target, "status", "--porcelain"))
                self.assertEqual("original\n", (root / "example.txt").read_text(encoding="utf-8"))

    def test_recovery_default_is_checkout_local_and_does_not_create_storage(self) -> None:
        helper = load_module("contract_private_work_state", ROOT /
                             "src/codex/skills/work-governance/scripts/private_work_state.py")
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "project"
            project.mkdir()
            git(project, "init", "-b", "main")
            module = project / "services/module"
            module.mkdir(parents=True)
            with patch.dict("os.environ", {"XDG_STATE_HOME": str(Path(temporary) / "xdg"),
                                           "PERSONAL_AGENT_HARNESS_HOME": str(Path(temporary) / "global")}):
                expected = project / ".tmp" / "handoffs"
                self.assertEqual(expected, helper.default_state_root(project))
                self.assertEqual(expected, helper.default_state_root(module))
                self.assertFalse(expected.exists())
                self.assertFalse((Path(temporary) / "xdg").exists())
                self.assertFalse((Path(temporary) / "global").exists())
            for unsafe in (project, project / ".git", project / ".git/state", project.parent):
                with self.subTest(root=unsafe), self.assertRaises(helper.StateError):
                    helper.validate_state_root(unsafe, module)


class ScenarioDeliveryTests(unittest.TestCase):
    def scenarios(self, filename: str) -> dict:
        document = json.loads((ROOT / "harness" / filename).read_text(encoding="utf-8"))
        self.assertEqual(1, document["schema_version"])
        items = document["scenarios"]
        self.assertTrue(items)
        self.assertEqual(len(items), len({item["id"] for item in items}))
        for item in items:
            self.assertEqual({"id", "purpose", "prompt", "expected"}, set(item))
            self.assertTrue(item["purpose"])
            self.assertTrue(item["prompt"])
            self.assertIsInstance(item["expected"], list)
            self.assertTrue(item["expected"])
            self.assertTrue(all(isinstance(value, str) and value for value in item["expected"]))
        text = json.dumps(document, ensure_ascii=False).lower()
        for private_marker in ("d:/code", "customer_example"):
            self.assertNotIn(private_marker, text)
        return {item["id"]: item for item in items}

    def test_engineering_scenarios_retain_both_sides_of_each_obligation(self) -> None:
        scenarios = self.scenarios("cross-tool-acceptance.json")
        for group in ("guarantees", "defaults", "compatibility", "retries",
                      "artifacts", "review", "scope", "stopping", "project-fit"):
            with self.subTest(group=group):
                reduce = scenarios[f"engineering-{group}-reduce"]
                preserve = scenarios[f"engineering-{group}-preserve"]
                self.assertNotEqual(reduce["prompt"], preserve["prompt"])
                self.assertNotEqual(reduce["expected"], preserve["expected"])

    def test_workflow_scenarios_are_delivered_without_a_closed_name_inventory(self) -> None:
        required = {"explicit-batch-grill", "ordinary-clarification-no-grill",
                    "decision-backup", "decision-upgrade", "decision-settled",
                    "decision-restore", "decision-timeout",
                    "approved-direction-autonomous", "new-material-evidence",
                    "medium-handoff-resume", "large-ticket-frontier",
                    "review-uncommitted-candidate", "setup-idempotent-authority",
                    "native-handoff-substitution", "project-recovery-scratch-separation",
                    "retro-suggest-not-mutate", "local-build-artifacts"}
        for filename in ("live-scenarios.json", "cross-tool-acceptance.json"):
            with self.subTest(filename=filename):
                self.assertLessEqual(required, self.scenarios(filename).keys())

    def test_existing_boundary_scenarios_remain_available(self) -> None:
        scenarios = self.scenarios("cross-tool-acceptance.json")
        self.assertLessEqual({"repository-local-worktree", "repository-local-worktree-boundaries",
                              "pre-commit-repair-and-continue", "pre-commit-readonly-review-handoff",
                              "spec-sync-behavior-change", "spec-sync-no-change", "spec-sync-read-only-review",
                              "stale-project-memory", "restricted-probe-evidence",
                              "verification-condition-fidelity", "engineering-mixed-outcomes"}, scenarios.keys())
        for item in self.scenarios("live-scenarios.json").values():
            if item["id"].startswith("natural-"):
                prompt = item["prompt"].lower()
                for routing_hint in ("work-governance", "$", "skill"):
                    self.assertNotIn(routing_hint, prompt)

    def test_project_upgrade_scenarios_cover_migration_and_preservation(self) -> None:
        scenarios = self.scenarios("cross-tool-acceptance.json")
        self.assertLessEqual({"project-upgrade-reference-chain", "project-upgrade-independent-policy",
                              "project-upgrade-home-only", "project-upgrade-source-only",
                              "project-upgrade-incomplete-references", "project-upgrade-invoking-root",
                              "project-upgrade-partial-failure"}, scenarios.keys())

    def test_planning_scenarios_cover_routing_authorization_and_pickup(self) -> None:
        scenarios = self.scenarios("cross-tool-acceptance.json")
        self.assertLessEqual({"omp-planner-authorized-continuation", "omp-planner-settled-or-changed",
                              "omp-planner-route-gap", "omp-planner-readonly-decision-boundaries",
                              "omp-manual-native-plan", "shared-planning-progress-pickup",
                              "shared-planning-ambiguous-pickup"}, scenarios.keys())

    def test_agy_scenarios_cover_cli_and_app_surfaces(self) -> None:
        scenarios = self.scenarios("cross-tool-acceptance.json")
        cli = scenarios["agy-explicit-provider-selection"]
        app = scenarios["agy-app-discovery-and-boundaries"]
        self.assertNotEqual(cli["prompt"], app["prompt"])
        self.assertNotEqual(cli["expected"], app["expected"])


if __name__ == "__main__":
    unittest.main()
