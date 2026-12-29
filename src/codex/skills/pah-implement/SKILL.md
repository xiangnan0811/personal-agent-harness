---
name: pah-implement
description: "Explicitly implement an approved request, ticket, or whole specification through integrated completion."
disable-model-invocation: true
---

# PAH Implement

Carry the approved conversation, specification or tickets. Validate the current
workspace, candidate and authorization. Preserve settled decisions. When project
authority, checks or relevant prior decisions are not in context, use
`project-adapter` or `project-memory` before choosing.

For a single ticket, read its governing spec sections or settled request and
verify prerequisites against accepted results. Resolve missing context from
current authority. Report unmet dependencies without taking on other tickets.
Verify the requested slice and its integration points. Claim only that scope.

For a whole specification, read the approved scope. When tickets exist or
slicing is requested, use
[ticket slicing](../work-governance/references/ticket-slicing.md) to validate the
dependency graph; otherwise implement the spec directly. Follow [execution](../work-governance/references/execution.md)
for the ready frontier, authorized dispatch and sequential fallback. The main
session owns integration and coverage of all required slices.

Choose feedback with [testing](../work-governance/references/testing.md) and
continue coding, repairs, verification and applicable review.
[Completion](../work-governance/references/completion.md) alone governs quality,
specification synchronization and stopping. Return observed evidence and blockers.
Implementation grants no implicit authority to commit, push, publish, install
dependencies, or take destructive or external actions. For task-relevant
public read-only checks, verify the endpoint and omit project data from the
request; credentials, project data transfers, charges and external changes
need authorization.
