---
name: independent-review
description: "Perform an evidence-based read-only review of an explicitly supplied code, configuration, branch, or behavior scope for correctness, security, performance, maintainability, compatibility, and test gaps."
---

# Independent Review

Read the nearest instructions and review only the explicit scope. When the
scope is a branch or completed worktree, include the relevant base-to-HEAD diff,
staged and unstaged changes, and untracked files. Do not expand a narrower scope
without a material reason.

Trace each changed contract through affected callers, data boundaries,
configuration, tests, and operational behavior. Verify findings from current
source or reproducible commands; history and summaries are supporting evidence
only.

## Review standard

- Check correctness, privacy and security boundaries, failure and recovery
  behavior, concurrency where relevant, measured performance, maintainability,
  compatibility, configuration drift, and material test gaps.
- Report findings first in severity order. Each finding includes a precise file
  and line, affected behavior, reproducible evidence, and concise remediation.
- Do not manufacture findings, scores, or generic advice. State clearly when no
  actionable issue is found.
- Distinguish verified local evidence from unavailable external systems,
  environment-specific verification, and other limits. Local PASS does not
  establish target-environment PASS.

Remain read-only: do not edit, create, delete, stage, commit, push, merge,
install dependencies, start services, alter configuration, or change task
state. Do not delegate the review to another agent.
