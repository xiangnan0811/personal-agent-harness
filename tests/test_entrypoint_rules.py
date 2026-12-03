"""Adapter payload isolation; native behavior requires observed session evidence."""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

from windows_test_support import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("verify_static", ROOT / "scripts" / "verify_static.py")
assert SPEC and SPEC.loader
verify_static = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = verify_static
SPEC.loader.exec_module(verify_static)



class PlatformReviewIsolationTests(unittest.TestCase):
    def test_source_payloads_confine_platform_review_to_its_entrypoint(self) -> None:
        for platform, name in (("codex", "manifest.json"),
                               ("omp", "omp-manifest.json"), ("agy", "agy-manifest.json"),
                               ("pi", "pi-manifest.json")):
            with self.subTest(platform=platform):
                manifest = json.loads((ROOT / "harness" / name).read_text(encoding="utf-8"))
                self.assertEqual([], verify_static.platform_review_rule_violations(ROOT, platform, manifest))

    def test_shared_references_reject_requirements_and_exemption_mentions(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            reference = root / "shared/references/review.md"
            reference.parent.mkdir(parents=True)
            manifest = {"managed_directories": [{"source": "shared", "target": "skills/shared"}]}
            for wording in ("Require independent GPT and Grok reviews.",
                            "Codex does not need dual review.", "不需要双审。"):
                reference.write_text(wording, encoding="utf-8")
                for platform in ("codex", "omp", "agy", "pi"):
                    with self.subTest(wording=wording, platform=platform):
                        self.assertEqual(1, len(verify_static.platform_review_rule_violations(root, platform, manifest)))

    def test_omp_entrypoint_cannot_be_distributed_as_another_platform_rule(self) -> None:
        manifest = {"managed_blocks": [{"source": verify_static.OMP_REVIEW_SOURCE,
                                        "target": "AGENTS.md"}]}
        self.assertEqual([], verify_static.platform_review_rule_violations(ROOT, "omp", manifest))
        for platform in ("codex", "agy", "pi"):
            with self.subTest(platform=platform):
                self.assertTrue(verify_static.platform_review_rule_violations(ROOT, platform, manifest))
        agy_manifest = {"managed_blocks": [{"source": verify_static.AGY_REVIEW_SOURCE,
                                            "target": "AGENTS.md"}]}
        self.assertEqual([], verify_static.platform_review_rule_violations(ROOT, "agy", agy_manifest))
        for platform in ("codex", "omp", "pi"):
            with self.subTest(platform=platform, source="agy"):
                self.assertTrue(verify_static.platform_review_rule_violations(ROOT, platform, agy_manifest))
        pi_manifest = {"managed_blocks": [{"source": verify_static.PI_REVIEW_SOURCE,
                                           "target": "AGENTS.md"}]}
        self.assertEqual([], verify_static.platform_review_rule_violations(ROOT, "pi", pi_manifest))
        for platform in ("codex", "omp", "agy"):
            with self.subTest(platform=platform, source="pi"):
                self.assertTrue(verify_static.platform_review_rule_violations(ROOT, platform, pi_manifest))

    def test_native_policy_pointer_is_still_platform_owned(self) -> None:
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / verify_static.OMP_REVIEW_SOURCE
            source.parent.mkdir(parents=True)
            source.write_text("Consult the host policy; no provider requirements here.", encoding="utf-8")
            manifest = {"managed_blocks": [{"source": verify_static.OMP_REVIEW_SOURCE,
                                            "target": "AGENTS.md"}]}
            self.assertEqual([], verify_static.platform_review_rule_violations(root, "omp", manifest))
            for platform in ("codex", "agy", "pi"):
                self.assertTrue(verify_static.platform_review_rule_violations(root, platform, manifest))
            manifest["managed_blocks"][0]["target"] = "OTHER.md"
            self.assertTrue(verify_static.platform_review_rule_violations(root, "omp", manifest))
            agy_source = root / verify_static.AGY_REVIEW_SOURCE
            agy_source.parent.mkdir(parents=True)
            agy_source.write_text("Consult the host policy; no provider requirements here.", encoding="utf-8")
            agy_manifest = {"managed_blocks": [{"source": verify_static.AGY_REVIEW_SOURCE,
                                                "target": "OTHER.md"}]}
            self.assertTrue(verify_static.platform_review_rule_violations(root, "agy", agy_manifest))

    def test_codex_skill_syntax_is_rejected_outside_codex_entrypoints(self) -> None:
        names = {"work-governance", "project-memory"}
        self.assertEqual(["$project-memory"], verify_static.codex_syntax_violations(
            "Continue with `$project-memory` when needed.", names))
        self.assertEqual(["$CODEX_HOME"], verify_static.codex_syntax_violations(
            "Read $CODEX_HOME/skills.", names))
        # Shell variables and unknown names are not skill references.
        self.assertEqual([], verify_static.codex_syntax_violations(
            'Set "$PROJECT" and `project-memory`.', names))

    def test_entrypoint_reference_paths_must_name_their_skill(self) -> None:
        self.assertEqual(["references/platform-adapters.md"],
                         verify_static.unqualified_reference_paths(
                             "consult `references/platform-adapters.md`."))
        for text in ("read `skill://work-governance/references/completion.md`",
                     "read `work-governance/references/completion.md`",
                     "read `references/upgrade-selection.md` in work-governance",
                     "read `references/upgrade-selection.md` in `work-governance`"):
            with self.subTest(text=text):
                self.assertEqual([], verify_static.unqualified_reference_paths(text))

    def test_router_owns_authority_guardrails_once(self) -> None:
        router = (ROOT / "src/codex/skills/work-governance/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("never implies dependency installation, commit, push", router)
        flat_router = " ".join(router.split())
        self.assertIn("Routing and skill invocation never widen what may be changed", flat_router)
        self.assertIn("Run task-relevant public checks after confirming a read-only endpoint "
                      "and no project data in URLs, headers or bodies", flat_router)
        self.assertIn("Credentials, project data transfers, charges and external changes "
                      "need authorization", flat_router)
        self.assertIn("Prefer mocks or local data when sufficient", flat_router)
        self.assertIn("Unavailable environments limit evidence and warrant no question", flat_router)
        self.assertIn("new manifests or unnamed dependencies need approval", flat_router)
        self.assertIn("user-owned behavior, scope, compatibility or risk", flat_router)
        self.assertIn("READY verdict is not permission", router)
        loading_entrypoints = ("src/codex/agents-blocks/work-governance.md",
                               "src/omp/agents-blocks/personal-agent-harness.md",
                               "src/agy/agents-blocks/personal-agent-harness.md",
                               "src/pi/agents-blocks/personal-agent-harness.md")
        for relative in (*loading_entrypoints, verify_static.CLAUDE_BLOCK_SOURCE):
            with self.subTest(entrypoint=relative):
                self.assertNotIn("READY is not", (ROOT / relative).read_text(encoding="utf-8"))
        # Hosts without startup imports must load governance before even one-line edits.
        for relative in loading_entrypoints:
            with self.subTest(entrypoint=relative):
                text = (ROOT / relative).read_text(encoding="utf-8")
                self.assertIn("one-line", text)
                self.assertIn("completion.md", text)

    def test_direct_implement_retains_authority_rules_without_the_router(self) -> None:
        skill = ROOT / "src/codex/skills/pah-implement"
        for path in (skill / "SKILL.md", skill / "agents/openai.yaml"):
            with self.subTest(path=path):
                text = " ".join(path.read_text(encoding="utf-8").split())
                self.assertIn("no implicit authority to commit, push, publish, install dependencies", text)
                self.assertIn("destructive or external actions", text)
                self.assertIn("public read-only", text)
                self.assertIn("project data transfers", text)

    def test_completion_reports_explicit_statuses(self) -> None:
        completion = (ROOT / "src/codex/skills/work-governance/references/completion.md").read_text(
            encoding="utf-8")
        self.assertIn("passed/failed/canceled/not-run/pending/unknown", completion)
        self.assertIn("pending/unknown is not green", completion)

    def test_completion_labels_self_review_and_reports_missing_independence(self) -> None:
        completion = (ROOT / "src/codex/skills/work-governance/references/completion.md").read_text(
            encoding="utf-8")
        flat = " ".join(completion.split())
        self.assertIn("plus relevant staged, unstaged and untracked material", flat)
        self.assertIn("Findings lead with a trigger and user impact", flat)
        self.assertIn("without importing another host's requirements", flat)
        self.assertIn("Label self-review", flat)
        self.assertIn("report missing required independent review as a gap, not ready", flat)
        self.assertIn("Reports are not gates", flat)
        self.assertIn("Distinguish known/unknown outcomes", flat)

    def test_completion_sizes_safeguards_and_counts_operator_steps(self) -> None:
        completion = (ROOT / "src/codex/skills/work-governance/references/completion.md").read_text(
            encoding="utf-8")
        flat = " ".join(completion.split())
        # Safeguards need a real trigger, not a stated audience-blind default.
        self.assertIn("Fit safeguards to the stated audience, scale and threat model", flat)
        self.assertIn("a trigger plausible in real use", flat)
        self.assertIn("why existing mechanisms miss it", flat)
        self.assertIn("pre-empts blame", flat)
        # Operator-facing cost is a design input the user decides.
        self.assertIn("are product surface", flat)
        self.assertIn("state any added step against the current path", flat)
        self.assertIn("Show slow, empty or large states as such, not as errors", flat)
        self.assertIn("Deliver requested behavior whole", flat)
        # Review findings need a reachable trigger; hardening never widens the change.
        self.assertIn("a trigger reachable in the stated use", flat)
        self.assertIn("never widen the change", flat)
        # The protections that guard real failures stay.
        self.assertIn("Preserve authentication, authorization", flat)
        self.assertIn("real races", flat)

    def test_claude_reads_explicit_skills_on_plain_requests(self) -> None:
        text = (ROOT / verify_static.CLAUDE_BLOCK_SOURCE).read_text(encoding="utf-8")
        self.assertIn("plainly asks for one in their own words", text)
        self.assertIn("never start one on your own", text)
        self.assertNotIn("reply with the user's slash command and wait", text)

    def test_actual_installations_preserve_platform_payload_isolation(self) -> None:
        # Real installers run only inside disposable fixtures, never tool homes.
        for platform in ("codex", "omp", "agy", "pi"):
            with self.subTest(platform=platform), TemporaryDirectory() as temporary:
                spec = importlib.util.spec_from_file_location(
                    f"review_install_{platform}", ROOT / f"scripts/install_{platform}.py")
                module = importlib.util.module_from_spec(spec)
                sys.modules[spec.name] = module
                spec.loader.exec_module(module)
                home = Path(temporary) / "home"
                home.mkdir()
                plan = module.build_plan(home, ROOT)
                module.apply_plan(home, plan["plan_id"], repo_root=ROOT)
                for path in home.rglob("*.md"):
                    text = verify_static.normalized(path.read_text(encoding="utf-8"))
                    # Native-policy routing must not reintroduce a mandatory
                    # provider pair, even in the OMP-owned entrypoint.
                    self.assertIsNone(verify_static.PLATFORM_REVIEW_TERMS.search(text), str(path))
                self.assertFalse((home / "config.toml").exists())
                self.assertFalse((home / "config.yml").exists())
                self.assertFalse((home / "settings.json").exists())
                for skill in (home / "skills").iterdir():
                    descriptor = skill / "agents"
                    self.assertEqual(platform == "codex" and
                                     (ROOT / "src/codex/skills" / skill.name / "agents").is_dir(),
                                     descriptor.exists(), str(skill))


if __name__ == "__main__":
    unittest.main()
