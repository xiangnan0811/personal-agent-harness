"""Platform entrypoints must carry the shared behavioral rules in the same words."""
from __future__ import annotations

import importlib.util
import sys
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

    def test_platform_specific_entrypoints_are_preserved(self) -> None:
        texts = self.texts()
        self.assertIn("This is the OMP-owned user trigger.", texts["omp"])
        self.assertIn("references/platform-adapters.md", texts["grok"])
        self.assertIn("references/platform-adapters.md", texts["omp"])
        self.assertIn("$work-governance", texts["codex"])


if __name__ == "__main__":
    unittest.main()
