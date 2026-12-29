---
name: pah-review
description: "Perform an evidence-based read-only review of an explicit code, configuration, branch, or behavior scope for correctness, security, performance, maintainability, compatibility, and test gaps."
---

# PAH Review

Read the nearest instructions and review the explicit scope. Cite the fixed
baseline and actual candidate. For a branch or completed worktree, include the
relevant base-to-HEAD diff, staged and unstaged changes, and untracked files.
Expand a narrower scope only for a material reason.

Trace changed contracts and collateral effects through callers, consumers, data
boundaries, configuration, persisted state, recovery, tests and operations.
For comprehensive or release-readiness reviews inventory all sibling behaviors
sharing the path, including queries, modes, workflows, exports, retries and batches.

Verify against current source or reproducible commands. History and summaries
are supporting evidence. A reachable source-to-impact trace can establish a
defect. Report reproduction status and unverified conditions. Use authorized
read-only commands with understood effects. For writes, services or external
access, request probes from an authorized executor and assess results against
the same candidate and conditions.

## Review standard

- Skip the work router. Apply [completion](../work-governance/references/completion.md),
  reading it whenever absent even with project specs. Check project standards
  and the originating spec separately, including synchronization and verification.
  Distinguish Standards and Spec findings. Report conflicts and missing evidence.
- Check correctness, privacy and security boundaries, failure and recovery,
  concurrency where relevant, measured performance, maintainability,
  compatibility, configuration drift and material test gaps.
- Check duplicate guarantees, silent correction, speculative compatibility,
  unnecessary state and abstractions, and added safeguards, configuration or
  operator steps without a trigger plausible in the stated use, against completion's
  engineering judgment.
- Lead with findings by severity. Include completion's finding details with
  reproducible evidence, precise file and line, user-visible impact and owner.
  Distinguish reachable defects and required evidence gaps from non-blocking
  hypotheses and optional improvements.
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
