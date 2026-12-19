---
name: pah-review
description: "Perform an evidence-based read-only review of an explicit code, configuration, branch, or behavior scope for correctness, security, performance, maintainability, compatibility, and test gaps."
---

# PAH Review

Read the nearest instructions and review the explicit scope. Cite the fixed
baseline and actual candidate. For a branch or completed worktree, include the
relevant base-to-HEAD diff, staged and unstaged changes, and untracked files.
Expand a narrower scope only for a material reason.

Trace changed contracts through affected callers, data boundaries, configuration,
tests and operation. For a comprehensive or release-readiness review, inventory
all sibling behaviors sharing the changed path before concluding. Include
related queries, modes, workflows, persistence, exports, retries and batch paths.
Verify findings from current source or reproducible commands. History and
summaries support this evidence.

Trace collateral effects through actual consumers, configuration, persisted
state and recovery. A reachable trigger traced from source to consequence can
establish a defect. Report whether it reproduced and which conditions remain
unverified. Use authorized read-only commands with understood side effects. Hand
probes requiring writes, services or external access to an authorized executor
and assess the results against the same candidate and conditions.

## Review standard

- Apply [completion](../work-governance/references/completion.md). Read its current
  text whenever absent, even when project specs are available. Check the candidate
  against project standards and its originating spec, including specification
  synchronization and verification. Keep Standards and Spec findings distinguishable.
  Report inconsistencies and missing required evidence without editing. Skip the
  work router.
- Check correctness, privacy and security boundaries, failure and recovery,
  concurrency where relevant, measured performance, maintainability,
  compatibility, configuration drift and material test gaps.
- Check duplicate guarantees, silent correction, speculative compatibility,
  unnecessary state and abstractions, and added safeguards, configuration or
  operator steps without a trigger plausible in the stated use, against completion's
  engineering judgment.
- Lead with findings in severity order. Give each trigger, user-visible impact,
  reproducible evidence, precise file and line, responsibility and remediation.
  Distinguish verified defects (a trigger reachable in the stated use), hypotheses
  and optional improvements. Keep hypotheses and optional improvements non-blocking.
- State when no actionable issue is found. Avoid manufactured findings, scores
  and generic advice. Report environment-specific and other evidence limits.
  Local checks establish only the conditions exercised.

## First review versus repair review

After the first comprehensive pass, reconcile the findings and check whether
repairs closed them and affected other scope. Reuse valid review and close-out
evidence for unchanged candidate content and conditions; do not repeat the
full pass solely for a continuation or handoff. Expand when new material evidence
appears, the candidate grows or the user requests a comprehensive review. Keep
finding identifiers, baseline and results in the existing surface.

Stay read-only. Do not edit, create, delete, stage, commit, push, merge, install
dependencies, start services, alter configuration or change task state. The
calling host's native policy determines independent workers and providers. An
assigned reviewer performs its own review without delegating it.
