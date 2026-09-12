---
name: work-governance
description: "Use for new non-trivial repository work to decide whether to proceed directly, investigate or review, retain minimal private state, or pause for a genuine user-owned decision or separately authorized risk. Do not use for trivial factual answers, simple formatting, or already-approved mechanical checks."
---

# Work Governance

Choose the lightest behavior that can complete the user's actual goal safely.
The existence of a framework, the number of files, or the number of layers is
not a reason to impose a lifecycle.

## Establish authority

Apply current system, developer, user, and nearest project instructions. When
the current project's authority and verification entrypoints are not yet known,
use `$project-adapter` automatically for bounded read-only discovery. When
prior project decisions or durable contracts may affect the request, use
`$project-memory` automatically before asking the user. Search only the minimum
relevant current contracts, code, tests, and available project memory.
Historical tasks and summaries are evidence only. When a current
contract and implementation differ, investigate whether the code drifted or
the contract became stale; do not mechanically overwrite either.

Use `$bounded-subagent-orchestration` only when independent read-only evidence
gathering would materially reduce main-thread context. Keep requirements,
decisions, edits, and final verification in the main thread.

## Harness upgrade selection

When the user requests a harness upgrade without a version, resolve the latest
stable release from the configured upstream tags using Semantic Version order
(optional `v` prefix; exclude prereleases). An explicit user version takes
precedence. Verify the selected tag and commit against the source before
planning installation; never equate a stale checkout or untagged main with the
latest release. If upstream cannot be verified or no stable tag exists, report
the unresolved selection rather than guessing. Do not downgrade implicitly.

Project instructions track this selection policy, not a fixed release number.
Keep the resolved tag, commit, and manifest version in execution evidence;
report mismatches rather than silently rewriting the upstream manifest.
Inspect the installation plan, preserve local edits and rollback, apply the
selected source, then verify installed content and adapt project-owned shared
contracts. Source changes explicitly authorized in this request may be applied
as a local overlay, clearly distinguished from the released baseline. This is
an agent workflow, not an automatic updater or a new installer CLI option.

## Repository-local worktrees

This is a location policy, not a requirement to use worktrees. Respect a
project's prohibition on worktrees and explicit user path choices. Ordinary
branch work remains valid. When an authorized task needs a new worktree:

1. Identify the owning primary checkout with `git worktree list --porcelain`
   and confirm the intended repository. Do not use a linked worktree as the
   parent or recursively create `.worktrees` inside another worktree. If the
   primary checkout is unavailable or ambiguous, resolve that before creation.
2. Resolve `<primary-checkout>/.worktrees/<safe-name>` to an absolute path.
   Use a single filesystem-safe directory name (normalize branch slashes),
   reject traversal and symlink/junction escapes, and refuse an occupied path.
   Check branch availability; never overwrite or forcibly reuse a worktree.
3. Before creation, ensure `/.worktrees/` is ignored by the primary checkout;
   verify with `git check-ignore`. Maintain the project's ignore file only
   within authorized configuration scope and on a non-default branch when
   required. If that is not authorized, request the necessary authorization.
4. Create using Git with the explicit absolute target path and intended base
   revision, then verify the registered path, branch, and actual working
   directory before edits or tests. Do not copy secrets or install dependencies
   merely because a new checkout lacks local setup.
5. Open the actual worktree directory in the IDE, or add it to the IDE workspace.
   Its changes remain separate from the primary checkout's Git change list.

For Codex App, use the explicitly created directory as a project in **Local**
mode. Do not use App-managed Worktree creation or handoff to Worktree for this
policy when those operations cannot select the required absolute target.
Do not change the global Worktree root or `CODEX_HOME` as a per-repository
substitute. If a task API cannot select the directory, report the limitation
and have the directory opened explicitly; never claim a task was relocated by
changing a shell working directory. Do not create a new task without user
authorization. Existing worktrees are not moved, deleted, or migrated by this
policy; those operations retain separate authorization.

## Route the work

- **Direct:** The requested outcome, scope, authorization, and verification are
  clear. Execute and verify without asking for process approval.
- **Evidence or review:** The user asks for analysis, diagnosis, or review, or
  implementation depends on repository facts. Remain read-only until the
  evidence establishes an authorized change.
- **Private persistent:** Cross-session, long-running, high-risk, or coordinated
  work needs recovery state. Use an available private user store containing
  only goal, scope, status, decision references, next action, evidence, and
  blockers. Creating state must not pause work or write into the repository.
- **Decision required:** After safe research, a material product, behavior,
  compatibility, risk, or authorization choice still belongs to the user. Use
  `$grill-with-docs`. If `$grill-with-docs` is unavailable, use ordinary user
  interaction with the same evidence and decision boundary.

For private persistent work, read
[references/private-state.md](references/private-state.md) and use its installed
helper automatically. Check for a matching current record before creating one,
update only on meaningful transitions, and mark it completed after verification.
Completed records remain available for seven days and are then deleted by the
helper. When no private state facility exists, continue in the current thread
rather than inventing repository artifacts.

## Adaptive intensity

Increase research, review, recovery preparation, and verification only for the
affected uncertain or risky scope. A mature project may contain a new risky
area, and a new project may still have a clear low-risk change. Return to direct
work as soon as the local uncertainty or risk is resolved.

High-risk work requires stronger evidence and an independent read-only review
when an allowed independent reviewer is available. Use `$independent-review`
after the implementation is ready for review. A request to fully review or
prepare work for release means the review scope is the complete relevant change,
not only the originally reported symptom: inspect sibling behaviors, related
query or workflow variants, shared contracts, callers, tests, configuration,
and operational paths that could be affected. Do not infer coverage from the
initial issue label. This does not automatically require PRDs, task archives,
journals, or a fixed sequence of phases.

## Continue to evidence

For authorized implementation, keep working through focused checks, failures,
repairs, and diff inspection until one of these conditions holds:

- the requested outcome is verified;
- a real user-owned decision is required;
- an operation needs separate authorization;
- an external dependency prevents further progress; or
- the requested outcome is impossible under the stated constraints.

Do not stop merely because a plan was written, code was changed, or one check
failed. Report verified scope separately from unavailable environment evidence.

## Specification synchronization gate

A commit request includes necessary in-scope repairs by the main agent.
Preserve earlier repair authorization; fix findings from review, tests,
formatting, lint, or hooks immediately, rerun affected checks, and continue
the authorized commit without routine approval questions. Never ignore
failures or bypass hooks. Read-only reviewers hand findings to the main agent;
unrelated changes and independently restricted operations remain unauthorized.

When a commit is requested or an authorized commit is about to occur, use
`$pre-commit-review` to check candidate scope and evidence coverage. Reuse valid
review and post-repair verification; do not repeat checks merely because the
user now asks to commit. If unavailable, follow the project's equivalent gate
without automatically installing skills or weakening required checks.

For authorized implementation, identify the affected authoritative specification
before editing. A spec may already be a contract, configuration catalog, or
operational guide; reuse its project-defined location instead of creating a
second spec. Record current behavior, not task chronology.

Changes to external behavior, configuration meaning or defaults, interacting
switches, cross-module effects, API/data contracts, or failure/recovery behavior
require synchronized specs and focused regression evidence before completion.
Document precedence, exceptions, and affected consumers, not just names. When a
documentation-only correction describes existing behavior, verify it against
implementation and relevant tests; do not change behavior to fit stale prose.
For a behavior-preserving refactor or editorial change, a brief evidence-based
explanation that no spec change is needed is sufficient.

Before reporting completion, name the updated spec and supporting checks, or
give the no-change reason. Missing or contradictory required specs/tests mean
the work is not complete. A changed Markdown file or a name-inventory test is
not semantic evidence. For guidance-only changes, static checks protect rule
presence; native acceptance scenarios, when required, remain separate evidence.

This gate does not authorize edits during read-only work, expand an explicit
code-only scope, or permit unrelated publication or installation. Report a
required spec update outside authorized scope as remaining work. Do not create
a task directory, journal, plan, or framework merely to satisfy this gate.

## Durable information

Persist current behavior contracts needed for implementation or operation, even
when their details can be recovered from code, and major decisions whose
rationale has lasting value. Avoid duplicating incidental implementation details. Update one
authoritative location instead of appending task chronology. The current request
does not authorize documentation or repository mutation unless its scope or the
project's rules do.
