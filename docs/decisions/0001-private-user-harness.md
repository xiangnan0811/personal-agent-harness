# Private User Harness

- Status: accepted; grilling/recovery-location clauses below partially superseded
- Scope: personal agent workflow and project integration

## Current supersession

The [cross-tool contract](../contracts/cross-tool-adapter.md#explicit-interviews-and-autonomous-implementation)
supersedes the historical automatic-grilling clause: grill now requires an
explicit user request; ordinary clarification does not invoke it. Its
[recovery contract](../contracts/cross-tool-adapter.md#separate-project-local-recovery)
supersedes only recovery's outside-project location with dedicated untracked
`.tmp/handoffs/` in the current checkout (explicit non-Git project directory
otherwise). Memory/profile caches retain their global defaults and pointer/profile
roles. No existing global recovery is automatically migrated. The original
clauses below preserve historical rationale, not competing current instructions.


## Context

Trellis established useful discipline while the working practices were still
forming. Its enforced planning, specifications, task records, and review stages
helped the project accumulate durable contracts that would not otherwise exist.

After those practices matured, the same enforcement became a recurring source
of interruption. Clear work could stop for decisions already recorded, upgrades
required repeated local customization, and routine task or journal artifacts
entered repositories that may be public or company-owned. Reproducing the same
task history on every machine would also increase private state without
improving current decisions.

## Decision

Maintain a personal, user-level harness in an independent Git repository.
Reusable source may be public; personal configuration, project identity, and
runtime state remain private. Publishing source never authorizes publishing its
existing private Git history.

- Clear and verifiable work proceeds without a framework task.
- **Historical, superseded for grilling:** `grill-with-docs` remained automatically
  available through a short entrypoint for unresolved user-owned decisions.
- **Historical, superseded for recovery location only:** cross-session recovery,
  project discovery and the project-memory index stayed in bounded private state
  outside project repositories.
- Project memory stores pointers only. Authoritative content remains in current
  project contracts or a small number of major decision records.
- Major decision records may preserve material rationale and rejected
  directions; ordinary task chronology, transcripts, command logs, and review
  ceremony are not durable knowledge.
- Git tracks the generic harness and genuinely durable project knowledge. It
  does not track private recovery state, machine profiles, or routine task data.
- Project-specific rules remain authoritative over the generic harness.
- Individual habits and experience remain the primary design input. Prefer
  concise agreements and constraints over additional runtime machinery.
- Keep the harness lightweight. A plugin marketplace, automatic update service,
  and multi-user configuration center are excluded for the foreseeable future.
  A new unified cross-tool runtime and mandatory migration lifecycle are outside
  the current scope; neither is a permanent exclusion nor an approved roadmap.
  Existing safety checks for explicitly requested adoption remain authoritative.
- Trellis compatibility remains temporary and explicit for named historical
  work while current specifications are moved to tool-neutral project paths.

## Alternatives Considered

- Keep Trellis unchanged: rejected because the mandatory lifecycle and repeated
  upgrade customization now cost more than they add to established workflows.
- Remove Trellis immediately: rejected because current specifications and some
  historical decision evidence still need a controlled transition.
- Copy Trellis tasks into private state: rejected because this preserves the
  same chronology and growth problem under a different directory.

## Consequences

The independent harness can be cloned and validated on another machine without
copying project identity or local state. Business repositories receive no
routine harness tasks or journals. Durable contracts remain reviewable in their
project Git history, and the private index stays small because it points to
those sources instead of duplicating them.

Removal or movement of existing Trellis files remains a separate, explicitly
authorized repository change after replacement paths and behavior checks are
ready.
