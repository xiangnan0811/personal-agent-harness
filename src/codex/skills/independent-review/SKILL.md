---
name: independent-review
description: "Perform an evidence-based read-only review of an explicitly supplied code, configuration, branch, or behavior scope for correctness, security, performance, maintainability, compatibility, and test gaps."
---

# Independent Review

Read the nearest instructions and review only the explicit scope. When the
scope is a branch or completed worktree, include the relevant base-to-HEAD diff,
staged and unstaged changes, and untracked files. Do not expand a narrower scope
without a material reason.

Trace each changed contract through affected callers,
data boundaries, configuration, tests, and operational behavior. For a full,
release-readiness, or comprehensive review, expand from the reported symptom to
all sibling behaviors and variants sharing the changed path, including related
query types, modes, workflows, persistence, exports, retries, and batch paths.
Build an explicit coverage inventory before concluding; an issue label does not
limit the review scope. Verify findings from current source or reproducible
commands; history and summaries are supporting evidence only.

## Review standard

- Check specification synchronization: changed behavior, defaults, combinations,
  precedence, affected consumers, and failure/recovery semantics must agree
  across code, the authoritative spec, and regression evidence. Reuse an existing
  catalog or guide as the spec; do not demand a duplicate document or task log.
  Accept an evidence-based no-change reason for behavior-preserving work.
  Missing or contradictory required specs/tests prevent a completion verdict;
  report them without editing. Name-only tests or changed documentation files
  do not prove semantic agreement, and static guidance checks do not prove
  native agent behavior.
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
