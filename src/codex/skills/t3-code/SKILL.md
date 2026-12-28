---
name: t3-code
description: "Use inside T3 Code threads to align PAH work governance with T3 host mechanics without duplicating host rules."
---

# T3 Code Host Adapter

T3 Code is a control surface, not a sixth platform. Apply only in T3 threads.

## 1. Scope and precedence

- Follow T3's current host mechanics (threads, worktrees, dispatch, wake, cancellation, permissions); never copy them into project authority.
- Load `work-governance` before editing unless routed; nearer project authority and PAH govern authorization, scope, judgment, review, completion, and recovery.
- Pause and report conflicts on proceeding or completion.

## 2. Approvals are not read-only

- Approval modes (Full Access) and role labels (`review`) never block writes.
- State no-write boundaries in read-only briefs, use plan mode where supported, and verify `git status`/diff afterward; prefer deterministic checks over prompt prohibitions.

## 3. Delegation and main ownership

- Keep child briefs self-contained: objective, allowed scope/commands, exclusions, project rules, evidence, and no unasked writes or recursion.
- Follow T3's dispatch/continuation rules without polling; main owns decisions, writes, verification, and final responses.

## 4. Candidate fidelity

- Turn diffs cover one turn only; verify base-to-HEAD plus staged, unstaged, and untracked changes, and any isolated child's checkout path/branch.

## 5. Worktrees, state, and checkpoints

- Use repository-local `.worktrees/<safe-name>` by default; use T3's native location only if the user or project explicitly selects it.
- Before relying on checkout-local `.tmp/handoffs/` recovery (or a safe custom JSON root in that checkout), verify cleanup and pickup. If unverified, keep the checkout until work finishes or continuation is durably preserved outside it: a handoff exported in a T3 worktree disappears with it, and session-only pickup is not durable. Never silently move recovery state.
- Checkpoints are snapshots, not commits, review candidates, or license to drop unrelated edits.

## 6. Secrets, remote targets, and rules

- Use host secrets; omit secrets from briefs, scratch, and untracked files.
- Pairing links and remote targets need explicit authorization.
- Verify project authority loaded; read it explicitly if omitted.
