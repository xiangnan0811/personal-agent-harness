# Comparative experiments and unattended execution

Read the applicable section when directed by `execution.md`. Reuse the current
task, acceptance and authorization. Keep state in the conversation or existing
`work.md`, with disposable outputs in [project scratch](development-scratch.md).

## Compare or improve an observed result

Start with a reproducible baseline and a question that can change the decision.
Set a primary observable result and constraints that a useful change must
preserve. Compare viable alternatives on the same inputs and conditions. Account
for variance when it can reverse the decision. If useful, ask authorized
independent reviewers to challenge material assumptions with counterexamples.

When a material choice remains sensitive to regressions, false triggers or
variance after focused checks, use [controlled evaluation](controlled-evaluation.md).

Make one interpretable change per experiment where practical. Check the result
and applicable acceptance before retaining it. Keep successful changes and
their evidence. Remove unsuccessful experiment changes from their owned scope,
after checking current state for concurrent edits. Use isolated scratch or an
authorized worktree when rollback cannot otherwise be established. Git rollback
alone leaves external effects such as data and deployments in place.

## Run unattended after task-specific confirmation

Before launch, propose the objective, observable acceptance, baseline,
workspace, permitted operations and data, expected external effects, time and
cost limits, progress signal and stop conditions for the actual task. Get user
confirmation before starting unattended. Use the host's verified execution,
permission and wait mechanism within the confirmed scope. If the host cannot
enforce a required boundary, pause affected unattended work and report the gap.

At each iteration, take a ready in-scope action, check the result and update
shared progress at material changes. Progress means verified work or new
evidence that changes the next decision. Track remaining resources and keep a
recoverable state. Stop at acceptance, the confirmed limit, repeated stalled
work, a required unavailable check or an authorization boundary. Record the
current candidate, completed and unrun checks, reason and exact next action.
Resume from the existing work record after rechecking it under execution.
