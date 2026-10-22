# Platform adapter notes

Read only the applicable section when installing/diagnosing an adapter, selecting
a native review/commit command, or creating a worktree. These notes do not load
the work router. Current platform capabilities and project instructions govern.

For explicitly requested project setup and capability selection, read
[tool coverage](../../project-adapter/references/tool-coverage.md) on demand.
It covers OMP, Codex, Claude Code, DSH and AGY without inventing new global
installers, and retains Grok. Native metadata/discovery differences require
target evidence, not an assumed equivalent directory or command name.

## Grok

After installation, `grok inspect` lists discovered rules and skills. Confirm
which source is selected: Claude, Cursor and `.agents` copies may also exist.
Report overlaps; do not delete foreign configuration to force isolation.

`grok --worktree`, `/new` worktree mode and `spawn_subagent` with
`isolation=worktree` use platform-home locations. Follow
[repository worktrees](repository-worktrees.md) with Git and an explicit path
unless the user or project overrides that policy.

## OMP

Native user `~/.omp/agent/AGENTS.md` shadows other user context such as
`~/.codex/AGENTS.md`. Native skills win on name over Codex/Claude copies.
Report overlapping rules, skills and context; do not disable the Codex discovery
provider or delete `~/.codex`. Do not write `config.yml` during ordinary harness
installation.

Native capabilities are candidates, not automatic equivalents:

- `task` may gather bounded read-only evidence. An implementation worker needs
  explicit authorization, write scope and platform capability.
- `/review` must preserve required scope, independence and evidence; otherwise
  use the independent-review skill or report unavailable independence.
- `omp commit` can split commits or edit changelogs. After pre-commit-review,
  use ordinary Git unless the native command is verified to preserve the exact
  candidate. Native-first is not native-mandatory.
- `task` with `isolated: true` and `omp worktree` use `~/.omp/wt` or another
  platform root, not the required repository-local location. Follow
  [repository worktrees](repository-worktrees.md) unless overridden. Worktrees
  do not isolate databases, ports or other external effects.
