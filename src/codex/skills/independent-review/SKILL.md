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

Trace collateral effects through actual consumers, configuration, persistent
state and recovery where the change can affect them. A reachable trigger traced
from source to consequence can establish a defect. State separately whether it
reproduced at runtime and what conditions remain unverified. Use only authorized
read-only commands with understood side effects. Hand probes that would write,
start services or reach external systems to an authorized executor; reassess
their observed results against the same candidate and conditions.

## Review standard

- Check specification synchronization and verification against
  [completion](../work-governance/references/completion.md). Read it unless its
  current reference text is already in context; project specs alone do not
  replace it. Report inconsistencies
  or missing required evidence without editing. Do not load the work router.
- Check correctness, privacy and security boundaries, failure and recovery
  behavior, concurrency where relevant, measured performance, maintainability,
  compatibility, configuration drift, and material test gaps.
- Check duplicate guarantees, silent correction, speculative compatibility,
  unnecessary state and abstractions against completion's engineering judgment.
- Report findings first in severity order. Lead each with a concrete triggering
  scenario and user-visible consequence, then give reproducible evidence, precise
  file/line, responsibility and concise remediation. Distinguish verified defects,
  uncertain hypotheses and optional improvements; do not present the latter two
  as blocking defects.
- Do not manufacture findings, scores, or generic advice. State clearly when no
  actionable issue is found.
- Distinguish verified local evidence from unavailable external systems,
  environment-specific verification, and other limits. Local PASS does not
  establish target-environment PASS.

## First review versus repair review

A comprehensive or release-readiness review inventories sibling behaviors
and shared paths before concluding. After that first pass, a repair review
checks whether original findings closed and whether the repair affected
other scope. It does not automatically restart full discovery. Expand again
when new material evidence appears, the candidate scope grew, or the user
asks for another comprehensive review. Reuse prior finding identifiers,
baselines, and close-out evidence from the conversation or private state;
do not create a review log directory.

Remain read-only: do not edit, create, delete, stage, commit, push, merge,
install dependencies, start services, alter configuration, or change task
state. Do not delegate the review to another agent.
