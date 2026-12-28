# Completion contract

Reuse across implementation, review and commit. No write permission or router prerequisite.

## Engineering judgment

Trace default use, callers, data, migrations and guarantees before choosing a
solution. Follow project decisions; prefer simplification or reuse over new code.
Validate new trust boundaries, not established internal guarantees. Handle absent
and concurrently invalidated state. Deliver the whole request unless phased by
the user. Preserve authentication, authorization, redaction, resource release,
integrity, transactions, race safety, published compatibility and timeout/recovery
requirements. Investigate before removing unclear safeguards.

Fit safeguards to scale and threats. Require a plausible trigger, user impact
and gap in existing protection. Restrict only affected work.

Reassess when repeated fixes neither improve outcomes nor reduce critical
uncertainty, verification infrastructure crowds out delivery, or resource
use disrupts other work.
Compare alternatives by future costs and benefits. Only the user can narrow
agreed scope or relax acceptance criteria.

Avoid added setup, deployment, upgrade, configuration, credential and manual
steps. Before adding any, let users decide after comparing responsibilities,
frequency and tradeoffs with today. Distinguish slow, empty or large states from errors.
Propagate failures by convention. Honor contractual defaults and degradation;
never mask failure, silently repair invalid data or introduce unjustified
coercion, assertions, wrappers or panic.

## Specification synchronization

Identify authority before editing. Synchronize changed commitments (behavior,
defaults, configuration precedence/combinations, exceptions, consumers, API/data,
compatibility, failure/recovery) with focused regression evidence. Record tradeoffs
separately. Name specs/checks or justify no change. Missing or contradictory
required specs/tests block completion; report scope and evidence gaps. Prose
checks alone cannot establish behavior.

## Observable feedback

Report meaningful progress, plan changes, blockers and reassessments with usable
results, gaps, tradeoffs and next steps toward the goal. Base estimates on
remaining work and uncertainty, never counts alone.

Inspect an observable slice early using authorized environments/data: exercise
the default path, actual consumer, affected upgrades and realistic failures.
Check UI states, interactions and sizes beyond lint/build; exercise affected
backend failure, permission, idempotency and cross-service paths. Read `testing.md`
for repeatable checks or invariants.

Review base-to-HEAD plus relevant staged, unstaged and untracked material.
Findings give trigger, impact, evidence, location and remediation. Separate
reachable defects from hypotheses and optional improvements, which never widen
scope. Follow native review policy; label self-review and report missing required
independent review as a readiness gap.

Continue authorized work through repairs and verification; reports are not gates.
Reuse evidence matching candidate, scope and conditions. Recheck only affected
paths, gaps, conflicts and distinct requirements. Keep independent evidence separate.
Never rerun reported failures merely to reconfirm them. Separate local checks,
candidate verification, deployment and target acceptance. Required gaps block readiness.

On authorized closeout, immediately [retire spent handoffs and records](private-state.md#closeout).

Close finished work without inventing deferred tasks. Report outcomes, gaps and
decisions. Omit routine skill narration. Label inferences and actual status
(passed/failed/canceled/not-run/pending/unknown); pending/unknown is not green.
List unrun checks in one line. Guidance does not enforce behavior.
