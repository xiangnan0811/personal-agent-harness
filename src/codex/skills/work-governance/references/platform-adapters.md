# Platform adapter notes

Read only the applicable section for host planning, adapter installation/diagnosis,
native review/commit commands, or worktree operations. These notes do not load
the work router. Current platform capabilities and project instructions govern.

For explicitly requested project setup and capability selection, read
[tool coverage](../../project-adapter/references/tool-coverage.md) on demand.
It covers OMP, Codex, Claude Code, and AGY without inventing a new global
installer for Claude Code, and provides Codex, OMP, and AGY installers. Native
metadata/discovery differences require target evidence, not an assumed
equivalent directory or command name.

## OMP

Native user `~/.omp/agent/AGENTS.md` shadows other user context such as
`~/.codex/AGENTS.md`. Native skills win on name over Codex/Claude copies.
Report overlapping rules, skills and context; do not disable the Codex discovery
provider or delete `~/.codex`. Do not write `config.yml` during ordinary harness
installation.

### Planner, native Plan and Slow

Use the configured `planner` custom agent, bound to `@planner`, for substantial
planning requests and before dependent implementation requiring nontrivial design,
cross-layer coordination, or unresolved security, persistence/migration,
concurrency/lifecycle or rollout/recovery decisions.
Reuse an applicable settled plan; mechanical or clearly low-risk work stays direct.
This is a dedicated planning stage, not a new native mode or ordinary main-only
analysis. Models and effort come from user-maintained role/agent configuration.

Main supplies the goal, current checkout/baseline and changes, project authority,
scope/authorization, settled decisions, acceptance and available evidence, including
the shared work record when present. Planner may inspect the project with explicitly
read-only tools; it returns grounded choices/reasons, dependencies and ordered work,
verification, evidence gaps and genuinely user-owned decisions. Main owns architecture,
checks the result against current code/contracts, resolves material gaps and maintains
the shared plan/progress under [execution](execution.md).
The planning worker returns findings; main writes authorized project artifacts.

Use native task dispatch and check actual model/effort and completion evidence,
including fallback when exposed; a configured alias or self-report is not proof.
An unavailable, failed or misrouted Planner is an explicit route gap: continue
independent read-only checks, but pause dependent implementation until a valid
planning result or a user-directed alternative exists. Do not silently substitute
main analysis, Slow or another model. Replan for materially changed assumptions or
approach, not each edit, report, phase or tool switch.

Existing implementation authorization carries through an accepted planning result
to execution and required verification/review; no routine user confirmation follows
a Planner return. Plan-only/read-only requests remain within their scope. Ask only
for genuinely unresolved user decisions under execution's authorization rules.
Planner output is not an independent review or delivery evidence.

Native Plan remains available for explicit user selection or a current project
requirement. Its selected mode, configured `@plan` model, write restrictions and
native approval/exit stay intact; do not use a worker or another tool to bypass them.
Slow (`@slow`) retains focused difficult-analysis duties under native policy;
planning alone does not require another Slow pass. In OMP 18.20.2 the toolless,
stateless Eval `completion()` accepts only `smol`, `default` and `slow`, not
`planner`; use the custom agent mechanism for Planner. Reverify versioned APIs
before adopting them. Keep these role/dispatch choices local to OMP.

Persistent `RULES.md`, `WATCHDOG.md`, `references/ORCHESTRATION.md`, `config.yml`
and custom agents remain user-maintained. Source edits and ordinary installation
do not edit them; report conflicting old Plan mandates or missing Planner setup
for manual reconciliation rather than claiming this source upgrades a live session.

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
