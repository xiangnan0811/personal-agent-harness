# Completion contract

Read before authorized implementation, or when a specialist must assess
specification/verification requirements not already available in context.
This reference does not load the router or grant write authorization.

## Specification synchronization

Identify the existing authoritative contract, catalog, or guide before editing.
Current contracts record behavior commitments: external behavior, defaults,
configuration combinations, precedence, exceptions, affected consumers, API/data
contracts, compatibility, and failure/recovery semantics. Synchronize affected
commitments with focused regression evidence. "Recoverable from code" filters
incidental implementation details and decision rationale, not those commitments.
Major decision records explain lasting tradeoffs; do not create duplicate specs
or task history.

For behavior-preserving or editorial work, an evidence-based no-change reason
is sufficient. At completion name the spec and checks, or that reason. Missing
or contradictory required specs/tests block completion. Report necessary changes
outside authorization without making them. Read-only reviewers report gaps,
never repair them themselves. Changed Markdown or name-only tests do not prove
semantic agreement.

## Observable feedback

Complete a small observable slice, inspect its outcome, and repair failures.
Use the project's verification entrypoints. UI work checks actual states,
interactions and relevant sizes; lint/build alone is insufficient. Backend work
checks affected failure, permission and idempotency paths. Cross-service work
exercises the real contract, not only each side's mocks.

Continue authorized repairs and affected verification; stop only for a genuine
user decision, separate authorization, external blocker, or impossible outcome.
Report local tests and target-environment acceptance separately. Missing required
acceptance is not a pass. This is instruction-level guidance, not a Git hook,
CI enforcement mechanism, or new task lifecycle.

Tie verification claims to observed command/results or supplied candidate-bound
evidence. Never report an unrun command as executed; label inferences and unrun
checks explicitly.
