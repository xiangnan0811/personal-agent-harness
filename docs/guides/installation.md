# Installation and Recovery

[Documentation index](../README.md) · [Quick install](../../README.md#quick-install)

Run installer commands from the selected harness source checkout. Python 3.11+
is required; all installers use the standard library. Installing guidance into
a tool home is separate from editing this source and requires explicit
authorization for that target.

See [Quick install](../../README.md#quick-install) for this checkout's version.
All five installers share the same selected
catalog. Project setup and home installation have separate scopes.

## Select a release

For an upgrade without a specified version, select the latest stable upstream
tag by Semantic Version order, excluding prereleases. An explicit version
overrides that default. Verify the upstream tag and commit before using that
source; local tags and the current checkout alone do not establish the latest
release. The installer does not fetch or select releases.

Report any tag/manifest version mismatch without rewriting the release.
Authorized local source changes are an overlay, not a released version.

The complete manifest and Semantic Version are validated before managed sources
are inspected. Applying an older candidate over a newer installed release is
refused. Use the recorded rollback command to restore the preceding installation.

## Include the invoking project

An AI-assisted installation/upgrade requested in a consumer project includes
reconciling that project's existing PAH-derived instructions, unless you request
only the tool-home update. Capture the consumer checkout before changing cwd to
this source. Read the selected source's
[installation/upgrade procedure](../../src/codex/skills/work-governance/references/upgrade-selection.md),
even if the running session already loaded an older installed copy.

The agent follows the
[project reconciliation procedure](../../src/codex/skills/work-governance/references/project-upgrade.md):
inspect root, inherited, native and nested instruction sources; follow their
instruction-bearing links/includes and conditional references; compare meaning
with the selected PAH source; repair obsolete inherited rules at their owning
sections. This includes workflow, command/provider, approval, review, storage and
verification conventions. Preserve deliberate project decisions and unrelated
local edits, and resolve material ambiguous conflicts before changing them.
Keep short entrypoints and existing on-demand documentation structure.

The Python installers still manage only their explicit tool homes. Successful
`plan` and `apply` print a project-reconciliation reminder and the selected source
procedure path to **stderr**; apply's JSON stdout remains parseable. The reminder
does not establish project inspection or authorize edits. The executing agent
performs that semantic work, also when all managed home actions are unchanged.
Verify the actual host's loading and precedence following the home operation.

Report tool-home verification, project changes or inspected no-op, unresolved
references/conflicts, and fresh-session loading evidence separately. Explicit
home-only work can finish while project reconciliation remains excluded. A source
checkout change never authorizes an installation into another project or home.
Retain a scoped pre-edit project baseline: installer rollback restores home
payloads only. If either stage fails, report partial status and reconcile the
project with the version actually installed; do not reset unrelated project edits.
A rollback does not reverse checkout migration. With an older helper, inspect
migrated records using `--state-root <checkout>/.tmp/handoffs` and open the
reported Markdown path directly. Avoid concurrent writes from different versions.

## Inspect and apply

Every installation starts with `plan`. Review its actions and replace `PLAN_ID`
with the returned id before running `apply`. All installers require an explicit
home argument; the examples below use conventional locations.

The chosen home must already exist as a normal directory without symlink or
junction components. Initialize the intended tool/profile home, or explicitly
create that directory before planning. The harness does not install the coding
tool or create its home; `plan` reports a platform-specific error for a missing
directory and makes no changes.

- First adoption of an existing managed target also requires `--adopt-existing`,
  including when its content already matches the candidate.
- Later local changes to managed content are conflicts and are not overwritten.
- Removing retired directories or marked blocks requires `--allow-removals` and
  the matching `--expected-plan`. Modified retired content is never removed
  automatically.
- OMP, AGY and Pi report a retirement conflict when a skill contains unmanaged
  entries such as `agents/`. Move the unmanaged content to a separately owned
  location before replanning the retirement.
- Overlapping, excluded, reserved, and non-canonical manifest targets are rejected
  before installation. Text outside managed blocks is preserved.

### Codex

The installer copies the shared skills and manages two marked blocks in the
Codex user `AGENTS.md`. It does not manage `config.toml`, system skills, agent
definitions, project files, secrets, caches, or task history.

Linux/macOS:

```sh
python3 scripts/install_codex.py plan --codex-home "$HOME/.codex" --show-diff
python3 scripts/install_codex.py apply --codex-home "$HOME/.codex" --expected-plan PLAN_ID
```

Windows PowerShell:

```powershell
python scripts/install_codex.py plan --codex-home "$HOME\.codex" --show-diff
python scripts/install_codex.py apply --codex-home "$HOME\.codex" --expected-plan PLAN_ID
```

### Claude Code

Use the effective Claude Code config directory. The installer owns selected
`skills/<name>` directories and a marked block in user `CLAUDE.md`. Settings,
custom agents, commands, hooks, plugins and text outside the block belong to the user.

```sh
CLAUDE_PAH_HOME="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
python3 scripts/install_claude.py plan --claude-home "$CLAUDE_PAH_HOME" --show-diff
python3 scripts/install_claude.py apply --claude-home "$CLAUDE_PAH_HOME" --expected-plan PLAN_ID
python3 scripts/install_claude.py rollback --claude-home "$CLAUDE_PAH_HOME"
```

For PowerShell, set `$claudePahHome` from `$env:CLAUDE_CONFIG_DIR` or
`Join-Path $HOME '.claude'`, then use `python` and `--claude-home "$claudePahHome"`.
Use `recover` with the same home if an installation transaction was interrupted.

The known 0.9.16 manual installation is recognized from its recorded source
commit, tree hash algorithm and block markers. Plan verifies owned skill
digests and the original managed block against the recorded baseline. A modified
skill or block is a conflict. An unknown legacy schema, release or hash algorithm
requires a separately verified baseline. The first managed backup includes the
original manual state, skill payloads and block for rollback. Saved exclusions
and unowned content remain in place. Review actual retirements and pass
`--allow-removals` only for an approved plan. Afterward, check native user and
project authority and invocation in a fresh session.

The managed user `CLAUDE.md` imports `skills/work-governance/SKILL.md` and
`skills/work-governance/references/completion.md` relative to the selected
Claude home. A fresh Claude Code CLI session loads both before its first model
request, including when you simply ask for a change. Other references load
for the operation that needs them.

PAH installs required `pah-review` and optional `pah-pr`. The upgrade plan
retires PAH-owned `code-review` and `pr`, preserves a saved PR exclusion,
and omits Codex's `agents/` descriptors from the new Claude payloads.
In Claude Code 2.1.332 a personal skill named `code-review` takes the bundled
command's place. Check the active profile's slash menu for the native review
and PAH entries. Invoke an explicit-only workflow such as `grill-with-docs`
with `/grill-with-docs`, or ask for it plainly in your own words ("stress-test
this design", "hand this off"); Claude then reads the installed `SKILL.md` and
follows it. The model never starts these workflows on its own. [Claude Code skill precedence and invocation](https://code.claude.com/docs/en/skills)

Claude Code can discover and invoke a user skill while its native working-directory
permissions still block `Read` on supporting files in the skill home, including
the `SKILL.md` it reads for a plain-language explicit request. To avoid repeated
prompts, allow read-only access in your own settings, for example
`"permissions": {"allow": ["Read(~/.claude/skills/**)"]}` in
`~/.claude/settings.json` (adjust the path for `CLAUDE_CONFIG_DIR`). Otherwise
approve the read interactively, or use a session-scoped `--add-dir` for the
needed skill directory in an authorized non-interactive check. The installer
does not grant file access.

### OMP

OMP native user context is `$PI_CODING_AGENT_DIR/AGENTS.md`, conventionally
`~/.omp/agent/AGENTS.md`. Skills are discovered one level under
`~/.omp/agent/skills/<name>/SKILL.md`. The installer copies skills and inserts
one marked block into the agent-home `AGENTS.md`. It does not edit `RULES.md`,
`WATCHDOG.md`, `references/ORCHESTRATION.md`, `config.yml` or custom agents,
disable the Codex discovery provider, or delete `~/.codex`. Pi reads the same
`PI_CODING_AGENT_DIR` variable, so when you use both OMP and Pi, do not export it
globally; pass `--omp-home` and `--pi-home` explicitly.

OMP uses the shared skill catalog with sparse replacements from
[`src/omp/skills`](../../src/omp/skills/); files without replacements come from
`src/codex/skills`. Installed skill names and relative paths stay the same.

A named profile uses `--omp-home` pointing at that profile's `agent` directory.
Do not point OMP at a Pi, AGY, or Codex home. All five installers and their
recovery commands refuse a home owned by another platform, recognized from its
state, its backup or only its managed entry block, and report
"`<X> home is already managed by the <Y> harness`" instead of replacing the
managed entrypoint.

The [manual Planner setup](omp-planning.md) configures its own model/effort and
planning agent while retaining manual native Plan. User-owned `RULES.md`,
`WATCHDOG.md`, `references/ORCHESTRATION.md`, custom agent definitions and notes
outside the managed `AGENTS.md` block can contain older or conflicting guidance.
Conflicting personal guidance needs separately authorized manual reconciliation;
the [OMP adapter](../../src/omp/skills/work-governance/references/platform-adapters.md#omp)
describes the source guidance. Do not assume the managed block shadows personal
instructions or that an install reconciles them, changes roles, concurrency or
Advisor, or changes a running session. Old mandatory Plan rules remain a manual
reconciliation issue.

Linux/macOS:

```sh
python3 scripts/install_omp.py plan --omp-home "$HOME/.omp/agent" --show-diff
python3 scripts/install_omp.py apply --omp-home "$HOME/.omp/agent" --expected-plan PLAN_ID
```

Windows PowerShell:

```powershell
python scripts/install_omp.py plan --omp-home "$HOME\.omp\agent" --show-diff
python scripts/install_omp.py apply --omp-home "$HOME\.omp\agent" --expected-plan PLAN_ID
```

From the intended profile, run `omp skill list <workspace> --json`. Check
`warnings` for duplicate names and inspect `filePath` for `pah-review`
and, when selected, `pah-pr`. Each should resolve to the intended provider's
`SKILL.md`. In a fresh OMP session in that workspace, open `/context` →
`Instruction Files` and verify the profile's `AGENTS.md` contains the PAH block.

OMP's native review command is `/review`. Installed skills use
`/skill:<name>`. To check explicit invocation, run `/skill:grill-with-docs`
with a design to stress-test. Its catalog entry has `hide: true` and remains
available by slash command. In a separate fresh session, ask an ordinary
clarifying question and confirm the interview workflow stays idle.

`/review`, `omp commit`, and `task` with `isolated: true` are candidates only
when they preserve the required candidate scope, authorization, and evidence.
Otherwise use `pah-review`, `pre-commit-review`, and Git. Isolated task
worktrees under `~/.omp/wt` do not meet the repository-local `.worktrees/<safe-name>`
location policy. Tool-specific review orchestration stays in the OMP adapter.

### AGY

AGY global customization for both **Antigravity App** (desktop) and
**Antigravity CLI** lives under `~/.gemini/config` (`AGENTS.md` and
`skills/<name>/SKILL.md`), while CLI runtime settings live in
`~/.gemini/antigravity-cli/settings.json` and App settings live in the App UI
and per-project settings. For Antigravity App projects running over SSH on a
remote Linux host, run the installer against that remote host's
`~/.gemini/config`. The installer copies shared skills and inserts one marked
block into `~/.gemini/config/AGENTS.md`. It does not edit `config.json`,
`settings.json`, `mcp_config.json`, `hooks.json`, `plugins.json`, `skills.json`,
`rules/`, `plugins/`, or `agents/`, and preserves built-in AGY skills and slash
commands. Do not point AGY at a Pi, OMP, or Codex home; the installer and
recovery commands refuse a home owned by another platform, including one that
holds only another platform's managed entry block.

Linux/macOS:

```sh
python3 scripts/install_agy.py plan --agy-home "$HOME/.gemini/config" --show-diff
python3 scripts/install_agy.py apply --agy-home "$HOME/.gemini/config" --expected-plan PLAN_ID
```

Windows PowerShell:

```powershell
python scripts/install_agy.py plan --agy-home "$HOME\.gemini\config" --show-diff
python scripts/install_agy.py apply --agy-home "$HOME\.gemini\config" --expected-plan PLAN_ID
```

Verify loading on the surface you actually use:

- **Antigravity App (desktop):** Open **Settings -> Projects -> `<project>` ->
  Customizations** to confirm which rules, skills, plugins, and custom agents
  are actually effective for that project (note that multiple personal rule
  files—`AGENTS.md` and `GEMINI.md` under `~/.gemini/` and
  `~/.gemini/config/`—each list as `user_global`), and open
  **Customizations -> Installed** and hover a skill's **Global** badge to
  confirm its global source path or manifest. The App rereads rules and skills
  before each turn without `/skills reload` (which is CLI-only). It does **not**
  read the CLI-only `~/.gemini/antigravity-cli/skills/` or `~/.gemini/skills/`
  folders; precedence in the App is repository personal folder
  (`personal_customization_dir`) > workspace `.agents/` and manifests >
  `~/.gemini/config/` and personal manifests > built-in. Unlike Claude Code's
  startup `@skills/...` imports, AGY App relies on the model following the
  managed rule to read `work-governance` and `references/completion.md` before
  editing, so verify loading in a fresh ordinary session. Invoke explicit-only
  skills (such as `grill-with-docs` or `pah-implement`) with `/<skill-name>` in
  the chat box; for a generic prose request without slash expansion the managed
  rule directs you to `/<skill-name>`, while if you specifically request PAH's
  workflow it checks workspace sources and reports higher-priority shadowing,
  manifest exclusions, or unverifiable global selection instead of advising a
  shadowed or missing command as PAH. Built-in `/grill-me`, `/swarm`,
  `/teamwork`, `/boost`, `/run-workflow`, `/schedule`, and App-only
  `/automation` remain preserved alongside PAH skills. Because a same-name
  custom agent can override the built-in `research` subagent, verify the
  effective `research` agent and permissions before claiming execution-enforced
  read-only, no-network proof.
- **Antigravity CLI:** From the intended CLI workspace, run
  `agy -p "/skills" --output-format json`. In `command.data.skills`, compare the
  entry's `name` and `path` with the intended installation. On CLI 1.5.18+,
  `model_invocable: false` identifies a registered slash command hidden from the
  model's skill catalog. For an explicit natural-language request the managed
  rule points to that selected file. In an open TUI, `/skills reload` refreshes
  skill commands. CLI skills in `~/.gemini/antigravity-cli/skills/` and
  `~/.gemini/skills/` outrank workspace and config skills, even with a manifest
  exclusion, and CLI 1.5.16 added `~/.agents/skills/` (where a same-name Gemini
  skill takes precedence).

Start a new session to verify the updated managed rule and actual workflow
behavior. Check project instructions, repository personal folders, and manifests
as applicable. Global rules accumulate from `AGENTS.md` and `GEMINI.md` under
both `~/.gemini/` and `~/.gemini/config/`, plus `~/.gemini/config/rules/*.md`.
See Google's [customization discovery](https://antigravity.google/docs/customization-discovery)
and [changelog](https://antigravity.google/docs/changelog).

> **Note (Antigravity IDE):** The standalone VS Code-based Antigravity IDE
> shares `~/.gemini/config/skills/`, while Google's IDE rules documentation
> lists `~/.gemini/AGENTS.md`, `~/.gemini/GEMINI.md`, and
> `~/.gemini/config/rules/*.md` as its global rules, without
> `~/.gemini/config/AGENTS.md`, so the PAH block is not documented to load
> there. If you use Antigravity IDE, verify global rule loading in a fresh
> session separately.

Native `/plan` (and CLI `--mode plan`) artifacts follow AGY conventions (such as
`<appDataDir>/brain/<conversation-id>/`) and keep App Artifact Review / `Proceed`
boundaries, while other tools' plan-mode artifacts remain strictly read-only;
controllable build/test outputs, temporary reports, screenshots, and scripts
still use project-local `.tmp/agent/<unique-work-id>/`. Neither temporary
subagent workspaces (`invoke_subagent` with `Workspace: "branch"` or `"share"`)
nor Antigravity App's **New worktree mode** substitutes for the repository-local
`.worktrees/<safe-name>` policy without an explicit user or project override
(create the worktree with `git worktree add` and add/open that folder in the App
Project, or pass `--add-dir` in CLI). In multi-folder App Projects, pass the
intended repository explicitly with `--project` to PAH helpers. The terminal
sandbox (App Default/Auto; CLI `--sandbox` or Auto) mounts `read_file`-allowed
paths read-only; grant it in App Permissions or in `permissions.allow` of
`~/.gemini/antigravity-cli/settings.json`. Under the sandbox, distinguish two
failure modes: if the sandbox
cannot read or execute installed helper scripts under
`~/.gemini/config/skills/.../scripts/`, changing `--state-root` cannot launch
the script—use an explicit permission grant (such as `read_file` on the skills
directory) or an approved unsandboxed run; if the script can run and only the
default global `project-memory` or `project-adapter` cache is unwritable, use
permission/unsandboxed approval or an authorized external `--state-root` outside
the target checkout (both `project_memory.py` and `project_adapter.py` use
`--state-root`).

### Pi

Pi's agent home is `~/.pi/agent` by default; `PI_CODING_AGENT_DIR` overrides it.
The installer does not read that variable: pass the effective directory with
`--pi-home`. Keep it separate from Codex, OMP, and AGY homes; a home recorded by
another platform is rejected rather than having its managed block replaced;
`plan`, `rollback`, and `recover` all enforce it. If existing state cannot
identify its platform and the recorded backup is unavailable, the command
refuses instead of treating the entrypoint as an ordinary update.
Skills are discovered under `skills/<name>/SKILL.md` (and from the additional
user/project skill locations pi supports). The installer copies shared skills
and inserts one marked block into the agent-home `AGENTS.md`. It does not edit
`settings.json`, `auth.json`, `models.json`, `models-store.json`, `mcp.json`,
`keybindings.json`, `trust.json`, `extensions/`, or installed packages.

A readable same-directory `AGENTS.override.md` takes precedence over `AGENTS.md`.
Pi `plan` and `apply` print a notice on stderr when the target home contains an
override file. The installer manages only the block in `AGENTS.md`. Compare
the effective instructions with that block after upgrading. If an unmanaged
directory occupies a selected skill's target path, `plan` and `apply` identify
the path on stderr. Review its contents before using `--adopt-existing` to
install the PAH skill there. Project `.pi` settings, extensions, and skills require project trust,
while discovered context files can load without it; treat nearer project
instructions as the authority and do not copy user settings into the project.

In Pi 1.6.1 a trusted project's `.pi/skills` entry can win a name collision
with a user skill. To check a fresh session, inspect `sourceInfo.path` for
`skill:pah-review` in the Pi RPC `get_commands` response. The standalone
`loadSkills({includeDefaults: true, …})` helper scans user skills first and
can report a different winner.

Pi has no mandatory Plan mode or subagent system. Do not assume a `planner`
role, native plan artifacts, or native task dispatch. Use an installed extension
only after verifying its capabilities, model/effort, dispatch limits, wait
behavior, and write scope; otherwise keep shared planning/progress in the
project-local work record. Pi honors `disable-model-invocation: true`, so
explicit-only methods remain explicit.

Linux/macOS:

```sh
PI_HOME="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}"
python3 scripts/install_pi.py plan --pi-home "$PI_HOME" --show-diff
python3 scripts/install_pi.py apply --pi-home "$PI_HOME" --expected-plan PLAN_ID
```

Windows PowerShell:

```powershell
$piHome = if ($env:PI_CODING_AGENT_DIR) { $env:PI_CODING_AGENT_DIR } else { Join-Path $HOME ".pi\agent" }
python scripts/install_pi.py plan --pi-home "$piHome" --show-diff
python scripts/install_pi.py apply --pi-home "$piHome" --expected-plan PLAN_ID
```

### T3 Code host

T3 Code is a control surface. All five installers
offer the optional `t3-code` skill for lightweight governance in T3 threads.
It does not duplicate T3's host mechanics, replace per-provider adapters, or add
T3 to required platforms. Skipping it leaves normal PAH routing intact. Read the
[T3 Code host guide](t3-code.md) for provider loading, controller selection,
worktree cleanup, remote/mobile pairing, ToS boundaries, and full-access review
checks. `omp` remains standalone; no T3/ACP bridge is included.

## Select skills without replacing native providers

The default catalog delivers the integrated PAH workflow. Upgrades retire some
legacy entrypoints. See the [migration map](../../src/codex/skills/work-governance/references/matt-catalog.md).
Existing exclusions for retained optional names persist on upgrade. The
[0.11.1 migration notes](../releases/0.11.1.md) cover the review and PR
renames. For earlier upgrades, see the [0.11.0 skill consolidation](../releases/0.11.0.md).
To restore every optional entrypoint, use `--all-skills` on both plan and apply. Skipping an entrypoint removes
its discoverable wrapper; offline shared method resources remain available under
the required reference owner so other methods do not lose their dependencies.

Use repeatable `--skip-skill NAME` on **plan/apply only**, or mutually exclusive
`--all-skills` to explicitly select the whole catalog. Rollback/recover reject
selection flags because they restore recorded state, not today's defaults.

- Omitted flags reuse the saved exclusions. Supplied names replace the entire
  exclusion set; they do not append to it. Duplicates normalize to sorted unique names.
- `--all-skills` selects no exclusions, overriding a saved selection or default.
- Required shared-reference owners cannot be skipped: `work-governance`,
  `project-adapter`, `project-memory`, `pah-review`, `pre-commit-review`.
  Unknown, invalid, or path-like names are errors.
- Without saved selection, all five installers include all skills on fresh
  installs (and Codex, OMP, AGY, and Pi do so on schema-1 upgrades; Claude Code
  uses schema 2 plus its separate 0.9.16 manual-baseline takeover). Harness `pah-handoff` and `pah-implement` are distinct
  from native `/handoff` and bundled `/implement`; both providers can remain
  available without aliases or replacement. Inspect any other provider overlaps
  before delivery; never overwrite unknown content to resolve a collision. Saved
  `matt-handoff` exclusions migrate to `pah-handoff` like `pah-pr`, without an alias.

Example explicitly selecting a verified native alternative plus omitting prototype:

```sh
python3 scripts/install_codex.py plan --codex-home "$HOME/.codex" --skip-skill pah-handoff --skip-skill prototype --show-diff
python3 scripts/install_codex.py apply --codex-home "$HOME/.codex" --skip-skill pah-handoff --skip-skill prototype --expected-plan PLAN_ID
```

PowerShell (explicitly include all OMP skills, overriding saved exclusions):

```powershell
python scripts/install_omp.py plan --omp-home "$HOME\.omp\agent" --all-skills
python scripts/install_omp.py apply --omp-home "$HOME\.omp\agent" --all-skills --expected-plan PLAN_ID
```

The plan prints resolved exclusions and binds them into its ID even if actions
are identical. A different resolved selection at apply fails before writes.
Omitting flags during apply is safe only when resolution matches the inspected
plan; repeat a new selection explicitly for first apply.

Installation state now writes **schema 2** with `skipped_skills`. Codex, OMP,
AGY, and Pi still read schema 1 and upgrade without rewriting its original
backup value; Claude Code requires schema 2 (or the recognized 0.9.16 manual
baseline without `schema_version`). Valid retired
optional names in saved exclusions are dropped after any release-specific
migration. User-supplied unknown names are still errors. Selection/schema-only changes are
saved even when payload actions are unchanged. Installation-state versions are
separate from recovery-record and backup-format versions.

Skipping an unmanaged native directory produces no action, diff, or ownership
claim, even when its content matches the source. Installers do not detect native
equivalence; setup/operator supplies that decision. Changed native sources require
reinspection. Native compaction is not equivalent to `pah-handoff`'s recovery
document export; retain both when they serve different purposes.

Skipping a previously managed skill is retirement: the plan proposes removal,
`--allow-removals` is required, and local edits or missing retired content remain
conflicts. Re-inclusion uses normal adoption/conflict rules. There is no
"unmanage but leave duplicate payload" mode.

## Rollback and interrupted installation

Mutating installer commands hold an OS lock. An interrupted operation leaves a
persistent transaction record that blocks another apply or rollback. Use
`recover` with the same installer and target home, then inspect a fresh plan.
For an interrupted `apply`, all five installers restore pre-operation managed
content when interrupted before commit; on OMP, AGY, and Pi, if the unfinished
transaction record still marks post-commit cleanup (`committed: true` and not
already transitioning to restore), `recover` clears the transaction record and
keeps the newly applied release. For an interrupted `rollback`, the outcome differs across installers
until post-0.11.x unification (see
[ADR 0005](../decisions/0005-installer-unification-and-workflow-boundaries.md#defer-full-ompagypi-installer-unification-until-after-011x-stabilizes)):
Codex and Claude Code return to the pre-rollback release (run `rollback` again
afterward if you still want the preceding release), whereas OMP, AGY, and Pi
finish the interrupted rollback to the preceding release. Recovery refuses
unexpected managed edits and does not modify text outside managed blocks.

On POSIX, existing instruction files keep their modes across block writes.
When rollback or recovery recreates a removed file, current backups supply its
recorded mode. A new managed instruction file defaults to `0600`.

Recovery requires intact backup metadata before it moves an interrupted
`.harness-previous` directory. If the metadata is missing or damaged, restore the
backup first; the command fails without relocating the parked directory. A
`.harness-previous` directory that no recorded transaction owns is never
claimed: apply and rollback on every installer refuse it ("Pre-existing
temporary directory; no transaction started") before creating any backup or
transaction, leaving it for you to inspect. An
interrupted historical cross-platform apply or rollback can be recovered when
the transaction's recorded previous state equals the current state; only the
installer owning that transaction may do so. The usual backup integrity and
content-conflict checks still apply. A damaged older backup referenced by the
current state does not block recovery of the current transaction; that older
backup still needs separate repair or removal.

For Codex on Linux/macOS:

```sh
python3 scripts/install_codex.py recover --codex-home "$HOME/.codex"
python3 scripts/install_codex.py plan --codex-home "$HOME/.codex" --show-diff
```

For a completed installation, `rollback` restores the recorded preceding payload
and state value, including its selection and original schema (possibly schema 1).
An unchanged apply does not replace the last useful rollback point. Restoration
also guards retired targets: a replacement file, link, or directory, even an empty
one, makes rollback refuse rather than overwrite a newly installed provider.
Interrupted-rollback recovery enforces these occupancy/edit guards too. All
installers restore managed blocks without changing unrelated text: an instruction
file that existed before installation returns byte-for-byte (for installs made by
0.11.5 or later), and one the installer created is removed once only whitespace
remains. Every installer supports `plan --show-diff`; on OMP, AGY and Pi,
user-owned `agents/` entries inside managed skills never appear as deletions.

```sh
python3 scripts/install_codex.py rollback --codex-home "$HOME/.codex"
```

For OMP, AGY, or Pi, use `install_omp.py` with `--omp-home`, `install_agy.py`
with `--agy-home`, `install_pi.py` with `--pi-home`, or `install_claude.py` with
`--claude-home`. On Windows use `python`
and the matching PowerShell home path.

### Backup protection and compatibility

On Windows, the installers use extended-length paths for managed source, target,
and backup operations; ordinary drive and UNC paths are accepted as input. Plan
output and newly recorded backup paths can include the `\\?\` prefix. Older
unprefixed backup and transaction paths remain readable. This does not change the
system's long-path setting or prove that a coding tool can load every long path.
When a directory rename receives Windows access-denied error 5, the installers
retry briefly before reporting failure and retaining the existing recovery rules.

Installer protection differs across platforms:

- Codex, OMP, AGY, and Pi recognize installation-state schemas 1 and 2; Claude
  Code requires schema 2 (alongside the recognized 0.9.16 manual baseline, which
  has no `schema_version`). Schema 2 includes validated unique safe skill names
  in `skipped_skills`; invalid selection is a controlled error, not a reason to
  reset defaults. All five installers validate state fields through the shared
  validator. New states record their owning `platform`; legacy states without it
  remain readable on Codex, OMP, AGY, and Pi, whereas Claude Code always
  required `platform: "claude"` on managed schema-2 states. Codex, OMP, AGY, and
  Pi installers from 0.11.4 and earlier reject a state that carries `platform`
  (0.11.4 Claude Code already accepted `platform: "claude"` on schema 2), so
  after applying 0.11.5 or later use a matching 0.11.5+ installer for plan,
  rollback, and recovery.
- OMP/AGY/Pi validate the manifest stored in a backup before use and refuse a
  backup outside the target home, as Codex and Claude Code already did.
- Codex and Claude Code record a schema 3 backup with an `integrity.json`
  sidecar binding metadata, actions, and content digests.
- OMP/AGY/Pi backups carry a format marker and an `integrity.json` sidecar binding
  metadata and content digests.
- Standalone rollback and recovery require the sidecar for current-format
  backups. A missing or damaged sidecar fails closed. Only backups written
  before the format marker keep the legacy compatibility path; legacy v1/v2
  backups do not provide the current integrity guarantee.

Backups validate metadata and directory digests before restoring and verify
outputs afterward. Digests detect accidental corruption, not deliberate
tampering by someone who controls the entire private store. Although all five
installers share the state validator, platform-specific compatibility rules
(such as Claude Code's schema-2 and manual-baseline checks) and backup formats
still differ.

## Project setup and storage

Use [setup-project](../../src/codex/skills/setup-project/SKILL.md) and the
[setup procedure](../../src/codex/skills/project-adapter/references/setup.md) for
authority/capability setup, not as a prerequisite for ordinary development.
Inspect existing authority, inherited entrypoints, specs, checks, and selected
tools before drafting concrete changes. Reuse one canonical authority regardless
of filename. If none exists, propose root `AGENTS.md` and show its contents before
authorized creation. Necessary tool entrypoints are thin pointers, not policy copies.

Record enduring workflow conventions in the existing authority's relevant
section. Propose precise anchored exclusions for dedicated scratch/recovery;
never untrack user files or initialize an empty task/recovery tree merely for setup.
An occupied incompatible `.tmp/handoffs`, link, or unavailable path is a conflict,
not permission to overwrite or fall back globally. Repeat inspection after
authorized setup; an already satisfied project should need no duplicate content.
Setup never installs dependencies, runs migrations, or changes global settings.

For each selected tool, distinguish discovered from applied sources, native
providers from harness methods, and observed from unavailable capabilities.
OMP/Codex/AGY/Pi use existing interfaces; inspect existing Claude loading before adding
an entrypoint. AGY requires
available plugin/skill source labels, not assumed OMP/Claude layout. Pi requires
effective `AGENTS.md`/`AGENTS.override.md` and project-trust evidence, not an
assumed Claude layout. Follow the
[tool coverage procedure](../../src/codex/skills/project-adapter/references/tool-coverage.md).
Without a verified native route, give exact host-supported instructions when
available, or an explicit read-by-path invocation of the shared method if file
access exists. Label that manual consumption, not native skill discovery.

Keep these storage roles separate:

| Role | Location and lifecycle |
| --- | --- |
| Durable authority/specs | Existing project documentation; agreed behavior, not process chronology. |
| Disposable scratch | Unique work directory under selected project-local `.tmp`, `tmp`, `.temp`, or `temp`; tickets, reports, screenshots, scripts, prototypes, controllable test/build outputs, and ad-hoc plans outside native plan mode. Native plan-mode artifacts follow each tool's native conventions and remain strictly read-only to other tools. |
| Recovery | `<current-checkout-root>/.tmp/handoffs/`; ignored, untracked and protected from disposable scratch cleanup, shared by module invocations but not by different worktrees. Non-Git projects use the explicit project directory. |
| Explicit handoff | `<current-checkout-root>/.tmp/handoffs/<uuid>.md`; exclusively created, nonblank UTF-8 without NUL, at most 32 KiB, no transcript/secrets or forced JSON task record. |
| Memory/profile caches | Existing global private defaults; bounded pointer/profile metadata, never project authority or a task log. |

For persistent authorized planning/progress, reuse the task's work record or use
`work.md` in its unique scratch directory, with one current writer. The
[execution contract](../../src/codex/skills/work-governance/references/execution.md#planning-and-shared-progress)
defines content, exact-path pickup and ambiguity handling. Native plan originals
and exports stay protected; a separately authored shared record can cite them
after native approval/exit. Read-only reports remain in conversation.

Recovery and referenced still-needed scratch survive disposable scratch cleanup.
Terminal records are immutable and removed only by targeted `prune --project P --id ID
--expected-revision N`; bare `prune` only reconciles interrupted work. There is no
age sweep. After successful export, retire only a known consumed superseded handoff.
The caller removes a spent handoff once work is complete and it is no longer needed;
`pah-cleanup` is the scoped fallback. Remove empty owned directories when safe but
never unlink `.store.lock`. A read-only pickup deletes nothing. Explicit custom
recovery roots are selected for record operations with `--state-root`; handoff export
always uses the default checkout path. Explicit cache roots can use an
unrelated checkout's positively proven ignored/untracked scratch only outside the
whole target checkout, including when invoked from a module. Cache defaults do
not change. Canonical contracts:
[private work state](../../src/codex/skills/work-governance/references/private-state.md),
[project profiles](../../src/codex/skills/project-adapter/references/private-profile.md),
[memory retrieval](../../src/codex/skills/project-memory/references/retrieval-policy.md).

## Project-aware helper examples

Resolve helpers from the installed skill root, not from a target project's cwd.
The examples use an already installed OMP layout; substitute the selected host's
actual installed skill directory (for Codex, Claude Code, AGY, or Pi, including
any custom config home). Replace `REPO` and `RECORD_ID` with actual values.
First inspect `current`; create recovery only when continuation actually needs it.

Linux/macOS:

```sh
H="$HOME/.omp/agent/skills/work-governance/scripts/private_work_state.py"
python3 "$H" current --project REPO
python3 "$H" create --project REPO --goal "CSV export" --scope "export command" --next-action "Implement accepted empty-input behavior" --decision-ref "docs/specs/export.md"
python3 "$H" show RECORD_ID --project REPO
python3 "$H" list --project REPO
python3 "$H" update RECORD_ID --project REPO --expected-revision 1 --next-action "Verify accepted CSV behavior"
```

Windows PowerShell:

```powershell
$H = "$HOME\.omp\agent\skills\work-governance\scripts\private_work_state.py"
python $H current --project REPO
python $H create --project REPO --goal "CSV export" --scope "export command" --next-action "Implement accepted empty-input behavior" --decision-ref "docs/specs/export.md"
python $H show RECORD_ID --project REPO
python $H list --project REPO
python $H update RECORD_ID --project REPO --expected-revision 1 --next-action "Verify accepted CSV behavior"
```

Use the revision actually returned by the last read, not a guessed `1` on later
updates. Record commands accept `--project`/`--state-root`; `create` and `current`
require `--project`, even when `--state-root` is supplied. `export-handoff` accepts
only `--project PATH` and writes stdin to a fresh independent UUID file. Other
commands require one of those explicit options: no implicit cwd.
Omitting both returns exit 2, `Default recovery storage requires --project`.
When both are supplied to a record command, both are validated. Absent-store reads create no
directory, lock, or ignore entry. Mutations require a safe dedicated ignored and
untracked root; helpers never auto-ignore, force, or choose a fallback.

An empty/unmatched memory index is not proof that no convention exists. Seed
from current authority without scanning task history; inspect preview before apply:

```sh
python3 "$HOME/.omp/agent/skills/project-memory/scripts/project_memory.py" seed --project REPO
python3 "$HOME/.omp/agent/skills/project-memory/scripts/project_memory.py" seed --project REPO --apply
```

```powershell
python "$HOME\.omp\agent\skills\project-memory\scripts\project_memory.py" seed --project REPO
python "$HOME\.omp\agent\skills\project-memory\scripts\project_memory.py" seed --project REPO --apply
```

## Moved projects and legacy recovery

Installation never searches, copies, moves, or merges old global recovery;
source installation does not migrate it. Recovery ignores XDG/harness-home
overrides. An explicit `--state-root LEGACY_PATH` can inspect a diagnostic/legacy
store under its safety contract, not import it. If needed, report the selected old
store and use a separately authorized compact handoff for normal local continuation.

Keep `/.agent-state/` ignored while it contains recovery data. Add the new
`/.tmp/handoffs/` exclusion alongside it unless `/.tmp/` is already ignored.

Read-only default access uses a legacy-only checkout-local `.agent-state` store
with a warning and no mutation; mixed JSON stores block reads until prepared. For
an authorized pickup with legacy data, the method runs `prepare --project REPO`
as an internal helper step. It migrates safe entries to `.tmp/handoffs` by hardlink
without overwriting destinations, preserves unknown entries and reports conflicts
or busy locks. Records and extensions live in `records/*.json` and
`extensions/*.json` under the recovery root; handoff Markdown files are flat.
POSIX default access uses a directory flock; never unlink existing lock files, and
the old lock sentinel may remain. An explicitly selected `--state-root` is isolated
diagnostic access, not migration. Installation never scans for these stores.

When a checkout moves with its recovery store, use the installed
`skills/work-governance/scripts/link_identity.py --kind work-state --project NEW_PATH --previous-key OLD_KEY`.
Its default is a read-only preview; apply only with
`--apply --expected-key PREVIEW_PROJECT_KEY`. Pass `--state-root` when deliberately
selecting a different store. Memory and adapter linking use `--kind memory` or
`--kind adapter` and retain their cache defaults. The old key is in the existing
index/profile/record; the old directory need not still exist.

Association records a bounded same-store alias without moving/copying record
bodies; it refuses an occupied destination. Preview and rejected work-state apply
create nothing and preserve record/extension bytes. Stores are associated
individually; remote similarity never merges clones. Memory association may
normalize legacy pointers under its retrieval policy. The adapter recognizes a
single pre-remote root-commit profile after adding `origin`; conflicting candidates
are not silently combined. Existing path-derived keys remain compatible.
