"""Structural T3 host-adapter delivery, not native T3 acceptance."""
from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BLOCKS = (
    "src/codex/agents-blocks/work-governance.md",
    "src/omp/agents-blocks/personal-agent-harness.md",
    "src/agy/agents-blocks/personal-agent-harness.md",
    "src/pi/agents-blocks/personal-agent-harness.md",
    "src/claude/claude-blocks/personal-agent-harness.md",
)
SKILL = ROOT / "src/codex/skills/t3-code"


class T3HostAdapterTests(unittest.TestCase):
    def test_each_entrypoint_has_a_conditional_t3_trigger(self) -> None:
        for relative in BLOCKS:
            with self.subTest(block=relative):
                text = (ROOT / relative).read_text(encoding="utf-8")
                self.assertIn("T3 Code threads", text)
                self.assertIn("`t3-code`", text)
                self.assertLessEqual(len(text.split()), 300)

    def test_t3_skill_is_in_every_manifest(self) -> None:
        canonical = json.loads((ROOT / "harness/manifest.json").read_text(encoding="utf-8"))
        expected = {"source": "src/codex/skills/t3-code", "target": "skills/t3-code"}
        self.assertIn(expected, canonical["managed_directories"])
        for name in ("omp-manifest.json", "agy-manifest.json", "pi-manifest.json",
                     "claude-manifest.json"):
            with self.subTest(manifest=name):
                manifest = json.loads((ROOT / "harness" / name).read_text(encoding="utf-8"))
                self.assertEqual(canonical["managed_directories"],
                                 manifest["managed_directories"])

    def test_t3_skill_stays_thin_and_mechanism_agnostic(self) -> None:
        skill_md = SKILL / "SKILL.md"
        self.assertTrue(skill_md.is_file())
        metadata = (SKILL / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn("allow_implicit_invocation: true", metadata)
        self.assertFalse((SKILL / "references").exists())

        text = skill_md.read_text(encoding="utf-8")
        self.assertLessEqual(len(text.split()), 350)
        for volatile in (
            "t3_thread_send",
            "t3_thread_launch",
            "task_cancel",
            "t3_thread_interrupt",
            "120,000",
            "45 seconds",
            "git clean -fd",
            "subscription_sharing_unsupported_capability",
        ):
            with self.subTest(volatile=volatile):
                self.assertNotIn(volatile, text)
        self.assertTrue((ROOT / "docs/guides/t3-code.md").is_file())

    def test_t3_skill_remains_optional(self) -> None:
        manifest = json.loads((ROOT / "harness/manifest.json").read_text(encoding="utf-8"))
        names = {Path(item["target"]).name for item in manifest["managed_directories"]}
        self.assertIn("t3-code", names)
        self.assertNotIn("t3-code", {
            "work-governance", "project-adapter", "project-memory",
            "pah-review", "pre-commit-review",
        })


if __name__ == "__main__":
    unittest.main()
