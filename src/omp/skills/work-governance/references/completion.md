# Completion contract

Implementation, review and commit reuse this reference. Read it when absent.
Reading it grants no write authorization and requires no router loading.

## Engineering judgment

- Trace guarantees, callers, data and operational effects. Ground work in project behavior,
  conventions and settled preferences; reuse suitable components, adapting when
  needed. Use valid internal guarantees; validate external input and data at new trust
  boundaries; handle optional states and concurrent invalidation.
- Prefer no new mechanism, simplification, project/platform capabilities, then new
  code. Cover affected callers, readers/writers, migrations and regressions; avoid
  speculative consumers, compatibility, frameworks and unrelated refactoring.
  Deliver requested behavior whole; phase it only at the user's request.
- Preserve authentication, authorization, redaction, resource release, data
  integrity, transactions, real races, published client/data compatibility and
  explicit timeout/recovery requirements. Investigate unclear safeguards before removal.
- Fit safeguards to the stated audience, scale and threat model, else the simplest
  design that meets the request. Add one only for a trigger plausible in real use,
  its user-visible consequence and why existing mechanisms miss it; a check that only
  pre-empts blame is not one. Limit restrictions to affected work and continue
  independent work when safe. Counts do not replace judgment.
- Setup, deployment, upgrade, configuration, credential and manual steps are product
  surface: before implementing, state any added step against the current path for
  the user to decide; prefer simplifying or automating. Show slow, empty or large
  states as such, not as errors.
- Propagate errors by project convention: never disguise failure as success, silently
  repair invalid data, add unjustified coercion or scatter assertions, wrappers or panic.
  Contractual defaults, normal empty results and display degradation remain valid.

Avoid per-branch reports, scores, approvals or proof files.

## Specification synchronization

Identify existing authority before editing. Synchronize changed commitments (behavior,
defaults, configuration combinations/precedence, exceptions, consumers, API/data,
compatibility, failure/recovery) with focused regression evidence. Contracts retain
commitments recoverable from code; decision records hold tradeoffs. No duplicate specs/history.

Name spec/checks or an evidence-based no-change reason. Missing or contradictory required
specs/tests block completion; report out-of-scope changes and review gaps. Markdown or
name-only tests do not prove semantic agreement.

## Observable feedback

Inspect an observable slice early, using available authorized test environments/data
for representative cross-layer user paths. Check UI states, interactions, sizes and
project conventions beyond lint/build; exercise affected backend failure, permission,
idempotency and cross-service paths. Read `testing.md` for repeatable checks or invariants.

Review the actual candidate: base-to-HEAD plus relevant staged, unstaged and untracked
material. Findings lead with a trigger and user impact, then evidence, location and
remediation. Separate defects (a trigger reachable in the stated use), hypotheses and
optional improvements, which never widen the change; follow native
review policy without importing another host's requirements. Label self-review; report
missing required independent review as a gap, not ready.

Continue authorized work until requirements pass without material issues. Reports are
not gates. Reuse observed/supplied evidence when candidate and conditions match and
scope is covered; retain unaffected evidence. Recheck only drift-affected evidence,
gaps, conflicts, unmet acceptance or independent-review requirements. Independent
reviewers retain their own evidence. Never rerun reported failures to reconfirm them.
Distinguish local checks, candidate verification, deployment and target acceptance;
required gaps block readiness.

Distinguish known/unknown outcomes. Status: passed/failed/canceled/not-run/pending/unknown;
pending/unknown is not green. Label inferences and unrun checks; never claim an unrun
command ran. Acknowledge mistakes, repair in-scope problems and continue; report what
changes the user's next decision, unrun checks in one line, without invented
percentages or repetitive disclaimers. Guidance
is not hooks, CI or a lifecycle.
