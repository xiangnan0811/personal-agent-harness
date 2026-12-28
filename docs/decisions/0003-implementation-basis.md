# Implementation Basis After Trellis

- Status: accepted; automatic-grilling and inherited recovery/adoption-location clauses partially superseded
- Delivery: included in the `0.9.0` release source.
- Scope: personal harness behavior in this repository

## Current supersession

The current [cross-tool contract](../contracts/cross-tool-adapter.md) supersedes
automatic grilling with explicit-only batch interviews and ordinary necessary
clarification. It also supersedes outside-project recovery/adoption-artifact
placement inherited from decisions 0001/0002: recovery/handoffs use dedicated
project-local `.tmp/handoffs/`, authorized process material uses project-local
scratch, and read-only inspection stays in conversation. Only the current
checkout's predecessor store migrates on authorized access. Global caches stay put. Identity,
revision, ambiguity and authorization decisions below remain in force.


## Context

The private-user-harness and one-time-adoption decisions remain in force except
for the superseded clauses identified above and in those records.
Later review of Trellis, grilling skills, and multi-tool use produced a
concrete implementation list. This record is that list, not a new lifecycle.

## Decision

Keep adaptive intensity: work proceeds directly when the goal, scope,
authorization, and evidence are clear. Increase research, review, and
recovery only for the affected uncertainty or risk.

Current contracts record behavior commitments. Major decision records explain
lasting tradeoffs. "Recoverable from code" filters incidental details, not
external behavior, defaults, compatibility, or failure semantics.

Identity has three layers. A Git remote identifies a repository, not a
product. Long-term pointers may be shared for one repository after an
explicit association. Workspaces and work items stay separate. A remote is
not enough to merge caches or recovery records.

Recovery records are selected by id, then by workspace and goal. Multiple
active records are not resolved by recency. Updates use a monotonic
revision. Cancelled is the only explicit abandonment state. Schema 1 records
remain readable.

Memory search degrades when some pointers are missing. An empty or unmatched
index is not proof that the project has no convention. Seeding may register
current authority files; it does not scan task history.

Always-on instructions keep triggers and boundaries. Upgrade manuals and
detailed worktree steps load on demand. **Historical, superseded for automatic
grilling:** automatic grilling could ask zero questions. Explicit grilling does
not end merely because code could be written; its current procedure batches
eligible related decisions without manufacturing questions.

Platform adapters share those semantics. Host installers are maintained as
source in this repository (originally Codex, Grok, and OMP in `0.9.0`; AGY was
added in `0.9.14`, Grok retired in `0.9.15`, Pi added in `0.9.17`, and Claude
Code added in `0.10.0`; see
[selective skill ownership](0004-selective-skill-ownership.md) and the
[installation guide](../guides/installation.md) for the current five-host
catalog). Native review, commit, and worktree commands are
candidates, not equivalents. Installing an adapter is a separate, explicit
step and is not required for this record.

Trellis compatibility remains installed as a temporary adapter and is not
part of the ordinary work route. Removing it from the default install is a
later decision after remaining Trellis projects are confirmed.

## Consequences

Helper tests and static checks protect these rules in this repository. Native
session acceptance on each coding tool remains a separate activity and is
not implied by a passing unit suite.
