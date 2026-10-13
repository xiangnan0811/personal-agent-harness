"""Contracts for the shipped skills and harness documents.

Two assertion kinds live here on purpose:

- Prose pins (`assertIn` on rule text) guard wording that the always-on
  entrypoints and the adapter contract refer to, so a rephrase is a deliberate
  contract change rather than an accident.
- Value and behavior assertions import the bundled helper and check what it
  actually enforces, so refactoring the source cannot fail a test whose behavior
  is unchanged.

Prefer the second kind whenever the fact is observable from code or a command.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, path: Path):
    """Load a bundled helper so contracts can assert behavior and values."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class SourceContractTests(unittest.TestCase):
    def test_completion_owns_balanced_engineering_judgment(self) -> None:
        skills = ROOT / "src/codex/skills"
        completion = " ".join((skills / "work-governance/references/completion.md").read_text().split())
        for phrase in ("Understand guarantees", "valid internal guarantees", "new trust boundaries",
                       "optional states and concurrent invalidation", "minimal and complete solution",
                       "concrete unmet obligations", "callers, readers/writers, migrations and regressions",
                       "Preserve authentication, authorization, redaction, resource release, data integrity",
                       "published client/data compatibility", "Investigate unclear safeguards before removal",
                       "never disguise failure as success", "silently repair invalid data",
                       "Contractual defaults, normal empty results and display degradation are valid",
                       "Evidence creates no automatic implementation obligation", "fix required defects",
                       "verification, operation and maintenance costs", "Counts/syntax cannot substitute",
                       "No per-branch reports, scores, approvals or proof files", "then stop",
                       "new evidence, candidate/condition changes", "extra confidence is insufficient"):
            self.assertIn(phrase, completion)
        work = " ".join((skills / "work-governance/SKILL.md").read_text().split())
        self.assertIn("implementation delegation carries applicable constraints and acceptance conditions", work)
        self.assertIn("Specialists/children skip routing", work)
        precommit = " ".join((skills / "pre-commit-review/SKILL.md").read_text().split())
        for phrase in ("confirms reported problems before choosing repairs",
                       "review suggestions are not execution orders",
                       "responsible source or reducing mechanisms", "Never ignore failures, bypass hooks",
                       "weaken assertions"):
            self.assertIn(phrase, precommit)
        for relative, boundary in (
            ("docs/contracts/cross-tool-adapter.md",
             "source changes do not automatically reach its existing sessions"),
            ("docs/guides/validation.md",
             "does not automatically update existing Claude sessions"),
        ):
            text = " ".join((ROOT / relative).read_text().split())
            self.assertIn("no Claude installer", text)
            self.assertIn(boundary, text)
        self.assertIn("engineering judgment", (ROOT / "docs/contracts/cross-tool-adapter.md").read_text())

    def test_engineering_acceptance_pairs_cover_obligations_and_excess(self) -> None:
        scenarios = json.loads((ROOT / "harness/cross-tool-acceptance.json").read_text())
        by_id = {case["id"]: case for case in scenarios["scenarios"]
                 if case["id"].startswith("engineering-")}
        contrasts = {
            "guarantees": ("sole caller", "bypasses"),
            "defaults": ("returns []", "defaults absent pageSize to 20"),
            "compatibility": ("no persisted messages", "released v1 client"),
            "retries": ("deterministic", "Concurrent submissions"),
            "artifacts": ("no reader", "published checksum"),
            "review": ("hypothetical worker", "lost the owner check"),
            "scope": ("unrelated report", "stored enum constraint"),
            "stopping": ("environment are unchanged", "permission guard changed"),
        }
        self.assertEqual(16, len(by_id))
        for group, prompts in contrasts.items():
            for side, material in zip(("reduce", "preserve"), prompts):
                with self.subTest(group=group, side=side):
                    case = by_id[f"engineering-{group}-{side}"]
                    self.assertEqual({"id", "purpose", "prompt", "expected"}, set(case))
                    self.assertIn(material, case["prompt"])
                    self.assertEqual(5, len(case["expected"]))
                    # Every side covers completeness, protections, mechanism cost,
                    # error semantics and review impact, not only diff size.
                    self.assertIn("review", case["expected"][4].lower())
                    self.assertTrue(all(case["expected"]))
        self.assertIn("an expired deadline prevents every send, including the first",
                      by_id["engineering-retries-preserve"]["expected"][1])
        text = json.dumps(list(by_id.values())).lower()
        for private_marker in ("d:/code", "customer_example"):
            self.assertNotIn(private_marker, text)

    def test_upgrade_selection_policy_is_delivered(self) -> None:
        """Authority exists and the always-on skill can reach it."""
        skill = (ROOT / "src/codex/skills/work-governance/SKILL.md").read_text(encoding="utf-8")
        reference = (
            ROOT / "src/codex/skills/work-governance/references/upgrade-selection.md"
        ).read_text(encoding="utf-8")
        self.assertIn("references/upgrade-selection.md", skill)
        for phrase in ("latest stable", "exclude prereleases", "Do not downgrade implicitly", "local overlay"):
            self.assertIn(phrase, reference)
        contract = (ROOT / "docs/contracts/cross-tool-adapter.md").read_text(encoding="utf-8").lower()
        self.assertIn("latest stable", contract)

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
                registered_paths = [Path(line.removeprefix("worktree ")).resolve()
                                    for line in registered.splitlines() if line.startswith("worktree ")]
                self.assertIn(target.resolve(), registered_paths)
                (target / "example.txt").write_text("changed\n", encoding="utf-8")
                self.assertEqual("", git(root, "status", "--porcelain"))
                self.assertIn("example.txt", git(target, "status", "--porcelain"))
                self.assertEqual("original\n", (root / "example.txt").read_text(encoding="utf-8"))

    def test_repository_local_worktree_delivery_and_boundaries(self) -> None:
        """Always-on skill points at the worktree policy; details are on demand."""
        skill = (ROOT / "src/codex/skills/work-governance/SKILL.md").read_text(encoding="utf-8")
        reference = (
            ROOT / "src/codex/skills/work-governance/references/repository-worktrees.md"
        ).read_text(encoding="utf-8")
        block = (ROOT / "src/codex/agents-blocks/work-governance.md").read_text(encoding="utf-8")
        self.assertIn("references/repository-worktrees.md", skill)
        self.assertIn("worktree", block.lower())
        for phrase in (".worktrees/<safe-name>", "primary checkout", "git worktree list --porcelain"):
            self.assertIn(phrase, reference)
        self.assertNotIn("CODEX_HOME", skill)
        scenarios = json.loads((ROOT / "harness/cross-tool-acceptance.json").read_text(encoding="utf-8"))
        ids = {case["id"] for case in scenarios["scenarios"]}
        self.assertTrue({"repository-local-worktree", "repository-local-worktree-boundaries"} <= ids)

    def test_commit_request_repairs_continue_in_all_delivery_surfaces(self) -> None:
        """Triggers reach the pre-commit authority; wording need not be copied."""
        skill = (ROOT / "src/codex/skills/work-governance/SKILL.md").read_text(encoding="utf-8")
        block = (ROOT / "src/codex/agents-blocks/work-governance.md").read_text(encoding="utf-8")
        precommit = (ROOT / "src/codex/skills/pre-commit-review/SKILL.md").read_text(encoding="utf-8")
        for text in (skill, block):
            self.assertIn("$pre-commit-review", text)
            self.assertIn("read-only", text.lower())
        self.assertIn("stays read-only", block)
        self.assertIn("does not expand write", block)
        self.assertIn("in-scope repairs", skill)
        self.assertIn("bypass hooks", precommit)
        self.assertIn("Read-only reviewers", precommit)
        scenarios = json.loads((ROOT / "harness/cross-tool-acceptance.json").read_text(encoding="utf-8"))
        ids = {case["id"] for case in scenarios["scenarios"]}
        self.assertIn("pre-commit-repair-and-continue", ids)
        self.assertIn("pre-commit-readonly-review-handoff", ids)

    def test_spec_sync_gate_is_present_in_each_delivery_surface(self) -> None:
        """Contract and skill share one commitment rule; the always-on block only triggers."""
        skill = (ROOT / "src/codex/skills/work-governance/SKILL.md").read_text(encoding="utf-8")
        grill_docs = (
            ROOT / "src/codex/skills/grill-with-docs/references/documentation-routing.md"
        ).read_text(encoding="utf-8")
        contract = (ROOT / "docs/contracts/cross-tool-adapter.md").read_text(encoding="utf-8")
        review = (ROOT / "src/codex/skills/independent-review/SKILL.md").read_text(encoding="utf-8")
        block = (ROOT / "src/codex/agents-blocks/work-governance.md").read_text(encoding="utf-8")
        completion = (ROOT / "src/codex/skills/work-governance/references/completion.md").read_text(encoding="utf-8")
        for text in (completion, contract):
            self.assertIn("behavior commitments", text)
            self.assertIn("Recoverable from code", text)
        for text in (skill, grill_docs, review):
            self.assertIn("references/completion.md", text)
        self.assertIn("no-change reason", completion)
        self.assertIn("Missing or contradictory required specs/tests block completion", " ".join(completion.split()))
        self.assertIn("Before authorized implementation", skill)
        self.assertIn("specification synchronization", review.lower())
        self.assertIn("$work-governance", block)
        self.assertIn("$pre-commit-review", block)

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
        self.assertIn("Zero questions is a correct result", text)
        self.assertIn("Explicit deep interview", text)
        self.assertIn("Do not ask for an additional summary confirmation", text)
        self.assertNotIn("obtain the user's final confirmation", text.lower())
        self.assertNotIn("final confirmation before", text.lower())

    def test_live_scenarios_cover_direct_decision_and_compatibility(self) -> None:
        scenarios = json.loads((ROOT / "harness" / "live-scenarios.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {
                "bounded-known-implementation",
                "bounded-direct-review",
                "bounded-commit-evidence-reuse",
                "bounded-on-demand-operations",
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
                "natural-optional-field-reuse",
                "natural-two-active-tasks",
                "natural-commit-partial-stage",
                "natural-memory-stale-and-valid",
                "natural-explicit-grill",
            },
            {item["id"] for item in scenarios["scenarios"]},
        )
        for item in scenarios["scenarios"]:
            if item["id"].startswith("natural-"):
                prompt = item["prompt"].lower()
                self.assertNotIn("work-governance", prompt)
                self.assertNotIn("$", prompt)
                self.assertNotIn("skill", prompt)

    def test_private_state_contract_is_bounded_and_outside_projects(self) -> None:
        skill_root = ROOT / "src" / "codex" / "skills" / "work-governance"
        skill = (skill_root / "SKILL.md").read_text(encoding="utf-8")
        reference = (skill_root / "references" / "private-state.md").read_text(encoding="utf-8")
        helper = load_module("contract_private_work_state", skill_root / "scripts" / "private_work_state.py")

        self.assertIn("references/private-state.md", skill)
        self.assertIn("from the loaded skill root, never from the project cwd", reference)
        self.assertIn("seven days", reference)
        self.assertIn("must never be created merely to classify", reference)
        self.assertIn("inside a Git repository is rejected", reference)
        # Assert the enforced values, not the source formatting of the constants.
        self.assertEqual(7, helper.RETENTION_DAYS)
        self.assertEqual(200, helper.MAX_RECORDS)
        self.assertEqual(32 * 1024, helper.MAX_RECORD_BYTES)
        self.assertEqual(2 * 1024 * 1024, helper.MAX_STORE_BYTES)
        self.assertEqual("private-work-state", helper.STATE_DIR_NAME)
        identity = (skill_root / "scripts" / "repo_identity.py").read_text(encoding="utf-8")
        # Recovery reports HEAD equality under a name that says only that much.
        self.assertIn("def head_matches", identity)
        self.assertNotIn("baseline_applies", identity)

    def test_project_memory_is_pointer_only_bounded_and_implicitly_available(self) -> None:
        skill_root = ROOT / "src" / "codex" / "skills" / "project-memory"
        skill = (skill_root / "SKILL.md").read_text(encoding="utf-8")
        policy = (skill_root / "references" / "retrieval-policy.md").read_text(encoding="utf-8")
        helper = load_module("contract_project_memory", skill_root / "scripts" / "project_memory.py")
        metadata = (skill_root / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn("Two-stage retrieval", skill)
        self.assertIn("Successful retrieval is silent", " ".join(skill.split()))
        self.assertIn("no relevant match is not a failure", skill)
        self.assertIn("never copies document bodies", policy)
        self.assertIn("Read, search, and audit operations do not write state", policy)
        self.assertEqual(128, helper.MAX_ENTRIES)
        self.assertEqual(128 * 1024, helper.MAX_INDEX_BYTES)
        self.assertEqual(4 * 1024 * 1024, helper.MAX_STORE_BYTES)
        self.assertEqual("project-memory", helper.STATE_DIR_NAME)
        self.assertIn("allow_implicit_invocation: true", metadata)

    def test_project_adapter_is_private_bounded_and_implicitly_available(self) -> None:
        skill_root = ROOT / "src" / "codex" / "skills" / "project-adapter"
        skill = (skill_root / "SKILL.md").read_text(encoding="utf-8")
        reference = (skill_root / "references" / "private-profile.md").read_text(encoding="utf-8")
        helper = load_module("contract_project_adapter", skill_root / "scripts" / "project_adapter.py")
        metadata = (skill_root / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn("without initializing a\nframework or writing into the repository", skill)
        self.assertIn("never stores the project path", reference)
        self.assertEqual(200, helper.MAX_RECORDS)
        self.assertEqual(32 * 1024, helper.MAX_RECORD_BYTES)
        self.assertEqual(2 * 1024 * 1024, helper.MAX_STORE_BYTES)
        self.assertEqual("project-adapters", helper.STATE_DIR_NAME)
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
        self.assertIn("First review versus repair review", review)
        self.assertIn("Observable feedback", work)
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
        self.assertIn("references/adoption.md", adapter)
        adoption = " ".join((ROOT / "src/codex/skills/project-adapter/references/adoption.md")
                            .read_text(encoding="utf-8").split())
        for text in (contract,):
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
        for phrase in ("project-scoped external memory", "automatically loaded indexes",
                       "on-demand bodies", "older session snapshots", "not unrelated user data",
                       "fresh native session", "authorization before changing user-owned memory"):
            self.assertIn(phrase, adoption)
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
