# Development Scratch

Read before creating or cleaning agent-generated development scratch, including
in direct specialist work. Reuse this reference when already current in context.
These rules guide authorized filesystem operations; they do not grant writes to
a read-only project or permission to delete existing artifacts.

## Scope and placement

All controllable temporary process notes, reports, tickets, scripts,
command logs, downloads, screenshots, disposable fixtures, build/test outputs,
ad-hoc plans and shared plan/progress records outside native plan mode belong here. The
`execution.md` planning/progress procedure owns shared work records and
cross-tool pickup; read it for those operations. PID files and
command continuation files stay in the work directory or conversation, never
fixed system-temp helper files.
Plan files produced by a tool's native plan/planning mode (across OMP, Codex,
Claude Code, AGY, Pi, and other hosts) follow that tool's native placement
and workflow conventions and are not required to live in the project-local
temporary directory; all other controllable temporary artifacts (temporary
builds, reports, screenshots, scripts, fixtures, and logs) must still use the
project-local temporary directory. Tools may inspect another tool's native
plan-mode artifacts read-only when relevant, but must never modify, overwrite,
or delete another tool's plan-mode artifacts.
Formal deliverables and current contracts are not temporary merely because
generated. Explicit recovery handoffs and JSON records under checkout-local
`.tmp/handoffs/` are continuation state, not disposable scratch; sharing the base does
not make them disposable. Project-memory/profile caches retain
their own placement contracts. Never relocate existing user artifacts automatically.

1. Follow current project rules and explicit user paths first. Otherwise identify
   the current checkout/worktree root, not the shell's module directory or the
   primary checkout of another worktree. Non-Git projects use their known project
   root; resolve an unknown root before writing.
2. Select one scratch base for the work. Reuse a suitable root `tmp`, `.tmp`,
   `temp` or `.temp` directory after inspecting its purpose and contents. An
   existing convention wins; with several equally suitable candidates prefer
   `.tmp`, `tmp`, `.temp`, then `temp`. Otherwise use root `.tmp`. Do not create
   several bases, treat tracked fixtures as disposable, or scatter files in the
   project root, system temporary directory or tool configuration homes.
3. Create only when needed, under `<base>/agent/<unique-work-id>/`. Use a safe,
   collision-resistant component and exclusive creation before any file write;
   a file tool's automatic parent creation is not an exclusive reservation.
   Keep concurrent work
   separate; give another tool the exact absolute path for authorized handoff.
   Sharing a directory does not prove another runtime can access it.
4. Reject occupied non-directory paths and symlink/junction escapes. Before
   writing in Git projects, check tracked paths and effective ignore rules.
   Within authorized write scope, add a precise root-anchored `.gitignore` rule:
   `/.tmp/` for a dedicated base, or `/tmp/agent/` for a mixed-use base. Verify
   with `git check-ignore`; never hide tracked material, untrack existing files,
   or overwrite ignore rules. When editing the tracked `.gitignore` is outside
   the authorized change (for example on a protected default branch), the same
   rule in the local, untracked `.git/info/exclude` serves instead. Read-only
   scope does not permit creating a base or editing either file; report an
   unmet prerequisite.
5. Check applicable Docker build, packaging, backup and file-watcher exclusions.
   Git ignores do not exclude files from those consumers. Update only within
   scope and report remaining exposure. Keep secrets out of scratch where
   possible; Git ignores are not access controls. Restrict new work directories
   to the current user where supported, without changing existing shared parents.

## Command routing and exceptions

Pass an explicit absolute temporary/output directory when supported. Otherwise
set `TMPDIR`, `TEMP` and `TMP` for the invoked process and its children as
appropriate; do not change global shell or tool configuration. A tool may ignore
these variables. Check controllable outputs rather than claiming universal
enforcement. Check available space before large outputs. Before repeating costly
runs, measure retained outputs and assess how further growth affects other work.

Atomic replacement intermediates may remain beside their destination for
same-filesystem replacement. Native internal paths that cannot be redirected
must be identified precisely with their limitation; they are not a general
scratch fallback. An unwritable project, sandbox/container
boundary or insufficient space is a constraint to report, not permission to
silently fall back elsewhere. In particular, an inaccessible project root does
not make a module-local scratch base valid. An alternative must be explicitly
authorized as a scratch location; general write permission does not select it.
Use that authorized alternative, or resolve the location before writing; report
its path and reason. Clean controllable exception files when safe.
Read-only adoption inspection keeps results in conversation; authorized
materialization uses this scratch convention, not an external/global substitute.

## Cleanup and handoff

- Remove authorized disposable scratch as its purpose ends, even mid-task, once
  no active consumer, recovery need or pending handoff depends on it. Keep remaining
  scratch in the project even when tidying up. Promote a
  needed deliverable to its proper destination before removing the scratch copy.
  A shared plan/progress record remains needed while its task or pickup is pending.
  Pending recovery handoffs survive scratch cleanup. Retain any still-needed
  scratch artifacts they reference; JSON recovery pruning never sweeps handoffs.
  Remove spent handoff Markdown only after its work finishes and no consumer or
  recovery need remains. Follow [closeout](private-state.md#closeout) for locked
  directory cleanup. Never remove a shared recovery root by hand.
- On failure, interruption or pending handoff, retain necessary evidence and
  report its exact path, purpose and size with the outcome. After the issue is
  resolved or handoff ends, clean artifacts that are no longer needed. An abrupt
  termination may prevent reporting; the next authorized session checks remnants.
- The user may clean manually. With applicable cleanup authorization, any tool
  may clean another tool's disposable scratch artifacts after establishing that
  they are no longer needed and have no active users; never modify or delete
  another tool's native plan-mode artifacts. Age, a directory name or an absent
  local PID alone is insufficient evidence. Unknown ownership, recovery value or
  usage means retain and report, not delete.
- Inventory the exact cleanup target, check for tracked files, active users and
  symlink/junction escapes immediately before deletion. Delete only confirmed
  disposable contents; preserve unrelated files and do not sweep a mixed base.
  No age-based automatic deletion, background cleaner or mandatory task ledger.
  Report the scope checked, failures and remaining paths. For large retained
  artifacts, explain their purpose and when they can be removed.
