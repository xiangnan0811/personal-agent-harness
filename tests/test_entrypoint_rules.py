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
