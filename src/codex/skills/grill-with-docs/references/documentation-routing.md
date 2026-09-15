# Documentation Routing

The decision workflow does not itself authorize documentation. Follow the
target project's current rules and existing documentation structure.

## Current contracts

For current behavior commitments, use the
[completion contract](../../work-governance/references/completion.md) when its
requirements are not already available. Reuse the existing authority; do not
load the work router. The decision-record threshold below is specific to this
workflow.

## Major decisions

Create a major decision record only when all of these hold:

1. changing the decision later has meaningful cost;
2. the reason is not apparent from current code and tests;
3. credible alternatives existed;
4. future maintainers are likely to revisit the choice;
5. the project permits the document and location.

Record the problem, decision, essential reasons, important consequences, and
superseded relationship. Do not preserve complete conversations, hidden
reasoning, routine task notes, command output, or temporary research.

## No durable document

When the threshold is not met, keep temporary evidence in the current thread or
an available private task state. Do not create a project file merely to prove
that an interview or process occurred.
