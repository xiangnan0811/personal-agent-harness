from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "src" / "codex" / "skills" / "bounded-subagent-orchestration"


class BoundedSubagentOrchestrationTests(unittest.TestCase):
    def test_dispatch_contract_keeps_decisions_and_writes_in_main_thread(self) -> None:
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")

        self.assertIn("Never recursively delegate", skill)
        self.assertIn("Only the main thread may write", skill)
        self.assertIn("requirements, decisions, every write, final verification", skill)
        self.assertIn("allowed roots, files, commands, and explicit exclusions", skill)
        self.assertIn("no writes, recursion, Git mutation", skill)
        self.assertIn("Do not repeat the delegated search", skill)

    def test_delegation_is_optional_read_only_and_framework_independent(self) -> None:
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        metadata = (SKILL_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn("If delegation is\n   disabled or unavailable, do the work directly", skill)
        self.assertIn("The work is read-only", skill)
        self.assertIn("host's native dispatch", skill)
        self.assertIn("without introducing a task framework", skill)
        self.assertNotIn("Active task:", skill)
        self.assertIn("allow_implicit_invocation: true", metadata)


if __name__ == "__main__":
    unittest.main()
