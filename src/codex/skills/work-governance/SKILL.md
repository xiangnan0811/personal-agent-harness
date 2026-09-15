---
name: work-governance
description: "Use before editing for a new implementation request, including small changes, or for a new non-trivial investigation. Skip previously routed continuations, trivial answers, and direct specialist roles."
---

# Work Governance

Apply current instructions and nearer project authority. A read-only request
stays read-only. Routing never grants write authorization or requires a task,
plan document, journal, or framework. Child agents perform their assigned role
without restarting this router. Directly requested specialists use their own
skill; they need not load this one first.

## Establish only missing context

- Authority or verification entrypoints unknown: use `$project-adapter`.
- Relevant prior decisions or contracts not yet read: use `$project-memory`
  before choosing scope or asking the user, including compatibility and fixed
  runtime versions. Empty results still require bounded authority discovery;
  retrieval errors are not evidence of no decision. Investigate code/contract
  disagreement; neither automatically overrides the other.

## Route and continue

- **Direct:** goal, scope, authorization, and verification are clear. Execute
  in-scope repairs and affected checks until verified or genuinely blocked.
- **Evidence:** investigate or review the requested scope without writing.
  Use `$bounded-subagent-orchestration` only for useful independent read-only
  research when allowed; keep decisions, writes, and final verification with
  the main agent unless an implementation role is explicitly authorized.
- **Recovery needed:** cross-session or long-running work uses
  [private state](references/private-state.md). Reuse matching state and
  re-verify the current tree and change set before continuing. No state
  facility: continue in the thread.
- **User decision:** after research, an unresolved material behavior, scope,
  risk, or authorization choice uses `$grill-with-docs`. If `$grill-with-docs`
  is unavailable, use ordinary user interaction with the same boundary.

Increase investigation only for affected uncertainty; return to direct work
when resolved. High-risk work uses `$independent-review` when an allowed
independent reviewer exists. Comprehensive requests cover the whole relevant
change; repair reviews check closure and impact before expanding.

## Completion and on-demand procedures

Before authorized implementation, read [completion](references/completion.md)
for specification synchronization and Observable feedback. Reuse it while its
content remains available and current. Named verification or an evidence-based
no-change reason is required; missing required evidence blocks completion.

On a commit request or before an authorized commit, use `$pre-commit-review`
or the project equivalent. READY is not authorization. This includes in-scope
repairs without bypassing checks, not unrelated or independently restricted work.

Read only for the requested operation:

- Upgrade: [selection](references/upgrade-selection.md).
- Worktree: [location and isolation](references/repository-worktrees.md).
- Platform diagnostics/native command selection:
  [adapter notes](references/platform-adapters.md).
