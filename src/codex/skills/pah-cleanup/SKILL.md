---
name: pah-cleanup
description: "Explicitly clean up the site after finished work: judge branches, worktrees, remote branches and intermediates by evidence, delete the useless, keep the valuable or unconfirmable, and leave a clean synced base."
disable-model-invocation: true
---

# PAH Cleanup

Run only for an explicit cleanup request, normally after a merge or release. The
goal is a safe, clean, low-noise site for the next task. Cleanup is not merge,
release, deployment or disk-pressure relief. A bare invocation cleans the site of
the finished work; a named scope narrows it, and a request only to look is an
inventory.

## Scope and authority

The project's own cleanup or retirement procedure governs; discover it from
project files without asking. Resolve the repository, the retained ref (normally
the default branch) and the finished work: its branches, worktrees, remote
branches, scratch and intermediates. The request covers read-only PR or MR
lookups through the configured repository client and deletion of items shown
useless within scope. A user-named directory or category bounds where to look.
Judge value, not age, size, extension or "regenerable".
Leave alone work outside this scope (other people's or other tasks' branches and
worktrees, another tool's native plan artifacts and caches), stashes, tags and
releases, and never prune, garbage collect or expire reflogs.

## Judge before deleting

Start with the current branch and any uncommitted or untracked content. Then
inventory local and remote branches (tips, upstreams, reachability from the
retained ref), worktrees, scratch and intermediates, and the work records and
handoffs of the task, including those in other worktrees' recovery roots.

- **Delete:** merged or superseded branches, worktrees with nothing of value,
  intermediates of finished or older versions whose valuable content already
  lives in the project, and handoffs and work records of finished work.
- **Keep:** unfinished or deliberately deferred work, anything a pending handoff
  or work record references, unmerged commits that still matter, tracked files,
  and anything whose source, purpose or value you cannot confirm. Report the
  kept items with the reason.
- **Valuable but not live:** archive it in the project's own convention, or leave
  it in place, as the project and the state of the work suggest.

An unmerged branch is judged, not assumed: delete it when shown superseded,
abandoned or already contained in the retained ref; otherwise keep it. Scratch
follows [development-scratch](../work-governance/references/development-scratch.md).

## Branches and worktrees

First switch to the retained ref and fast-forward it (`--ff-only`) when that is
safe: preserve uncommitted content you judged valuable (commit, archive or leave
it with a report) before switching, and report instead of forcing if local work
blocks it. Only then delete.

Follow the project's branch procedure when it has one. Otherwise check tip
ancestry first. For squash or rebase, match the merged PR or MR's recorded
head in the resolved repository to the tip being judged. Its merge result
must be reachable from the retained ref. With no PR or MR, verify there is a
commit reachable from the retained ref whose tree equals the tip's tree and
whose parent is the branch's fork point. If a required PR or MR lookup fails,
keep that branch and report why. A "merged" label or a successful
`git branch -d` is not proof.

Never delete the retained ref, a symbolic ref, the current branch, or a branch
checked out, attached to a worktree or mid-rebase/bisect. Immediately before
deleting, recheck the current branch, every worktree and that the tip is still
the recorded one; `update-ref` does not enforce Git's checked-out protection, so
a window remains and the delete is not claimed atomic.

- **Local branch:** `git update-ref --no-deref -d refs/heads/<branch> <recorded-tip>`,
  then remove its leftover `branch.<name>` config section.
- **Worktree:** `git worktree remove` without force, once its branch is merged or
  useless, it is not the current one and it holds nothing of value. A dirty one is
  judged by its content: keep or archive the valuable, and remove it only after
  the content you drop is listed and shown useless.
- **Remote branch:** this work's own merged or useless branch, only while the
  remote tip is still the recorded one (for example
  `git push --force-with-lease=<ref>:<tip> origin :<ref>`). Never the default or a
  protected branch, another person's branch, tags or releases.

If a tip changes or a deletion fails, leave that target and any dependent
deletions alone, report it, and continue with independent verified targets.

## Intermediates

Scratch and intermediates (the project's scratch directory, temporary directories
made for this work, verification downloads, old design drafts) are deleted when
they are untracked, have no open handle or pending reference, are not a formal
deliverable and are no longer needed. A handoff or work record of finished work is
disposable; a pending one is not. Immediately before deleting, check the exact
target for tracked files, symlinks and active users, and delete only what you
inspected. Another tool's disposable scratch goes only when shown disposable
(never its native plan artifacts); unknown ownership means keep and report.

## Return

Check the final state (`git status --short --branch`, the branch, worktree and
remote-branch lists, and a recheck of the deleted targets) and report what was
removed and what was kept, each with its reason, plus unresolved state (a stale
`main`, items you could not confirm). An inventory is not a cleanup completion.
Never report merge, release or deployment as part of cleanup.
