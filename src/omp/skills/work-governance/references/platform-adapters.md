# Platform adapter notes

Read only the applicable section for host planning, adapter installation/diagnosis,
native review/commit commands, or worktree operations. These notes do not load
the work router. Current platform capabilities and project instructions govern.

For explicitly requested project setup and capability selection, read
[tool coverage](../../project-adapter/references/tool-coverage.md) on demand.
All five targets have user-home installers. Verify each target's actual
discovery and invocation behavior.

## OMP

Native user `~/.omp/agent/AGENTS.md` shadows other user context such as
`~/.codex/AGENTS.md`. Native skills win on name over Codex/Claude copies.
Report overlapping rules, skills and context; do not disable the Codex discovery
provider or delete `~/.codex`. Do not write `config.yml` during ordinary harness
installation.

### Coordination and frontend work

Apply [execution](execution.md) and current OMP policy using native `task` for
authorized, bounded assignments. Main retains shared decisions, integration and
evidence; give workers disjoint ownership and acceptance. Independent work may
run in parallel or serially as ownership and dependencies allow. Consume native
notifications rather than polling; use argument-free native `wait` only when blocked
on work the caller owns or an eligible direct response it is owed, as host policy
permits. Do not wait on another session's jobs or services, invent job IDs, or
dispatch duplicate work. If parallel dispatch is unsuitable, use a serial worker;
if dispatch is unavailable, work directly only as host policy permits. Mandatory
host routes remain binding; report an unavailable route and continue independent work.

Follow the configured roles, not a fixed sequence. Where these frontend roles are
configured, Opus (`frontend-engineer`) owns design-heavy UI and may finish its
inseparable implementation; Gemini (`gemini-frontend-engineer`) implements
independently scoped work using approved patterns. Material UI normally gets one
relevant read-only `frontend-qa-fast` pass; report a QA gap if that pass is
unavailable. Reuse equivalent evidence for the same candidate and conditions when
it satisfies current host QA requirements. Do not add a stage solely for a handoff,
invent a replacement provider, or treat QA as the configured independent GPT review.
Required host review and its independence remain unchanged.

The native edit and context details below were inspected in OMP 19.4.8; recheck
other versions and effective settings rather than assuming identical behavior.

### Native edit recovery

Use the native edit help, narrow visible ranges and the current snapshot tag; do
not copy its syntax into project policy. For `unseen_lines`, use the native reveal
when available or read the missing range. Mismatch rows returned by the tool count
as seen under the returned tag, even when that tag is unchanged. For `stale_tag`,
use the current shown context and tag, or reread the affected range if needed.

The exact native trigger for `ambiguous_boundary` is unverified. Consult the
diagnostic and reread the actual local construct or gap; use explicit, unambiguous
visible anchors or a line range when it matches the intended edit. Do not assume
a specific triggering mechanism. Do not blindly retry an identical rejected edit,
read the whole file or replace it wholesale to evade the guard, or bypass it with
shell writes.

### Context and session lifecycle

Leave automatic and mid-turn compaction and Snapcompact to the effective native
configuration; their availability and behavior are conditional. Continue related
work in the same session and use existing authority/evidence to restore missing
facts with targeted reads. Optional manual compaction is for actual context pressure
or a material transition, not a fixed threshold or a routine phase gate.

In the owning session, `/handoff [focus]` is `/compact handoff [focus]`: it
compacts the same session, not a new one, and does not guarantee a handoff file.
If help is warranted, suggest `/handoff` with at most one short focus line. The
owning SDK can call `session.compact(focus, { mode: 'handoff' })`; RPC compaction
belongs to the process owning that session. Ordinary task or Eval does not expose
slash commands as a bridge into another live session. An owning RPC's optional
`get_state.contextUsage` is an estimate, not a guarantee of future headroom; do
not invent thresholds or monitoring. Native Advisor context may reset on compaction;
its advice is not an independent review or approval.

Before switching sessions or suggesting optional manual compaction, account for
active jobs, pending approvals, selected Native Plan and review blockers in their
owner; resolve them or preserve the needed state through existing supported surfaces.
Do not assume live jobs or approvals transfer, recreate them, or invent session APIs.
In particular, `/new` cancels owned async jobs and clears queues and tool state.
Do not automate prompt maintenance or create a recovery artifact for routine
compaction. For an explicitly requested durable recovery handoff, use the separate
`matt-handoff` method.

### Planner, native Plan and Slow

Use the configured `planner` custom agent, bound to `@planner`, for an explicit
major plan or before dependent implementation requiring significant unresolved
design, cross-layer coordination, security, persistence/migration,
concurrency/lifecycle or rollout/recovery decisions. A known queue or status query
can proceed directly unless a current host route requires otherwise. Follow any
additional current host planning triggers.
Reuse an applicable settled plan; mechanical or clearly low-risk work stays direct.
This is a dedicated planning stage, not a new native mode or ordinary main-only
analysis. Models and effort come from user-maintained role/agent configuration.

Main supplies the goal, current checkout/baseline and changes, project authority,
scope/authorization, settled decisions, acceptance and available evidence, including
the shared work record when present. Planner may inspect the project with explicitly
read-only tools; it returns grounded choices/reasons, dependencies and ordered work,
verification, evidence gaps and genuinely user-owned decisions, including each added
operator step against the current path and each safeguard's trigger (completion's
proportionate safeguards). Main owns architecture, checks the result against current
code/contracts, resolves material gaps and maintains the shared plan/progress under
[execution](execution.md).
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
planning alone does not require another Slow pass. In OMP 19.2.1 the toolless,
stateless Eval `completion()` accepts the `smol`, `default` and `slow` tiers or a
user-tagged model agent (`m<N>`), not a `planner` role; use the custom agent
mechanism for Planner. Reverify versioned APIs
before adopting them. Keep these role/dispatch choices local to OMP.

Persistent `RULES.md`, `WATCHDOG.md`, `references/ORCHESTRATION.md`, `config.yml`
and custom agents remain user-maintained. Source edits and ordinary installation
do not edit them; report conflicting old Plan mandates or missing Planner setup
for manual reconciliation rather than claiming this source upgrades a live session.

Native capabilities are candidates, not automatic equivalents:

- `task` may gather bounded read-only evidence. An implementation worker needs
  explicit authorization, write scope and platform capability.
- `/review` must preserve required scope, independence and evidence; otherwise
  use the pah-review skill or report unavailable independence.
- `omp commit` can split commits or edit changelogs. After pre-commit-review,
  use ordinary Git unless the native command is verified to preserve the exact
  candidate. Native-first is not native-mandatory.
- `task` with `isolated: true` and `omp worktree` use `~/.omp/wt` or another
  platform root, not the required repository-local location. Follow
  [repository worktrees](repository-worktrees.md) unless overridden. Worktrees
  do not isolate databases, ports or other external effects.
- If a watcher or stream ends while a check is still pending, or exits non-zero
  on a transport error (TLS, EOF), report `pending` or `unknown` and re-query the
  authoritative status; a transport ending is neither green nor a red check.

## Codex

Use the selected Codex home and `skills/list` on the app server when available
to inspect discovery and source paths. Explicit-only skills carry the native
`agents/openai.yaml` invocation policy. Verify effective project authority and
invocation in a fresh session. Honor the selected native Plan and permission
settings. Use available native delegation only within the authorized scope.
Choose a native read-only review surface only if it can cover the entire
candidate and required independence. Otherwise use an authorized separately
scoped review session, or report the gap. A native goal or session continuation
does not establish permissions or resource limits for unattended work. If
native context compaction drops earlier decisions or evidence, re-read the
current authority/candidate and project-local work record; do not claim retained
context. Report the evidence limit rather than treating compaction as a PAH
failure.

## Claude Code

Use `install_claude.py` with the effective `--claude-home` (`CLAUDE_CONFIG_DIR`
or the native default). It owns one marked `CLAUDE.md` block and selected skill
directories. Skills use Claude Code's native `disable-model-invocation` flag.
In Claude Code 2.1.332 a personal `code-review` skill shadows the bundled
`/code-review`. PAH uses `pah-review` and `pah-pr` across hosts, leaving
the unqualified command names to Claude and other providers. Check the
active profile's slash menu for availability. Claude hides explicit-only skills
from model invocation, so the model never starts one on its own. A plain request
for one in the user's own words is an explicit request: read its `SKILL.md` in
the selected config directory's `skills/` (config-directory skills win same-name
collisions with project skills) and follow it; ask briefly only when the request
is ambiguous. Reading that file needs `Read` access to the skills directory;
when a read is denied, report it and offer the slash command instead.
Recheck native discovery and project `CLAUDE.md`, imports and local rules in a
fresh session. Preserve settings, agents, plugins, hooks and commands.

For explicitly authorized delegation, use the available native agent tools with
the narrowest supported permissions and verify the result was independent and
covered the actual candidate. Honor native Plan and permissions. Use a separately
authorized repository worktree when required by the project. Native `/loop` or
background sessions can run only a task confirmed under `bounded-runs.md` with
verified scope, resource limits and stopping behavior. Otherwise run interactively
or resume the project-local work record in a later session.

## AGY

Global AGY customization for both **Antigravity App** (desktop) and **Antigravity CLI**
lives in `~/.gemini/config` (`AGENTS.md` managed block and `skills/<name>/SKILL.md`),
while CLI runtime settings live in `~/.gemini/antigravity-cli/settings.json` and App
settings live in the App UI and per-project settings. For App projects running over
SSH on a remote Linux host, agents load `~/.gemini/config` from that remote host.
Do not edit `config.json`, `settings.json`, `mcp_config.json`, `hooks.json`,
`plugins.json`, `skills.json`, `rules/`, `plugins/`, or `agents/` during ordinary
harness installation. Preserve built-in AGY skills and slash commands.

Explicit-only skills (`disable-model-invocation: true`) remain hidden from the
model's skill catalog and are invoked explicitly via `/<skill-name>`. Honor native
slash expansion on both surfaces; ordinary clarification never starts an interview:

- **Antigravity App:** Inspect project-effective rules, skills, plugins, and
  custom agents in **Settings -> Projects -> `<project>` -> Customizations**
  (note that multiple personal rule files—`AGENTS.md` and `GEMINI.md` under
  `~/.gemini/` and `~/.gemini/config/`—each list as `user_global`), and inspect
  global install paths/manifests in **Customizations -> Installed** (hover the
  **Global** badge). The App rereads rules and skills before each turn without
  `/skills reload`. It does **not** read the CLI-only
  `~/.gemini/antigravity-cli/skills/` or `~/.gemini/skills/` roots. Unlike
  Claude Code's startup imports, AGY App relies on the model following the
  managed rule to read `work-governance` and `references/completion.md` before
  editing. For a generic explicit-only workflow requested in prose without slash
  expansion, direct the user to `/<skill-name>` (such as `/grill-with-docs` or
  `/pah-implement`). When the user explicitly specifies **PAH** as the provider,
  first inspect workspace customization sources up to the repository root
  (`.gemini/config.json` `personal_customization_dir`, `.agents/` skills, and
  `skills.json` `exclude`/`include_only`/`entries`/`inherits`): if a higher-priority
  workspace or personal-folder skill shadows global PAH, or a manifest exclusion
  hides it with no other provider, report that shadowing or unavailability
  instead of advising `/<skill-name>` as PAH; if global installation or
  effective selection cannot be verified in-session, disclose that limit and
  point the user to **Settings -> Projects -> `<project>` -> Customizations**.
  Do not treat `agy -p "/skills"` as App-authoritative (`agy` CLI may be absent,
  blocked by the App's sandbox, or resolve CLI-only providers the App ignores),
  and never guess a sibling file path that could bypass exclusions or shadowing.
- **Antigravity CLI:** AGY CLI 1.5.18+ registers explicit-only skills as slash
  commands (`model_invocable: false`). For an explicit request without expansion,
  resolve the exact name in the current workspace's
  `agy -p "/skills" --output-format json` (`command.data.skills`). Filter the JSON
  by name before returning command output to the model, and read the selected
  `path` within host permissions. If the user specifically requested PAH as the
  provider and a different provider owns that name, report the shadowing instead
  of treating that provider as PAH. If a sandbox prevents listing the same profile,
  report the failed lookup and suggest the native slash command. A successful
  listing without the name means the skill is unavailable there. Report unreadable
  files and keep manual reads distinct from native slash expansion. Use
  `/skills reload` to refresh skill commands in an open TUI. A `~`-prefixed skill
  path is not reliably expanded; use the absolute path listed by the native skill
  surface or the slash command. Confirmed Plan-mode hook denial and host
  quota/deadline failures are policy/resource limits, not authorization; report
  the boundary and stop dependent work.

Check actual providers and rule sources: on CLI, `~/.gemini/antigravity-cli/skills/`
and `~/.gemini/skills/` outrank workspace and config skills (even with manifest
exclusions), and CLI 1.5.16+ adds `~/.agents/skills/` (Gemini skills win same-name
collisions). On App, precedence is repository personal folder
(`personal_customization_dir`) > workspace `.agents/` and manifests >
`~/.gemini/config/` and personal manifests > built-in. Rules accumulate across
applicable project files, `AGENTS.md` and `GEMINI.md` in both `~/.gemini/` and
`~/.gemini/config/`, and `~/.gemini/config/rules/*.md`. Verify changed rules in a
fresh session.

Use AGY App and CLI native capabilities within project contracts:

- When a Planner or App Orchestrator hands implementation to an Executor, load
  governance and `references/completion.md` before handoff. Carry scope,
  authorization, and acceptance into the plan. Include
  `references/development-scratch.md` when planning controllable temporary outputs.
  Preserve a planning-only request.
- Native `/plan` (and CLI `--mode plan`) artifacts follow AGY native conventions
  (such as `<appDataDir>/brain/<conversation-id>/`) and keep their native
  read-only and approval boundaries (including App Artifact Review and `Proceed`).
  Other tools' native plan-mode artifacts may be inspected read-only and must
  never be modified or deleted. All other controllable temporary build/test
  outputs, reports, screenshots, scripts, and fixtures still use project-local
  `.tmp/agent/<unique-work-id>/`.
- For bounded read-only exploration or independent review passes, prefer the
  built-in `research` subagent (`invoke_subagent`) with reactive wakeup rather
  than polling loops. Because a same-name custom agent in the repository
  personal folder, workspace `.agents/agents/`, or `~/.gemini/config/agents/`
  overrides the built-in `research` agent, verify the effective selected agent
  and its actual permissions before claiming execution-enforced read-only,
  no-network proof in independent review. `/agents` lists custom agents only: an
  empty list shows no override, not the built-in agent's permissions, which
  subagents inherit from the parent session; prove read-only behavior through
  runtime tool boundaries and a before/after worktree comparison. Native `/grill-me` coexists with
  `grill-with-docs` without collision. Multi-agent orchestrators (`/swarm`,
  `/teamwork`, `/boost`, `/run-workflow`) and custom subagents stay opt-in
  within current write scope; autonomous or scheduled runs (`/goal` and
  `/schedule` on App and CLI, plus App-only `/automation`) require task-specific
  confirmation under `bounded-runs.md`.
- Neither `invoke_subagent` (`Workspace: "branch"` or `"share"`) nor Antigravity
  App's **New worktree mode** substitutes for the repository-local
  [repository worktrees](repository-worktrees.md) location
  (`<primary-checkout>/.worktrees/<safe-name>`) without an explicit user or
  project override. By default, create worktrees with `git worktree add` to that
  path and add/open that worktree folder in the App Project (or run `agy` there /
  pass `--add-dir` in CLI). Before relying on recovery across App worktree cleanup,
  verify retention and pickup.
- In Antigravity App multi-folder Projects, shell commands default to the first
  listed folder. Verify the target checkout root before edits, tests, or scratch
  writes, and always pass the intended repository explicitly with `--project` to
  PAH helpers.
- Under the AGY terminal sandbox (App Default/Auto; CLI `--sandbox` or Auto),
  shell commands are isolated to project folders, plus `read_file`-allowed paths
  mounted read-only. Distinguish two failure modes and report the boundary
  explicitly: (1) if the sandbox cannot read or execute installed helper scripts
  under `~/.gemini/config/skills/.../scripts/`, changing `--state-root` cannot
  launch the script—request an explicit permission grant (such as `read_file`
  on the skills directory) or an approved unsandboxed run; (2) if the script can
  run but the default global `project-memory` or `project-adapter` cache root is
  inaccessible, request permission/unsandboxed approval for the default store or
  pass an authorized external `--state-root` outside the protected target
  checkout (both `project_memory.py` and `project_adapter.py` use
  `--state-root`; never silently relocate state inside the target checkout).

## Pi

Pi's agent home defaults to `~/.pi/agent`; `PI_CODING_AGENT_DIR` overrides it.
Pass the effective path with `--pi-home`; the installer does not read that
variable. Use a separate agent home: the installers
detect a recorded platform and refuse to replace another platform's managed
block in `plan`, `rollback`, and `recover`. If provenance is unknown and the
recorded backup is unavailable, refuse rather than overwrite an entrypoint of
unknown ownership.
Global customization is the agent-home `AGENTS.md` plus `skills/<name>/SKILL.md`;
project resources live under `.pi/`. A same-directory `AGENTS.override.md`
replaces `AGENTS.md`/`CLAUDE.md`, while project `.pi` settings, extensions, and
skills require project trust. Inspect the effective source before assuming the
managed block applies. Do not edit `settings.json`, `auth.json`, `models.json`,
`models-store.json`, `mcp.json`, `keybindings.json`, `trust.json`, `extensions/`,
or installed packages during ordinary harness installation. Preserve built-in
tools, packages, and slash commands.

Pi has no mandatory Plan mode or subagent system. Do not assume a `planner`
role, native `task` dispatch, or native plan artifacts. Verify an installed
extension's capabilities, model/effort, dispatch/wait behavior, and write scope
before use; otherwise work directly within current permissions and use a project-local
work record when needed under [execution](execution.md). If an extension is required
by current authority and unavailable, report the route gap; do not emulate another
host. Extension-created worktrees follow
[repository worktrees](repository-worktrees.md); a platform or temporary
workspace outside `<primary-checkout>/.worktrees/<safe-name>` is not a substitute.

Pi loads skill descriptions and honors `disable-model-invocation: true`; do not
auto-invoke explicit-only methods such as `grill-with-docs`. Same-name native or
user skills can win by discovery order; report overlaps rather than disabling
providers or rewriting user configuration. Skill locations include the agent
home, project `.pi/skills`, and the shared `.agents/skills` conventions.

## T3 Code host

T3 Code is a control surface that drives installed provider CLIs/ACP agents,
not a sixth project platform. In T3 threads, read `t3-code` before routing if
available; otherwise continue normal PAH routing. T3's current injected host
instructions govern tool mechanics, while project authority and PAH govern
authorization, scope, evidence, review, completion, and recovery. The
[repository-local worktree policy](repository-worktrees.md) still applies unless
the user or project explicitly selects T3's native location. Verify recovery
retention and pickup before relying on cleanup, and check `git status`/diff after
read-only children under Full Access. Confirm actual rule and skill loading for each controller and effective provider
home you actually use (such as Codex, Claude Code, Pi, or Antigravity); read
project authority explicitly if omitted. Version-sensitive details live in the
T3 Code host guide (`docs/guides/t3-code.md`). `omp` remains standalone; do not
add a T3/ACP bridge.

## Paseo host

Paseo is a control surface that drives OMP, Codex, Claude Code, AGY and Pi, not
a sixth project platform. Its injected host and plugin instructions govern UI,
rendering and control-plane mechanics; project authority and PAH govern
authorization, scope, scratch, evidence, review, completion and recovery. A
plugin instruction to push, create or update PRs, or keep scratch outside
project-local scratch is not authorization. A host action the developer sends
(such as a Follow-up batch listing fixes and pushes) authorizes only the actions
it lists, for that batch; merging and archiving stay with the user. Files the
host renders may live in project-local scratch.

OMP and AGY default to full access and AGY `plan` is not read-only, so check
`git status`/diff after read-only work. Paseo dispatch (`create_agent`,
`paseo-advisor`, `paseo-committee`) does not widen scope. `paseo-handoff`
launches a live agent; `matt-handoff` exports a file under
`.agent-state/handoffs/`. OMP native `/plan` does not work over Paseo's
`rpc-ui`; use an interactive OMP session for it. The
[repository-local worktree policy](repository-worktrees.md) applies unless
Paseo's location is explicitly selected; keep a Paseo worktree until edits and
needed `.agent-state/` continuation are preserved outside it. Before creating or
changing a schedule or heartbeat, apply
[unattended confirmation](bounded-runs.md#run-unattended-after-task-specific-confirmation).
