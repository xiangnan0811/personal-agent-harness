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
project files without asking. Resolve the repository and finished work. For a
broader site cleanup also resolve the retained ref (normally the default branch),
branches, worktrees, remote branches, scratch and intermediates. Within the named
scope the request covers read-only PR or MR lookups through the configured
repository client and deletion of items shown useless. A user-named directory
or category bounds where to look.
Judge value, not age, size, extension or "regenerable".
Leave alone work outside this scope (other people's or other tasks' branches and
worktrees, another tool's native plan artifacts and caches), stashes, tags and
releases, and never run Git prune, garbage collect or expire reflogs.

## Judge before deleting

For a handoffs-only request, inspect only the named handoffs and their necessary
references and consumers; skip branch, worktree and remote inventory, switching,
fetching and synchronization. Preserve active, pending, unverified or still-needed
handoffs and referenced artifacts. Delete spent Markdown only after work finishes
and no consumer or recovery need remains. For all cleanup scopes follow
[closeout](../work-governance/references/private-state.md#closeout) for scoped
terminal record retirement and locked directory cleanup. Do not migrate other tasks.

For broader site cleanup, start with the current branch and any uncommitted or
untracked content. Then inventory local and remote branches (tips, upstreams,
reachability from the retained ref), worktrees, scratch and intermediates, and
the work records and handoffs of the task, including other worktrees' recovery roots.

Identify the remaining use and cost of keeping each group. Resolve uncertainty
from ownership, active consumers, pending work and authoritative copies. A past
report mentioning a file does not make it a live dependency.

- Delete merged or superseded branches, worktrees with nothing of value,
  finished handoffs and work records, and spent intermediates within scope
  after the checks below.
- Protect tracked files, unfinished or deliberately deferred work, pending
  dependencies, unique valuable changes and unresolved items. Report the use
  or specific uncertainty. Follow project conventions for valuable archives.

Delete an unmerged branch only when proven superseded, abandoned or contained
in the retained ref.

## Branches and worktrees

When branches and worktrees are in scope, first switch to the retained ref and fast-forward it (`--ff-only`) when that is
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

Apply [development-scratch](../work-governance/references/development-scratch.md)
including immediate pre-deletion checks. For a finished restore drill, distinguish
the authoritative backup and required receipt from disposable local copies and
test environments. Verify that recovery and pending work are independent of
those copies. Keep retained scratch project-local.

## Return

Recheck deleted targets and report what was removed and kept, each with its
reason, plus unresolved state. For broader site cleanup also check
`git status --short --branch`, the branch, worktree and remote-branch lists and any stale
retained ref. An inventory is not a cleanup completion.
Never report merge, release or deployment as part of cleanup.
