# Cleanup Judges Value

- Status: accepted
- Supersedes the "Cleanup defaults to inventory" section of [0006](0006-explicit-delivery-and-cleanup-methods.md); the rest of 0006 and [0007](0007-delivery-chain-ends-at-release.md) stand.

## Context

0.11.9 shipped `pah-cleanup` as an inventory-first method that deleted only
named local branches and artifacts covered by a project procedure, and refused to
delete remote branches, worktrees or handoffs. A real cleanup after the 0.11.11
release showed this was too conservative: a bare cleanup request after a merge
could delete nothing the user actually wanted gone, and every leftover (merged
remote branches, an expired handoff, intermediates of an older release) had to
be handed back for a decision the evidence already settled.

## Decisions

- **The purpose is a clean site, not an inventory.** A bare invocation cleans the
  site of the finished work; a named scope narrows it, and a request only to look
  is an inventory. The method asks the model to judge value, trusting it to do so.
- **Delete what evidence shows useless.** Merged or superseded branches
  (ancestry, shown equivalence, or the project's procedure), worktrees that hold
  nothing of value, the work's own remote branches, intermediates of finished or
  older versions and handoffs of finished work all qualify.
- **Keep what is unfinished, referenced or unconfirmable, and say why.** Deferred
  work, pending handoffs, tracked files and anything whose source, purpose or
  value cannot be confirmed stay. Valuable leftovers are archived in the
  project's convention or left in place.
- **Safety stays where a mistake cannot be undone.** Local and remote branches
  are deleted against the recorded tip after rechecking the current branch and
  worktrees; worktrees go without force; the default or protected branch, other
  people's work, tags, releases and stashes are left alone; no prune, garbage
  collection or reflog expiry.
- **A project cleanup procedure still governs when it exists.**
- **Still no enforcement.** As in 0006, this is operating guidance, not a hook or
  a gate.
