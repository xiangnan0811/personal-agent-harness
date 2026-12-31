# Completion contract

No write grant or router prerequisite.

## Engineering judgment

Trace default use, callers, data, migrations and guarantees. Respect project
decisions. Prefer simplification/reuse. Validate new trust boundaries, trusting
established internal guarantees. Handle absent and concurrently invalidated state.
Preserve authentication, authorization, redaction, resource release, integrity,
transactions, race safety, published compatibility, timeouts and recovery.
Investigate unclear safeguards before removal.

Trace each blocker to a current user constraint, applicable project rule or
technical necessity. Remove self-imposed gates without a plausible trigger,
user impact and gap in existing protection. Recheck historical precautions.
If requirements conflict, hold only the affected action. Surface the specific
conflict and consequences before crossing an unresolved boundary.

Before reversing a material risk finding, identify the evidence or corrected
premise that changes it. Preserve the objection. For unresolved high-impact
disputes use required host routes and independent assessment of the original
facts without steering toward a preferred verdict. Later success cannot
establish an omitted prerequisite.

Only users may phase delivery, narrow scope or relax acceptance. Reassess future
costs and benefits when repairs neither improve outcomes nor reduce critical
uncertainty, verification crowds out delivery or resource use disrupts other work.

Avoid extra setup, deployment, upgrade, configuration, credential or manual steps.
Before adding any, let users decide after comparing responsibilities, frequency
and tradeoffs with today. Distinguish slow, empty or large states from errors.
Propagate failures by convention. Honor contractual defaults and degradation.
Never mask failures, silently repair invalid data or introduce unjustified
coercion, assertions, wrappers or panic.

## Specification synchronization

Identify authority before editing. Synchronize changed commitments (behavior,
defaults, configuration precedence/combinations, exceptions, consumers, API/data,
compatibility, failure/recovery) with focused regression evidence. Record tradeoffs
separately. Name specs/checks or justify no change. Missing or contradictory
required specs/tests block completion. Report gaps. Prose checks alone cannot
establish behavior.

## Observable feedback

Report progress, plan changes, blockers and reassessments with results, gaps,
tradeoffs and next steps. Estimate from remaining work and uncertainty.

Exercise an authorized observable slice early, including default use, real consumers,
affected upgrades and realistic failures. Check UI states, interactions and sizes
beyond lint/build, and affected backend failure, permission, idempotency and
cross-service paths. Read `testing.md` for repeatable checks or invariants.

Under native review policy cover base-to-HEAD plus relevant staged, unstaged
and untracked changes. Give trigger, impact, evidence, location and remedy.
Separate reachable defects from hypotheses and optional improvements without
widening scope. Label self-review and missing required independent review.

Continue authorized repairs and verification without report gates. Reuse evidence
matching candidate, scope and conditions. Recheck only affected paths, gaps,
conflicts and distinct requirements. Keep independent evidence separate. Never
rerun reported failures merely for confirmation. Distinguish local checks,
candidate verification, deployment and target acceptance. Required gaps block readiness.

On authorized closeout, immediately [retire spent handoffs and records](private-state.md#closeout).

Close with outcomes, gaps and decisions. Skip invented follow-ups and routine
skill narration. Label inferences and status (passed/failed/canceled/not-run/pending/unknown),
where pending/unknown is not green. List unrun checks in one line.
