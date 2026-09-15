# Repository-local worktrees

Load this only when creating or locating a worktree. This is a location policy,
not a requirement to use worktrees. Respect a project's prohibition on
worktrees and explicit user path choices. Ordinary branch work remains valid.

When an authorized task needs a new worktree:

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
4. Create using Git with the explicit absolute path and intended base
   revision, then verify the registered path, branch, and actual working
   directory before edits or tests. Do not copy secrets or install dependencies
   merely because a new checkout lacks local setup.
5. Open the actual worktree directory in the IDE, or add it to the IDE workspace.
   Its changes remain separate from the primary checkout's Git change list.

A platform-native worktree root is not a substitute for this policy. If the
native creator cannot select the required absolute target, use a supported
explicit-directory workflow (`git worktree add` to the path above). Only a
user or project override may adopt the platform default location. A
user-home worktrees directory is not equivalent, even when the platform
names the operation "worktree." Verify the actual created and execution
directory before reporting the policy as satisfied. Report an API limitation
rather than claiming a shell directory change relocated the task. Do not
create a new task without user authorization. Existing worktrees are not
moved, deleted, or migrated by this policy.

A separate worktree isolates the working directory and some Git state. Shared
repository configuration, test databases, ports, and other external side
effects are not automatically isolated.
