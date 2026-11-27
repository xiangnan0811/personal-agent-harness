---
name: work-governance
description: "Use before editing for a new implementation request, including small changes, or for a new non-trivial investigation. Skip previously routed continuations, trivial answers, and direct specialist roles."
---

# Work Governance

Current instructions and nearer project authority govern. Routing never widens
what may be changed or creates tasks, plans or journals merely to classify work.
Direct specialists and assigned child roles skip it;
authorized implementation workers receive applicable constraints and acceptance.

## Fill only missing context

- Project authority or checks unknown: use `project-adapter`.
- A relevant prior decision or pin unavailable: use `project-memory` before
  choosing or asking. Investigate empty or failed lookups and code/contract
  conflicts.

## Route and continue

- **Direct:** clear, authorized work proceeds through in-scope repairs and checks.
- **Evidence:** read-only requests make no writes. Use
  `bounded-subagent-orchestration` for large separable research when installed.
  The main thread keeps decisions, writes and
  verification unless delegated implementation is authorized.
- **Recovery:** use [private state](references/private-state.md) only when
  cross-session recovery helps; otherwise stay in the conversation. On pickup,
  recheck current facts without reopening settled choices.
- **User decision:** research first, then ask only the ordinary clarification
  that remains. Use `grill-with-docs` only when the user asks for a grill or
  design stress-test, never merely because a decision is open.

## Authority and pauses

Agreed, authorized work continues through repairs, verification and
required review (`pah-review` when requested or required); progress reports are
not approval gates.

An implementation request never implies dependency installation, commit, push,
publication, consumer-project upgrades, or destructive and external actions;
each needs its own authorization. External actions include live service calls
beyond documentation lookup or search; prefer mocks or local data. A user-named
dependency may join an existing manifest; new manifests or unnamed dependencies
need approval. Research missing evidence; an unavailable environment is an
evidence limit, not a user question. Ask again only
when new evidence changes a user-owned behavior, scope, compatibility or risk
decision that current authority cannot settle, and pause only dependent work.

## Completion and on-demand procedures

Before editing, read [completion](references/completion.md) unless its current
text is already in context; it owns quality, specification synchronization and
stopping.

For continuation or coordinated execution, follow
[execution](references/execution.md). Small work needs no artifact; explicit
user route choices win.

Use `pre-commit-review` on a commit request or before an authorized commit; its
READY verdict is not permission to commit.

Read when needed:

- Development scratch: [placement and cleanup](references/development-scratch.md).
- Install/upgrade: [source selection and project reconciliation](references/upgrade-selection.md).
- Worktree: [location and isolation](references/repository-worktrees.md).
- Platform diagnostics/commands: [adapter notes](references/platform-adapters.md).
- Workflow choice or explicit methods: [method index](references/workflows.md).
