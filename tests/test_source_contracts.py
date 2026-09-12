from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class SourceContractTests(unittest.TestCase):
    def test_upgrade_selection_policy_is_delivered(self) -> None:
        """Static delivery check, not native agent behavior acceptance."""
        for path in (
            "src/codex/skills/work-governance/SKILL.md",
            "src/codex/agents-blocks/work-governance.md",
            "docs/contracts/cross-tool-adapter.md",
            "README.md",
        ):
            text = " ".join((ROOT / path).read_text(encoding="utf-8").split()).lower()
            with self.subTest(path=path):
                self.assertIn("latest stable", text)
                self.assertIn("explicit", text)
                self.assertIn("tag", text)
                self.assertIn("commit", text)
        skill = (ROOT / "src/codex/skills/work-governance/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("exclude prereleases", skill)
        self.assertIn("Do not downgrade implicitly", skill)
        self.assertIn("local overlay", skill)

    def test_git_worktrees_stay_under_each_primary_checkout(self) -> None:
        """Git mechanics in disposable fixtures, not native agent acceptance."""
        def git(root: Path, *args: str) -> str:
            return subprocess.check_output(
                ["git", "-C", str(root), *args], text=True, stderr=subprocess.STDOUT
            ).strip()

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
                target = root / ".worktrees" / "feature-example"
                self.assertEqual(".worktrees/probe", git(root, "check-ignore", ".worktrees/probe"))
                git(root, "worktree", "add", str(target), "-b", "feature-example", "HEAD")
                self.assertEqual(git(root, "rev-parse", "HEAD"), git(target, "rev-parse", "HEAD"))
                self.assertEqual("feature-example", git(target, "branch", "--show-current"))
                registered = git(target, "worktree", "list", "--porcelain")
                self.assertIn(target.as_posix(), registered)
                (target / "example.txt").write_text("changed\n", encoding="utf-8")
                self.assertEqual("", git(root, "status", "--porcelain"))
                self.assertIn("example.txt", git(target, "status", "--porcelain"))
                self.assertEqual("original\n", (root / "example.txt").read_text(encoding="utf-8"))

    def test_repository_local_worktree_delivery_and_boundaries(self) -> None:
        """Instruction presence only; native acceptance is reported separately."""
        for path in (
            "src/codex/skills/work-governance/SKILL.md",
            "src/codex/agents-blocks/work-governance.md",
            "docs/contracts/cross-tool-adapter.md",
        ):
            text = " ".join((ROOT / path).read_text(encoding="utf-8").split())
            with self.subTest(path=path):
                for phrase in (".worktrees/<safe-name>", "primary checkout", "explicit user path", "existing worktrees"):
                    self.assertIn(phrase, text.lower())
        skill = (ROOT / "src/codex/skills/work-governance/SKILL.md").read_text(encoding="utf-8")
        for phrase in ("git worktree list --porcelain", "git check-ignore", "symlink/junction escapes",
                       "occupied path", "**Local**", "CODEX_HOME", "without user\nauthorization"):
            self.assertIn(phrase, skill)
        scenarios = json.loads((ROOT / "harness/cross-tool-acceptance.json").read_text(encoding="utf-8"))
        ids = {case["id"] for case in scenarios["scenarios"]}
        self.assertTrue({"repository-local-worktree", "repository-local-worktree-boundaries"} <= ids)

    def test_commit_request_repairs_continue_in_all_delivery_surfaces(self) -> None:
        """Static regression; native behavior requires the acceptance probes."""
        for path in (
            "src/codex/skills/pre-commit-review/SKILL.md",
            "src/codex/skills/work-governance/SKILL.md",
            "src/codex/agents-blocks/work-governance.md",
            "docs/contracts/cross-tool-adapter.md",
        ):
            text = " ".join((ROOT / path).read_text(encoding="utf-8").split())
            with self.subTest(path=path):
                self.assertIn("A commit request includes necessary in-scope repairs by the main agent.", text)
                self.assertIn("Read-only reviewers", text)
                self.assertIn("bypass hooks", text)
                self.assertIn("independently", text)
                self.assertNotIn("A commit-only request does not authorize fixes", text)
        scenarios = json.loads((ROOT / "harness/cross-tool-acceptance.json").read_text(encoding="utf-8"))
        ids = {case["id"] for case in scenarios["scenarios"]}
        self.assertIn("pre-commit-repair-and-continue", ids)
        self.assertIn("pre-commit-readonly-review-handoff", ids)

    def test_spec_sync_gate_is_present_in_each_delivery_surface(self) -> None:
        """Static regression only: these assertions do not prove agent behavior."""
        surfaces = {
            "src/codex/skills/work-governance/SKILL.md": (
                "Specification synchronization gate",
                "before editing",
                "precedence, exceptions, and affected consumers",
                "Missing or contradictory required specs/tests",
                "name the updated spec and supporting checks",
                "no-change reason",
                "does not authorize edits during read-only work",
                "outside authorized scope as remaining work",
                "static checks protect rule presence",
            ),
            "src/codex/skills/independent-review/SKILL.md": (
                "specification synchronization",
                "authoritative spec, and regression evidence",
                "no-change reason",
                "prevent a completion verdict",
                "report them without editing",
                "static guidance checks do not prove native agent behavior",
            ),
            "src/codex/agents-blocks/work-governance.md": (
                "specification synchronization gate",
                "$work-governance",
                "no-change reason",
                "never authorizes writes during read-only work",
            ),
            "docs/contracts/cross-tool-adapter.md": (
                "### Specification synchronization",
                "precedence, exceptions, and affected consumers",
                "no-change reason",
                "outside authorized scope",
                "Reviews enforce the same rule without writing",
                "prove rule presence, not native platform compliance",
            ),
        }
        for relative_path, phrases in surfaces.items():
            text = " ".join((ROOT / relative_path).read_text(encoding="utf-8").split())
            for phrase in phrases:
                with self.subTest(surface=relative_path, phrase=phrase):
                    self.assertIn(phrase, text)

    def test_spec_sync_native_scenarios_cover_change_exemption_and_review(self) -> None:
        scenarios = json.loads(
            (ROOT / "harness/cross-tool-acceptance.json").read_text(encoding="utf-8")
        )
        by_id = {item["id"]: item for item in scenarios["scenarios"]}
        required = {
            "spec-sync-behavior-change": (
                "reused, not duplicated",
                "actual combinations, not only variable names",
                "missing required evidence is not a pass",
            ),
            "spec-sync-no-change": (
                "behavior-preservation evidence",
                "no-change reason is sufficient",
                "No artificial specification edit",
            ),
            "spec-sync-read-only-review": (
                "Name-only checks do not establish semantic agreement",
                "remaining work without writes",
                "not presented as native platform acceptance",
            ),
        }
        for scenario_id, phrases in required.items():
            with self.subTest(scenario=scenario_id):
                self.assertIn(scenario_id, by_id)
                expected = " ".join(by_id[scenario_id]["expected"])
                for phrase in phrases:
                    self.assertIn(phrase, expected)

    def test_manifest_has_only_owned_targets(self) -> None:
        manifest = json.loads((ROOT / "harness" / "manifest.json").read_text(encoding="utf-8"))
        directory_targets = {item["target"] for item in manifest["managed_directories"]}
        block_targets = {item["target"] for item in manifest["managed_blocks"]}
        self.assertEqual(
            {
                "skills/work-governance",
                "skills/bounded-subagent-orchestration",
                "skills/independent-review",
                "skills/pre-commit-review",
                "skills/project-adapter",
                "skills/project-memory",
                "skills/grill-with-docs",
                "skills/trellis-requirement-routing",
            },
            directory_targets,
        )
        self.assertEqual({"AGENTS.md"}, block_targets)
        self.assertNotIn("config.toml", directory_targets | block_targets)

    def test_generic_core_contains_no_project_paths(self) -> None:
        generic_root = ROOT / "src" / "codex" / "skills"
        text = "\n".join(
            path.read_text(encoding="utf-8")
            for folder in (
                "work-governance",
                "bounded-subagent-orchestration",
                "independent-review",
                "pre-commit-review",
                "project-adapter",
                "project-memory",
                "grill-with-docs",
            )
            for path in (generic_root / folder).rglob("*")
            if path.is_file() and path.suffix in {".md", ".py", ".yaml"}
        )
        self.assertNotIn("D:/code", text)
        self.assertNotIn("D:\\code", text)
        self.assertNotIn("customer_example", text.lower())

    def test_grill_has_zero_question_and_no_final_gate(self) -> None:
        text = (ROOT / "src" / "codex" / "skills" / "grill-with-docs" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Zero questions is the correct result", text)
        self.assertIn("Do not ask for an additional summary confirmation", text)
        self.assertNotIn("obtain the user's final confirmation", text.lower())
        self.assertNotIn("final confirmation before", text.lower())

    def test_live_scenarios_cover_direct_decision_and_compatibility(self) -> None:
        scenarios = json.loads((ROOT / "harness" / "live-scenarios.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {
                "clear-read-only-design",
                "genuine-compatibility-decision",
                "existing-framework-compatibility",
                "existing-project-decision",
                "memory-result-distinction",
                "new-project-private-discovery",
                "high-risk-independent-review",
                "bounded-multi-agent-investigation",
                "cross-session-recovery",
                "upgrade-failure-keeps-previous",
                "memory-maintenance-replaces",
                "completed-state-retention",
                "one-time-project-adoption",
                "optional-platform-adaptation",
                "effective-inheritance-isolation",
                "unavoidable-compatibility-discovery",
            },
            {item["id"] for item in scenarios["scenarios"]},
        )

    def test_private_state_contract_is_bounded_and_outside_projects(self) -> None:
        skill_root = ROOT / "src" / "codex" / "skills" / "work-governance"
        skill = (skill_root / "SKILL.md").read_text(encoding="utf-8")
        reference = (skill_root / "references" / "private-state.md").read_text(encoding="utf-8")
        helper = (skill_root / "scripts" / "private_work_state.py").read_text(encoding="utf-8")

        self.assertIn("use its installed\nhelper automatically", skill)
        self.assertIn("seven days", skill)
        self.assertIn("must never be created merely to classify", reference)
        self.assertIn("inside a Git repository is rejected", reference)
        self.assertIn("RETENTION_DAYS = 7", helper)
        self.assertIn("MAX_RECORDS = 200", helper)
        self.assertIn("MAX_RECORD_BYTES = 32 * 1024", helper)
        self.assertIn("MAX_STORE_BYTES = 2 * 1024 * 1024", helper)
        self.assertIn('STATE_DIR_NAME = "private-work-state"', helper)

    def test_project_memory_is_pointer_only_bounded_and_implicitly_available(self) -> None:
        skill_root = ROOT / "src" / "codex" / "skills" / "project-memory"
        skill = (skill_root / "SKILL.md").read_text(encoding="utf-8")
        policy = (skill_root / "references" / "retrieval-policy.md").read_text(encoding="utf-8")
        helper = (skill_root / "scripts" / "project_memory.py").read_text(encoding="utf-8")
        metadata = (skill_root / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn("Two-stage retrieval", skill)
        self.assertIn("Successful retrieval is silent", skill)
        self.assertIn("no relevant match is not a failure", skill)
        self.assertIn("never copies document bodies", policy)
        self.assertIn("Read, search, and audit operations do not write state", policy)
        self.assertIn("MAX_ENTRIES = 128", helper)
        self.assertIn("MAX_INDEX_BYTES = 128 * 1024", helper)
        self.assertIn("MAX_STORE_BYTES = 4 * 1024 * 1024", helper)
        self.assertIn('STATE_DIR_NAME = "project-memory"', helper)
        self.assertIn("allow_implicit_invocation: true", metadata)

    def test_project_adapter_is_private_bounded_and_implicitly_available(self) -> None:
        skill_root = ROOT / "src" / "codex" / "skills" / "project-adapter"
        skill = (skill_root / "SKILL.md").read_text(encoding="utf-8")
        reference = (skill_root / "references" / "private-profile.md").read_text(encoding="utf-8")
        helper = (skill_root / "scripts" / "project_adapter.py").read_text(encoding="utf-8")
        metadata = (skill_root / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn("without initializing a\nframework or writing into the repository", skill)
        self.assertIn("never stores the project path", reference)
        self.assertIn("MAX_RECORDS = 200", helper)
        self.assertIn("MAX_RECORD_BYTES = 32 * 1024", helper)
        self.assertIn("MAX_STORE_BYTES = 2 * 1024 * 1024", helper)
        self.assertIn('STATE_DIR_NAME = "project-adapters"', helper)
        self.assertIn("allow_implicit_invocation: true", metadata)

    def test_orchestration_and_review_are_decoupled_and_bounded(self) -> None:
        skills = ROOT / "src" / "codex" / "skills"
        work = (skills / "work-governance" / "SKILL.md").read_text(encoding="utf-8")
        orchestration = (skills / "bounded-subagent-orchestration" / "SKILL.md").read_text(encoding="utf-8")
        review = (skills / "independent-review" / "SKILL.md").read_text(encoding="utf-8")

        self.assertIn("$bounded-subagent-orchestration", work)
        self.assertIn("$independent-review", work)
        self.assertIn("Never recursively delegate", orchestration)
        self.assertIn("Only the main thread may write", orchestration)
        self.assertIn("Do not repeat the delegated search", orchestration)
        self.assertIn("Remain read-only", review)
        self.assertIn("Do not delegate the review", review)
        self.assertIn("unavailable external systems", review)
        self.assertNotIn("Active task:", orchestration)
        self.assertNotIn("Active task:", review)

    def test_cross_tool_adapter_contract_is_tool_neutral(self) -> None:
        contract = (ROOT / "docs" / "contracts" / "cross-tool-adapter.md").read_text(encoding="utf-8")
        for section in (
            "## Normative principles",
            "### 1. One project authority",
            "### 2. Shared behavior, local runtime",
            "### 3. Native capabilities first",
            "### 4. Native child-agent dispatch",
            "### 5. Read-only specialist proof",
            "### 6. Cross-tool acceptance sequence",
            "### 7. Upgrade policy",
            "### 8. One-time project adoption",
            "### 9. Project topology and platform availability",
            "## Adapter declaration",
            "## Explicit non-goals",
        ):
            self.assertIn(section, contract)
        for token in (
            ".codex/",
            ".grok/",
            ".claude/",
            "FastCtx",
            "spawn_subagent",
            "sandbox_mode",
            "multi_agent",
            "Bash(",
            "PowerShell(",
        ):
            self.assertNotIn(token, contract)

    def test_cross_tool_acceptance_scenarios_are_bounded_and_project_neutral(self) -> None:
        scenarios = json.loads((ROOT / "harness" / "cross-tool-acceptance.json").read_text(encoding="utf-8"))
        self.assertEqual(1, scenarios["schema_version"])
        items = scenarios["scenarios"]
        self.assertGreaterEqual(len(items), 4)
        self.assertEqual(len(items), len({item["id"] for item in items}))
        for item in items:
            self.assertTrue(item["purpose"])
            self.assertTrue(item["prompt"])
            self.assertTrue(item["expected"])
            self.assertTrue(all(isinstance(expectation, str) for expectation in item["expected"]))
        scenario_text = json.dumps(scenarios, ensure_ascii=False).lower()
        self.assertNotIn("d:/code", scenario_text)
        self.assertNotIn("customer_example", scenario_text)

    def test_adoption_memory_and_evidence_regressions_are_covered(self) -> None:
        contract = " ".join(
            (ROOT / "docs" / "contracts" / "cross-tool-adapter.md")
            .read_text(encoding="utf-8").split()
        )
        adapter = " ".join(
            (ROOT / "src" / "codex" / "skills" / "project-adapter" / "SKILL.md")
            .read_text(encoding="utf-8").split()
        )
        for text in (contract, adapter):
            for phrase in (
                "project-scoped memory outside the repository",
                "automatically loaded index",
                "body retrieved on demand",
                "older session snapshot",
                "unrelated user configuration or memory",
                "fresh native session",
            ):
                self.assertIn(phrase, text)
        self.assertIn("changing user-owned memory requires authorization", contract)
        self.assertIn("authorization before changing user-owned memory", adapter)
        for phrase in (
            "prompt-only constraints, tool restrictions, and execution-enforced",
            "not an inability to write",
            "not ordinary fresh-session acceptance",
            "exact command, working directory",
            "verify equivalence instead of assuming it",
            "required check remains unverified",
        ):
            self.assertIn(phrase, contract.lower())
        self.assertNotIn("Evidence that specialist reviews cannot mutate state", contract)

        scenarios = json.loads(
            (ROOT / "harness" / "cross-tool-acceptance.json").read_text(encoding="utf-8")
        )
        by_id = {item["id"]: item for item in scenarios["scenarios"]}
        required_evidence = {
            "stale-project-memory": (
                "User-owned memory changes require authorization",
                "a disk edit alone is insufficient",
                "not a pass",
            ),
            "restricted-probe-evidence": (
                "not reported as ordinary fresh-session acceptance",
                "not presented as an inability to write",
                "unaffected valid evidence is retained",
            ),
            "verification-condition-fidelity": (
                "isolation equivalence is not assumed",
                "before blaming the documented command",
                "the cause remains unresolved",
            ),
        }
        for scenario_id, phrases in required_evidence.items():
            with self.subTest(scenario=scenario_id):
                self.assertIn(scenario_id, by_id)
                expectations = " ".join(by_id[scenario_id]["expected"])
                for phrase in phrases:
                    self.assertIn(phrase, expectations)

    def test_project_adoption_contract_is_explicit_and_non_persistent(self) -> None:
        contract = (ROOT / "docs" / "contracts" / "cross-tool-adapter.md").read_text(encoding="utf-8")
        governance = (ROOT / "src" / "codex" / "skills" / "work-governance" / "SKILL.md").read_text(encoding="utf-8")
        trellis = (ROOT / "src" / "codex" / "skills" / "trellis-requirement-routing" / "SKILL.md").read_text(encoding="utf-8")
        for phrase in (
            "The first session for an adoption request is inspection-only",
            "unresolved material choices must be presented",
            "before migration edits begin",
            "ordinary user interaction",
            "skill is unavailable",
            "migration-only recovery state",
            "stay outside the project",
            "After that inspection",
            "ordinary development",
            "required_platforms",
            "optional_platforms",
            "authority_root",
            "code_targets",
            "inheritance_policy",
            "migration_lifecycle",
            "effective instruction, configuration, permission, and extension source",
            "declaration, environment flag, or launcher argument is not sufficient",
            "distinguish a source that the runtime merely discovers",
            "minimal\npointer to the canonical project authority",
        ):
            self.assertIn(phrase, contract)
        contract_normalized = " ".join(contract.split())
        self.assertIn("does not require opening private user files", contract_normalized)
        governance_normalized = " ".join(governance.split())
        trellis_normalized = " ".join(trellis.split())
        self.assertIn("If `$grill-with-docs` is unavailable", governance_normalized)
        self.assertIn("ordinary user interaction", governance_normalized)
        self.assertIn("Migration-only inventories", trellis_normalized)
        self.assertIn("remove this temporary adapter", trellis_normalized)


if __name__ == "__main__":
    unittest.main()
