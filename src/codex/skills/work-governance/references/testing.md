# Behavioral testing and test-first work

Choose useful feedback for the changed behavior, using current project runners and conventions. Honor explicit test-first requests; do not impose permanent tests on every change or require user approval for agent-owned test selection. [Upstream adaptation](upstream-notices.md).

## Test an independent contract

Start at public behavior or a stable externally meaningful boundary. Derive expected values from the requirement, a trusted independent oracle or explicit examples, not by rerunning the same production algorithm in the assertion. Prefer exact observable results where the contract is exact: output bytes, state transitions, authorization refusals or persisted values.

Use real collaborators where practical. Substitute at genuine slow, nondeterministic or external boundaries, not for every internal call. A mock echo, implementation-private call ordering assertion, source-wording check or copied constant does not establish user behavior. Select unit, integration or end-to-end scope according to where the failure can occur; a unit double cannot prove the real persistence, loading, routing or permission path.

When a test depends on how a substitute behaves, ground that behavior in the
collaborator's documented contract, a trusted example or an authorized observation.
For example, check how the service handles duplicate requests before assuming a
retry succeeds. If the behavior is unknown, label the assumption and limit the claim.

Cover meaningful combinations and failure/empty/boundary cases from the contract, not every syntactic branch. Keep tests resilient to harmless internal refactors and useful when the implementation is replaced.

## Useful vertical red / green cycles

For requested or useful test-first work:

1. Select one observable behavior and add the smallest meaningful assertion.
2. Observe failure for the intended missing/broken behavior, not an unrelated setup/import failure. Existing supplied candidate-bound failure evidence may establish red; do not repeat a reported failure just to prove it.
3. Implement the smallest complete slice that satisfies that behavior, without fake fallbacks or hardcoded examples.
4. Exercise the discriminating test and relevant neighboring behavior, then repeat for the next useful slice.
5. Refactor when warranted while preserving behavior, with feedback that covers the changed boundary.

Do not write a broad batch of speculative tests before learning from the first slice. Do not delete a useful failing assertion or weaken it to achieve green. When no existing test setup can exercise the required path, identify the needed real-path check rather than presenting a mock as acceptance.

## Evidence and operation

Route controllable temporary fixtures, logs and outputs through [development scratch](development-scratch.md); inspect runner side effects and authorization before execution. Report a fixed-output tool limitation precisely, not a silent system-temp fallback. Retain valid candidate-bound evidence and rerun only checks affected by changes or conditions.

Name what ran, what it observed, the candidate/conditions it covers and what remains unverified. A suggested command is not an executed check. The [completion contract](completion.md) owns real-path observable feedback, applicable review, spec synchronization and stopping; this method cannot replace those obligations with a test count or green unit suite.

## Repeatable runtime acceptance

Use the project's actual entrypoint with an independently specified outcome.
Record the candidate or deployed build, environment, relevant versions and
configuration, input/fixtures, command or procedure, and observed result.
Exercise an authorized representative path with its real dependencies where the
claim depends on them. Include a discriminating failure or boundary case when
it changes confidence in the result. Keep reusable probes in the project's
existing verification surface and disposable captures in scratch.

Report local checks, integrated candidate behavior, deployment identity and
target-environment acceptance separately. A target acceptance claim needs the
expected build, effective conditions and target observation. Attribute supplied
evidence and label skipped or unavailable checks.

## Invariants and formal methods

Use a stronger method when a consequential invariant has a tractable model and
example tests leave a material gap. Define the property from project authority,
state bounds, transitions, environment and fairness assumptions where relevant.
Choose the smallest useful tool supported by the project, such as property
tests, an exhaustive finite check, a model checker or a proof assistant.
Report tested examples, bounded exploration and proof with their actual scopes.

Validate that the check can reject a known counterexample when practical. Map
modeled transitions to implementation seams and add a real-path check where that
correspondence matters. Keep the model/check with its contract and runner,
record how to reproduce it, and update it when assumptions or implementation
change. A model result has no wider guarantee than its scope.
