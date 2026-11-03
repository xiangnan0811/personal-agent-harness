# Platform adapter notes

Read only the applicable section when installing/diagnosing an adapter, selecting
a native review/commit command, or creating a worktree. These notes do not load
the work router. Current platform capabilities and project instructions govern.

For explicitly requested project setup and capability selection, read
[tool coverage](../../project-adapter/references/tool-coverage.md) on demand.
It covers OMP, Codex, Claude Code, DSH and AGY without inventing new global
installers for Claude Code or DSH, and retains Grok and AGY installers. Native
metadata/discovery differences require target evidence, not an assumed
equivalent directory or command name.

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

## AGY

Global AGY customization lives in `~/.gemini/config` (`AGENTS.md` managed block
and `skills/<name>/SKILL.md`), while CLI runtime settings live in
`~/.gemini/antigravity-cli/settings.json`. Do not edit `settings.json`,
`mcp_config.json`, `hooks.json`, `plugins.json`, or `skills.json` during
ordinary harness installation. Preserve built-in AGY skills and slash commands.
Because AGY loads all skill descriptions without parsing `agents/openai.yaml`,
do not auto-invoke skills marked `disable-model-invocation: true` unless the
user explicitly requests them.

Use AGY CLI native capabilities within project contracts:

- Native `--mode plan` / `/plan` artifacts follow AGY native conventions (such
  as `<appDataDir>/brain/<conversation-id>/`); other tools' native plan-mode
  artifacts may be inspected read-only and must never be modified or deleted.
  All other controllable temporary build/test outputs, reports, screenshots,
  scripts and fixtures still use project-local `.tmp/agent/<unique-work-id>/`.
- For bounded read-only exploration or independent review passes, prefer
  `invoke_subagent` with the built-in `research` subagent (execution-enforced
  read-only sandbox without network access) and rely on reactive wakeup rather
  than polling loops.
- `invoke_subagent` with `Workspace: "branch"` or `"share"` creates temporary
  subagent workspaces managed by AGY, not durable repository worktrees. Follow
  [repository worktrees](repository-worktrees.md) under
  `<primary-checkout>/.worktrees/<safe-name>` (`git worktree add` plus running
  `agy` in that worktree or `--add-dir`) unless overridden.
