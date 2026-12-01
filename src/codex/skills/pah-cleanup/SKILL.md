---
name: pah-cleanup
description: "Explicitly inventory and safely clean named local branches or project-owned artifacts; default to inventory, not age or path heuristics."
disable-model-invocation: true
---

# PAH Cleanup

Run only for an explicit cleanup request. Default to inventory. Cleanup is not
merge, release, deployment, or a generic disk-pressure tool.

## Scope and authority

The project's own cleanup or retirement procedure governs; discover it from
project files without asking. This method adds stop points. Resolve the
repository/worktree, mode (`inventory`, `branches` or `artifacts`), named local
targets, and the evidence source (a retained ref or the project procedure).
Report remote effects (upstream or remote branches, releases); never perform them.

With no named target or evidence source, inventory and stop. For branches, a
request to delete branches merged into a stated retained ref names its targets
by that criterion; each candidate must still pass the checks below. A user-named
directory or category ("clean tmp") bounds where to look; it does not authorize
deleting a list the user has not seen. Directory name, age, size, extension and
"regenerable" are not evidence of disposability. Never delete remote branches,
tags, releases, stashes, worktrees, recovery records, handoffs or another tool's
plan artifacts, and never prune or garbage collect. A local target does not
authorize its remote effects.

## Inventory first

For branches, report the current branch, worktrees, local branches, upstream and
remote refs, tips and reachability from the retained ref. Check the task's work
record and every registered worktree's recovery root and work record, which may
live outside the worktree; if a location is inaccessible or ambiguous, retain.
A merged branch does not make its worktree disposable: untracked evidence inside
it counts. For artifacts, report ownership, active references, pinning and
current inputs from the project procedure; with none, inventory only. Scratch
follows [development-scratch](../work-governance/references/development-scratch.md).

## Local branches

Delete only a branch that is not the retained ref or a symbolic ref, is not
checked out, attached to a worktree or mid-rebase/bisect, is not referenced by
recovery, handoff or a work record, still has the recorded tip immediately
before deletion, and is shown merged into the retained ref: by tip ancestry; for
squash/rebase merges by an equivalence you can show (such as a retained-ref
commit whose tree equals the tip's tree and whose parent is the branch's fork
point); or by the project's cleanup procedure, which replaces this generic path
when it covers branches (for example by saving tips first). A "merged" label or
a successful `git branch -d` is not proof: with an upstream, `git branch -d`
checks the upstream.

Immediately before deleting, recheck the current branch and every worktree:
`update-ref` does not enforce Git's checked-out protection and a window remains,
so do not claim the delete is atomic. Delete with
`git update-ref --no-deref -d refs/heads/<branch> <recorded-tip>`, then remove the
leftover `branch.<name>` config section if the branch is still absent. If the
delete fails, stop. Retain anything ambiguous, unmerged, checked
out or recovery-referenced.

## Artifacts

Delete only named targets covered by a project-owned procedure, applied through
that procedure, not by hand. Bind the exact path or object, the approved list or
manifest and the permitted effects first, including recursive contents and
links. Immediately before deleting, verify ownership, active references, pinning
and current inputs; before deleting a derived copy, verify its source still
exists. Tracked files are not disposable.

## Return

Before reporting completion, check the final state (for branches `git status
--short --branch` and the branch and worktree lists; for artifacts the
procedure's receipt or a recheck of the exact targets) and report mode, targets, evidence,
removed, retained, unresolved local state (such as a stale local `main` or
leftover branches) and pending authority. An inventory is not a cleanup
completion. Never report merge, release or deployment as part of cleanup.
