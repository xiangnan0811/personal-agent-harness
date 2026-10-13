"""Platform entrypoints must carry the shared behavioral rules in the same words."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("verify_static", ROOT / "scripts" / "verify_static.py")
assert SPEC and SPEC.loader
verify_static = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = verify_static
SPEC.loader.exec_module(verify_static)


class EntrypointRuleTests(unittest.TestCase):
    def texts(self) -> dict[str, str]:
        return {name: path.read_text(encoding="utf-8") for name, path in verify_static.ENTRYPOINTS.items()}

    def test_all_platforms_declare_every_shared_rule(self) -> None:
        self.assertGreaterEqual(len(verify_static.SHARED_ENTRYPOINT_RULES), 5)
        self.assertEqual({}, verify_static.entrypoint_rule_drift(self.texts()))

    def test_shared_rules_survive_line_rewrapping(self) -> None:
        rewrapped = {
            name: text.replace(" ", "\n", 3) for name, text in self.texts().items()
        }
        self.assertEqual({}, verify_static.entrypoint_rule_drift(rewrapped))

    def test_missing_rule_is_reported_per_platform(self) -> None:
        texts = self.texts()
        rule = verify_static.SHARED_ENTRYPOINT_RULES[0]
        texts["grok"] = verify_static.normalized(texts["grok"]).replace(rule, "")

        drift = verify_static.entrypoint_rule_drift(texts)
        self.assertEqual(["grok"], list(drift))
        self.assertEqual([rule], drift["grok"])

    def test_rephrased_rule_is_detected(self) -> None:
        texts = self.texts()
        texts["omp"] = texts["omp"].replace("Keep recovery state private", "Keep recovery state local")

        drift = verify_static.entrypoint_rule_drift(texts)
        self.assertIn("omp", drift)
        self.assertIn("Keep recovery state private", drift["omp"])

    def test_current_purpose_principle_cannot_be_dropped(self) -> None:
        rule = next(rule for rule in verify_static.SHARED_ENTRYPOINT_RULES
                    if rule.startswith("Deliver the minimal complete implementation"))
        for platform in verify_static.ENTRYPOINTS:
            with self.subTest(platform=platform):
                texts = self.texts()
                texts[platform] = verify_static.normalized(texts[platform]).replace(rule, "")
                self.assertEqual({platform: [rule]}, verify_static.entrypoint_rule_drift(texts))

    def test_platform_specific_entrypoints_are_preserved(self) -> None:
        texts = self.texts()
        self.assertIn("This is the OMP-owned user trigger.", texts["omp"])
        self.assertIn("references/platform-adapters.md", texts["grok"])
        self.assertIn("references/platform-adapters.md", texts["omp"])
        self.assertIn("$work-governance", texts["codex"])


class PlatformReviewIsolationTests(unittest.TestCase):
    def test_source_payloads_confine_platform_review_to_its_entrypoint(self) -> None:
        for platform, name in (("codex", "manifest.json"), ("grok", "grok-manifest.json"),
                               ("omp", "omp-manifest.json")):
            with self.subTest(platform=platform):
                manifest = json.loads((ROOT / "harness" / name).read_text(encoding="utf-8"))
                self.assertEqual([], verify_static.platform_review_rule_violations(ROOT, platform, manifest))

    def test_shared_references_reject_requirements_and_exemption_mentions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            reference = root / "shared/references/review.md"
            reference.parent.mkdir(parents=True)
            manifest = {"managed_directories": [{"source": "shared", "target": "skills/shared"}]}
            for wording in ("Require independent GPT and Grok reviews.",
                            "Codex does not need dual review.", "不需要双审。"):
                reference.write_text(wording, encoding="utf-8")
                for platform in ("codex", "grok", "omp"):
                    with self.subTest(wording=wording, platform=platform):
                        self.assertEqual(1, len(verify_static.platform_review_rule_violations(root, platform, manifest)))

    def test_omp_entrypoint_cannot_be_distributed_as_another_platform_rule(self) -> None:
        manifest = {"managed_blocks": [{"source": verify_static.OMP_REVIEW_SOURCE,
                                        "target": "AGENTS.md"}]}
        self.assertEqual([], verify_static.platform_review_rule_violations(ROOT, "omp", manifest))
        for platform in ("codex", "grok"):
            with self.subTest(platform=platform):
                self.assertTrue(verify_static.platform_review_rule_violations(ROOT, platform, manifest))

    def test_actual_installations_preserve_native_workflows_and_payload_isolation(self) -> None:
        # Real installers run only inside disposable fixtures, never tool homes.
        for platform in ("codex", "grok", "omp"):
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as temporary:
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
                    if platform == "omp" and path == home / "AGENTS.md":
                        self.assertIn("independent GPT and Grok reviews", text)
                        self.assertIn("same candidate without sharing initial findings", text)
                    else:
                        self.assertIsNone(verify_static.PLATFORM_REVIEW_TERMS.search(text), str(path))
                entrypoint = home / ("rules/personal-agent-harness.md" if platform == "grok" else "AGENTS.md")
                self.assertEqual({}, verify_static.entrypoint_rule_drift(
                    {platform: entrypoint.read_text(encoding="utf-8")}))
                for relative in ("work-governance/references/completion.md",
                                 "independent-review/SKILL.md", "pre-commit-review/SKILL.md"):
                    self.assertEqual((ROOT / "src/codex/skills" / relative).read_bytes(),
                                     (home / "skills" / relative).read_bytes())

    def test_source_changes_do_not_authorize_consumer_mutations(self) -> None:
        work = (ROOT / "src/codex/skills/work-governance/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Source edits do not authorize consumer upgrades or changes", work)
        adoption = (ROOT / "src/codex/skills/project-adapter/references/adoption.md").read_text(encoding="utf-8")
        self.assertIn("each target operation needs explicit authorization", adoption)
        upgrade = (ROOT / "src/codex/skills/work-governance/references/upgrade-selection.md").read_text(encoding="utf-8")
        self.assertIn("only when separately authorized for that project", upgrade)


if __name__ == "__main__":
    unittest.main()
