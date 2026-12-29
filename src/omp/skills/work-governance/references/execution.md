# Execution contract

Use for coordinated investigation and authorized implementation continuation,
including pickup from a spec, ticket, handoff or approved conversation. This is
the single continuation method, not another router or an authorization grant. The
[completion contract](completion.md) solely owns engineering judgment,
specification synchronization, quality feedback and stopping.

## Carry the agreement, not the transcript

Keep the minimum useful execution contract in the conversation or existing
appropriate artifact:

- goal and desired observable behavior;
- settled major decisions and essential reasons, with authoritative source pointers;
- scope and exclusions, including affected consumers;
- acceptance conditions and verification obligations;
- authorization boundaries for edits, checks, dependencies, data, Git and external actions;
- delegated technical choices that the implementer owns;
- genuinely unresolved decisions, their dependencies and what evidence is missing.

Point to existing current authority instead of copying specs, conversations or
reports. Clearly distinguish agreed behavior from proposals and assumptions.
Carry any agreed outcome whose details remain open with the affected work.
Resolve it against current authority before claiming coverage. If a material
choice remains, identify what it blocks in the same conversation or artifact.
Small work can keep this entirely in-session; do not manufacture a spec, ticket,
record or handoff just to satisfy a format. A new session, tool or worker validates
current candidate/workspace facts and authorization without reopening settled
choices; reuse evidence that still covers the candidate and conditions. Missing
referenced artifacts are evidence gaps: rediscover facts or restore the needed
continuation material, never invent the prior agreement.

## Choose only useful coordination

Use uncertainty, dependencies and session needs, not file counts. Small work may
execute directly. Medium work may remain in-session, use a spec or hand off
directly. Large work may use spec → tickets → pah-implement. An explicit user
route choice governs; none of these artifacts is a universal gate.

For unfamiliar or large work, stage discovery and safe prototypes before dependent
implementation where they resolve material uncertainty. Investigation and prototypes
retain their own write boundaries; discovery is not permission to install, migrate
or publish. Do not turn pre-implementation stages into recurring implementation
approval pauses.

Prefer delegation for scoped, non-micro, separable investigation or execution
when an available host tool can do it safely within project, user and host
authorization. Sequential delegation is useful; parallelism is not required.
Where host policy permits, direct work fits small or judgment-led work, evidence
integration, or cases where delegation overhead or safety makes it unsuitable.
Do not manufacture tasks or unneeded duplicate work. Required planning and review
still apply.

Main owns goals, shared contracts, ownership, dependencies, integration and final
acceptance. Validate missing or cyclic dependencies and work the ready frontier.
Give each worker its baseline, scope, authorization and exclusions, ownership,
dependencies, acceptance and return conditions. Ready scopes may run in parallel
only with nonoverlapping writers and safe handling of shared state. Reconcile
partial results, candidate and coverage before relying on them; continue safe
independent work around blockers. When parallel dispatch or isolation is unsuitable,
serialize ready scopes in the authorized workspace, including through a serial
worker when available. If dispatch is unavailable, execute the same authorized
whole scope directly only where host policy permits; otherwise report the route
gap and continue independent work. Branch/worktree/commit/merge permissions
remain independent.

A short worker return states finished/partial/blocked, candidate/workspace and
delta, meaningful checks with conditions and results, blockers or risks and the
next action, and any added operator step or safeguard with its trigger. Point to
native artifacts or results rather than copying logs; require no report file or
arbitrary character cap.

For comparative experiments, iterative optimization or an expressly unattended
task, load [bounded runs](bounded-runs.md) for the applicable procedure.

## Planning and shared progress

Plan for an explicit major plan or significant unresolved design decisions needed
for dependent work, using real code/contracts, dependencies and observable
acceptance. A known queue or status query can proceed directly. Follow the host's
configured planning role and current policy when applicable. Planning grants neither
implementation authority nor a native mode change. Selected native modes retain
their actual permission and approval boundaries.

When authorized work needs persistent planning/progress or cross-tool pickup,
reuse its existing work record; otherwise use `work.md` in the uniquely reserved
[development scratch](development-scratch.md) directory. Small work can stay in
conversation. Keep the execution contract above, current checkout/branch/baseline
and relevant uncommitted changes, decisions versus proposals, dependencies,
completed work, verified/unrun checks, blockers, owner and next action together.
Link existing specs and evidence rather than duplicating their contents. Update
at material decisions, verification results and handoffs, not every edit.

Apply a user correction to the current task as soon as it is understood. Mark the
superseded decision, revisit dependent work and evidence, and carry the updated
direction through authorized repairs. Keep the reason and evidence for a material
choice in the existing work record if present. Promote a lasting decision only
through the project's authorized documentation process.

One executor maintains the shared record at a time. For pickup, use the exact
record path or task identity; inspect the relevant scratch candidates if unknown,
and resolve ambiguity instead of choosing the newest. Validate current workspace,
authorization and evidence before continuing, without reopening settled decisions.
Shared Markdown is portable task material, not proof of another runtime's access
or automatic loading. Give the next tool its absolute path; use existing recovery
when needed and retain referenced scratch while pickup is pending.

Native plan originals and exports remain host artifacts. After native approval
and exit, a separately authored shared work record may cite them within existing
project-write authorization; subsequent progress belongs in that record. It does
not replace project authority, grant approval, or modify the native artifact.

## Continue under existing authority

Agreed direction and implementation authorization carry through coding, necessary
in-scope repairs, verification and applicable review. Reports, ticket boundaries
and worker/session changes do not reset authorization. Carry forward the exact
scope, conditions and exclusions. Honor explicit milestones and host limits.
Batch in-scope fixes and verify progress against remaining defects. If a defect
recurs or evidence stops improving, diagnose before continuing. A new finding
alone does not require permission. If a binding limit really blocks work, check
for an existing exception, then explain the unfinished outcome and ask only for
the missing authority. Never extend a one-round grant to unrelated work.
Do not infer commit, push,
publication, dependency installation or destructive/external permission from a
request to implement.

Reask a user-owned decision only when **all** are true:

1. new evidence invalidates a material assumption;
2. current authority and prior decisions cannot settle the change;
3. it changes user-owned behavior, scope, compatibility, risk or external authorization.

Explain the concrete changed scenario and consequence; pause only dependent work
and preserve unaffected decisions. Otherwise research missing facts, choose an
in-scope technical solution and continue. An unavailable reproduction/access path
is an evidence limit, not a request for an arbitrary preference.

Use supplied candidate-bound failure evidence as evidence; never rerun a reported
failure merely to prove the user right. Run discriminating probes and checks
relevant to the changed candidate, retaining still-valid evidence. Explain a
necessary recommendation in ordinary language with an example before jargon;
a request for a demonstration does not require accepting that recommendation.

## Blocker handling

Apply the re-ask test above. A blocker stops only the dependent action; preserve
state and continue safe independent work. Capture the failed assumption
(expected, actual, evidence) in the existing work record or conversation; do not
create a ledger. Distinguish an unavailable capability from a missing permission.
For example, if a required review ran below the specified level, investigate
permitted ways to meet the standard. Preserve the gap if none works. Only offer
an exception when allowed and explain the assurance lost and cost of waiting.
Group independent decisions that can be answered now. Defer dependent branches.
Do not reconfirm commit, merge or release already granted within scope.

## Materialization boundaries

Read-only work keeps its results in conversation. Native plan-mode artifacts
follow their host tool's native placement convention and remain strictly
read-only to other tools; all other authorized temporary plans, process notes,
reports, scripts, screenshots, and build/test outputs follow
[development scratch](development-scratch.md).
Recovery follows [private state](private-state.md) and explicit handoffs follow
the handoff method (`handoff.md`); their shared `.tmp/` base does not make them disposable scratch. Do not create a task record just to export a handoff. Existing durable
contracts are not disposable process artifacts. Source work never authorizes
consumer installation, personal configuration or remote publication.
