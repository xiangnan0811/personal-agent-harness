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

        self.assertNotIn("disabled or unavailable, do the work directly", " ".join(skill.split()))
        self.assertIn("The work is read-only", skill)
        self.assertIn("host's native dispatch", skill)
        self.assertIn("without introducing a task framework", skill)
        self.assertNotIn("Active task:", skill)
        self.assertIn("allow_implicit_invocation: true", metadata)

    def test_waits_do_not_require_routine_status_queries(self) -> None:
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        guidance = " ".join(skill.split("## Integrate deliberately", 1)[1].split())

        self.assertIn("Continue independent main-thread work while children run", guidance)
        self.assertIn("When blocked, use host-native waits", guidance)
        self.assertIn("handle interruptions first", guidance)
        self.assertIn("Re-wait after an unchanged healthy wait timeout", guidance)
        self.assertIn("inspect status only for anomalies or missing waitable work", guidance)
        self.assertIn("Never poll or launch duplicate work after a timeout", guidance)
        self.assertNotIn("inspect status before waiting again", guidance)

    def test_wait_guidance_does_not_pin_platform_apis_or_timeouts(self) -> None:
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        guidance = skill.split("## Integrate deliberately", 1)[1]

        self.assertIn("host-native waits", guidance)
        for fixed_api in ("hub", "proc://", "timeoutMs", "300000", "330"):
            with self.subTest(fixed_api=fixed_api):
                self.assertNotIn(fixed_api, guidance)


if __name__ == "__main__":
    unittest.main()
