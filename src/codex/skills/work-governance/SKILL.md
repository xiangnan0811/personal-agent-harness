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
after the implementation is ready for review. This does not automatically
require PRDs, task archives, journals, or a fixed sequence of phases.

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
