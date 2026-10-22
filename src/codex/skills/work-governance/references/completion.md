# Completion contract

Implementation/review/commit reuse this current reference; read when absent.
No write authorization or router loading.

## Engineering judgment

- Understand guarantees: trace sources, callers, validation and contracts.
  Use valid internal guarantees; handle external input, new trust boundaries,
  optional states and concurrent invalidation.
- Try a direct, minimal and complete solution: no added mechanism, removal or
  simplification, project capabilities, standard library/platform, then new implementation.
  Extend only for concrete unmet obligations.
  Cover affected callers, readers/writers, migrations and regressions; avoid
  speculative consumers, compatibility, frameworks and unrelated refactoring.
- Preserve authentication, authorization, redaction, resource release, data
  integrity, transactions, real races, published client/data compatibility and
  explicit timeout/recovery requirements. Investigate unclear safeguards before removal.
- Respect error responsibilities: never disguise failure as success, silently
  repair invalid data or add unjustified coercion. Contractual defaults, normal
  empty results and display degradation are valid. Propagate errors using project
  conventions; do not scatter assertions, exception wrappers or panic.
- Evidence creates no automatic implementation obligation. Assess reachable impact
  and ownership; fix required defects. Weigh optional hardening against implementation,
  verification, operation and maintenance costs. Counts/syntax cannot substitute for judgment.

No per-branch reports, scores, approvals or proof files. Review must not reintroduce
unjustified complexity.

## Specification synchronization

Identify existing authority before editing. Synchronize changed behavior commitments
(external behavior, defaults, configuration combinations, precedence, exceptions,
consumers, API/data, compatibility, failure/recovery) with focused regression evidence.
"Recoverable from code" excludes incidental details and rationale, not commitments.
Decision records hold lasting tradeoffs; no duplicate specs/history.

Name spec/checks or an evidence-based no-change reason for unchanged behavior.
Missing or contradictory required specs/tests block completion. Report out-of-scope
changes; read-only reviewers report gaps. Markdown changes
or name-only tests do not prove semantic agreement.

## Observable feedback

Inspect an observable slice and repair failures using project checks. UI verifies
states, interactions and sizes beyond lint/build; backend verifies affected failure,
permission and idempotency paths; cross-service checks exercise the real contract.

Review the actual candidate: base-to-HEAD plus relevant staged, unstaged and
untracked material, not HEAD alone. Findings lead with a triggering scenario and
user-visible consequence, then evidence, location and remediation. Separate
verified defects, hypotheses and optional improvements. Follow native independent
review policy without importing another host's provider requirements.

Continue already authorized coding, necessary in-scope repairs, verification and
applicable review until requirements/checks pass without material unresolved
issues, then stop. Reports are not approval gates. Reinvestigate only for new
evidence, candidate/condition changes or explicit expansion; extra confidence is
insufficient. Respect existing authorization and external blockers.
Separate local checks from target acceptance; missing required acceptance is no pass.

Use observed results or supplied candidate-bound evidence. Do not rerun a reported
failure merely to reconfirm it; run discriminating/relevant checks. Never report an unrun
command as executed; label inferences and unrun checks. These are instructions,
not hooks, CI enforcement or a task lifecycle.
