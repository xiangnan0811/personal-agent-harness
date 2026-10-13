from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "src" / "codex" / "skills" / "independent-review"


class IndependentReviewSkillTests(unittest.TestCase):
    def test_review_is_findings_first_read_only_and_non_recursive(self) -> None:
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")

        self.assertIn("Report findings first in severity order", skill)
        self.assertIn("precise file\n  and line", skill)
        self.assertIn("Remain read-only", skill)
        self.assertIn("Do not delegate the review", skill)
        self.assertIn("Local PASS does not\n  establish target-environment PASS", skill)

    def test_complete_branch_scope_and_implicit_install_contract_are_present(self) -> None:
        skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        metadata = (SKILL_ROOT / "agents" / "openai.yaml").read_text(encoding="utf-8")

        self.assertIn("base-to-HEAD diff", skill)
        self.assertIn("staged and unstaged changes, and untracked files", skill)
        self.assertNotIn("Active task:", skill)
        self.assertIn("allow_implicit_invocation: true", metadata)

    def test_findings_require_current_impact_and_do_not_invent_blockers(self) -> None:
        skill = " ".join((SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8").split())
        for phrase in ("duplicate guarantees", "silent correction", "speculative compatibility",
                       "unnecessary state and abstractions", "current trigger", "actual impact",
                       "evidence and ownership", "uncertain hypotheses and optional suggestions",
                       "do not present them as blocking defects"):
            self.assertIn(phrase, skill)


if __name__ == "__main__":
    unittest.main()
