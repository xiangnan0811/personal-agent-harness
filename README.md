# Personal Agent Harness

Personal, tool-neutral workflow rules with small platform adapters. The source
repository is separate from every business repository and from each platform's
runtime directory.

The current working tree provides installers for Codex, Grok, and OMP. They manage:

- the generic `work-governance`, `project-adapter`, `project-memory`,
  `grill-with-docs`, `bounded-subagent-orchestration`, and
  `independent-review`, and `pre-commit-review` skills;
- the temporary `trellis-requirement-routing` compatibility adapter;
- shared skills in each platform's skills directory;
- two marked blocks in the Codex user `AGENTS.md` file;
- the Grok `rules/personal-agent-harness.md` file;
- one marked block in the OMP agent-home `AGENTS.md` file.

`work-governance` includes a standard-library helper for minimal cross-session
recovery state. The data stays under the user's stable local state directory
(`~/.local/state` by default), never under a project repository or the versioned
source. Completed records expire after seven days and are removed by the next
mutating command. Read-only commands never create, lock, or modify the store:
they check the writer's commit marker around the read and verify a core digest
where one exists, and report an interrupted write rather than repairing it.

`project-memory` provides bounded two-stage retrieval. Its private topic index
stores only project keys and pointers to authoritative repository files, never
document bodies or conversation history. A project index is limited to 128
entries and 128 KiB. Searches do not write metrics or other state.

`project-adapter` performs bounded read-only discovery for an unfamiliar
repository. It stores only an anonymous project key, relative authority and
build pointers, stack signals, and generated command entrypoints in the user's
private state directory. It never initializes a framework or writes project
files.

The accepted architecture and its tradeoffs are recorded in
[`docs/decisions/0001-private-user-harness.md`](docs/decisions/0001-private-user-harness.md).
The one-time project adoption lifecycle is recorded in
[`docs/decisions/0002-one-time-project-adoption.md`](docs/decisions/0002-one-time-project-adoption.md).
The current implementation decisions are recorded in
[`docs/decisions/0003-implementation-basis.md`](docs/decisions/0003-implementation-basis.md).

Cross-tool projects can use the tool-neutral adapter contract in
[`docs/contracts/cross-tool-adapter.md`](docs/contracts/cross-tool-adapter.md)
and its acceptance cases in
[`harness/cross-tool-acceptance.json`](harness/cross-tool-acceptance.json).
The contracts complement the Codex, Grok, and OMP installers below; they do
not supply an installer for every referenced platform. Each tool keeps its native discovery,
permissions, child-agent, and memory mechanisms separate.

Read-heavy investigation may use a bounded read-only subagent, while all
requirements, decisions, writes, and final verification remain with the main
agent. Reviews follow the current tool's native workflow and applicable project
requirements. Tool-specific review orchestration stays in its own adapter.

Source changes do not install or upgrade the harness, or authorize edits in
consumer repositories. The user decides which projects and platforms adopt it
and when to upgrade them; each target operation needs separate explicit
authorization.

Authorized behavior changes also pass a specification synchronization gate:
reuse the project's existing contract, catalog, or guide, update it with focused
regression evidence, and report the spec/checks or an evidence-based no-change
reason. Missing or contradictory required specs/tests prevent completion.
This adds no task journal or framework. The tool-neutral requirements are in
[the adapter contract](docs/contracts/cross-tool-adapter.md#specification-synchronization).

It does not manage Codex configuration, system skills, agents, project files,
secrets, caches, or task history.

This source targets release `0.9.5`; all three installer manifests use that
version. Verify the upstream tag and commit when selecting a release; local
tags alone do not establish the latest upstream version. An installation at
`0.9.0-local.21` can upgrade to `0.9.0`. Installing an older 0.8.x version is
refused as a downgrade; use the recorded rollback to restore the preceding
installation. Authorized local source changes remain an overlay, not a release.

Version `0.9.0` adds three-layer identity, recoverable private state with a
schema 1 compatibility view, memory search degradation, Grok and OMP source
adapters, and on-demand upgrade and worktree procedures. Native Grok and OMP
session loading is not established by the helper suite.

The current acceptance set covers direct work, decision reuse, compatibility
questions, private discovery, bounded delegation, independent review,
cross-session recovery, failed-upgrade preservation, in-place memory
maintenance, seven-day completion cleanup, and one-time project adoption.

Project adoption starts with a read-only inventory and a user decision gate.
Migration-only records stay outside the project and are not required for later
normal development. Required and optional platforms, the authority repository,
code targets, and cross-platform inheritance boundaries are declared per
project rather than assumed globally.
Reuse the project's existing documentation and specification layout; root
`spec/` can be reused when established, but is not a default without inspection.
Propose destinations before relocating authority and
resolve material choices with the user. Tool loading differences and historical
memory conflicts are advisories unless evidence establishes a violation of current
applicable requirements; loading evidence can suffice without waiting for harmful
execution. After automatic acceptance, recommend manual acceptance in fresh ordinary
sessions using a read-only analysis prompt with independent authority discovery,
and give the user expected paths and workflow checks separately for comparison.
Broader documentation restructuring
can be suggested as a separate task after migration.
Prefer native loading of the existing shared `AGENTS.md`; compatibility files
are needed only when the actual tool requires them. For example, do not create
`CLAUDE.md` automatically where Claude Code's native `AGENTS.md` fallback works,
or remove an existing entrypoint without inspecting its contents and references.

## Repository-local worktrees

The optional worktree location policy is to explicitly create new
worktrees under the owning primary checkout's `.worktrees/<safe-name>`, verify
ignore rules and Git registration, and open the actual directory in the IDE.
Project bans and explicit user paths take precedence. Existing worktrees and
global app settings are not migrated or modified.

For Codex App, add the explicitly created directory as a project and use Local
mode. App-managed Worktree creation is not used when it cannot select that
directory. This is agent guidance, not an override of the App's UI settings.
The installer updates user-level guidance; existing project authorities need
their own narrow adaptation for other platforms. Static checks and Git fixture
tests do not establish fresh-session native platform compliance.

## Project-local development scratch

Agent-generated development scratch uses one suitable project-root `tmp`, `.tmp`,
`temp` or `.temp` directory, reusing the project convention or defaulting to
`.tmp`. This includes path/PID notes and command continuation files. Each worktree
uses its own root, and concurrent work uses separate
`<base>/agent/<unique-work-id>/` directories accessible for cross-tool handoff.
Precisely ignore the disposable paths in Git and check applicable build,
packaging and backup exclusions; a mixed-use base is not entirely disposable.

Successful work cleans artifacts no longer needed or in use. Failure,
interruption and handoff retain necessary evidence with its path, purpose and
size until resolution or handoff completion. The user may clean manually;
authorized tools may clean each other's artifacts after verifying they are no
longer needed or active. Uncertain artifacts remain, with no automatic expiry.
Native caches, private harness state and required atomic-write intermediates
retain their own contracts. No existing files are implicitly relocated.

Each platform entrypoint points to the installed work-governance
[`development-scratch.md`](src/codex/skills/work-governance/references/development-scratch.md)
procedure before artifact operations, including direct specialist work. This is
agent guidance, not a background cleaner or universal filesystem enforcement.
The [adapter contract](docs/contracts/cross-tool-adapter.md#project-local-development-scratch)
and native acceptance cases describe the shared behavior. Installing the updated
guidance into coding-tool homes is a separate operation.

## Validate

Instruction loading is bounded: the router handles selection, specialist skills
work directly, and implementation reads the shared completion reference. Keep
already available authority and evidence instead of reloading them. Adoption,
platform diagnostics and recovery details load only for the matching operation.
The ownership and size budgets are in the
[adapter contract](docs/contracts/cross-tool-adapter.md#bounded-instruction-loading).

`python scripts/sync_manifests.py --check` verifies that the Grok and OMP
manifests carry the same managed skill list as the canonical Codex manifest;
`--write` propagates an edit to that one list. Static checks also fail when a
shared behavioral rule drifts out of any platform entrypoint.

`python scripts/context_budget.py` reports file lists, UTF-8 bytes and word counts
for modeled routes on all three adapters. It includes extracted completion rules
and reports skill catalog descriptions separately; that always-on catalog is
capped at 250 words, like each platform's always-on block. These are not measured
session tokens: native loading,
project context, tool output and repeat reads require separate observation.
Reuse routes assume the completion reference is already current in context;
their selected-file count excludes that previous content. The report lists
those assumptions and also counts selected plus already available Harness files.
There is no preserved, reproducible pre-refactor snapshot for the earlier
percentage comparison. That comparison is withdrawn; the contract uses absolute
source-size limits measured directly from the current files.
Even small implementation requests route before editing; only a continuation
already routed in that session skips the router. Supplied project authority does
not substitute for the shared completion reference. Native acceptance checks
actual tool events against claimed verification, not merely a successful exit
or the agent's final report. Read-only commit assessment uses read-only index
comparison, preserving candidate evidence without temporary index writes.

The pre-commit readiness gate checks the exact
candidate, spec synchronization, review, verification, and applicable acceptance.
Completed review and post-repair verification are reused when the candidate and
conditions are unchanged; only missing or invalidated checks run again. This
is instruction-level governance, not an installed Git hook or CI enforcement.
A commit request includes necessary in-scope
repairs by the main agent: fix findings, rerun affected checks, and continue
without routine approval questions. Never ignore failures or bypass hooks.
Read-only reviewers return findings to the main agent; their restrictions do
not stop authorized repairs. The gate alone does not authorize unrelated
changes, independently restricted operations, pushes, or deployment.

Requirements are tiered. The governance itself is plain Markdown, so an
installed harness still guides a session with no Python at all. The installers
need only a Python 3.11+ interpreter and use the standard library exclusively.
Git is required for the repository-aware helpers (identity, memory, recovery) and
for the validation set. The three helper scripts (`private_work_state.py`,
`project_adapter.py`, `project_memory.py`) and every installer and check are
Python programs; when one cannot run it reports failure instead of silently
returning an empty result. Static checks and helper tests currently pass on
Linux, and CI runs the same suite on Linux and Windows across the supported
interpreter range. Native coding-tool sessions, including Grok user-rule versus
always-applied workspace rules and OMP AGENTS.md shadowing, need their own
checks; they are not implied by a passing unit suite.

Installer protection is still not identical across platforms. Codex validates
exact state fields and records a schema 3 backup plus an `integrity.json`
sidecar that binds metadata, actions, and content digests. Grok and OMP accept
schema 1 state with defaulted collections; their backups carry an `integrity.json`
sidecar plus a format marker, and that sidecar binds metadata and content
digests. Standalone rollback and recovery require the sidecar for a backup at
the current format, so a lost or damaged sidecar fails closed instead of
degrading to legacy handling. Only backups written before the format marker keep
that compatibility path. Do not infer identical state validation from the shared
helpers.

The three installers share one platform-neutral primitive layer. Grok and OMP
load `scripts/install_codex.py` by name as that base through
`BASE_MODULE_NAME`, a deliberate and tested dependency rather than a second copy
of path, locking, atomic-write, and backup logic. A missing or renamed base is
reported explicitly instead of failing obscurely.

```powershell
python scripts/verify_static.py
python -m unittest discover -s tests -v
```

## Install for Codex

For an upgrade request without a version, the agent selects the latest stable
upstream tag by Semantic Version order, excluding prereleases. An explicit
version overrides this default. Verify the tag and commit before running the
installer from that source; do not assume the current checkout is latest.
Project guidance follows this policy instead of pinning a release. The installer
itself remains source-local: it does not fetch or choose releases. Report a tag
and manifest version mismatch without rewriting the release. Authorized local
source changes are identified separately as an overlay, not a released version.

Always inspect a plan before applying it:

```powershell
python scripts/install_codex.py plan --codex-home "$HOME\.codex" --show-diff
python scripts/install_codex.py apply --codex-home "$HOME\.codex" --expected-plan <plan-id>
```

The installer validates the complete manifest and Semantic Version before it
inspects managed sources. Applying an older candidate over a newer installed
release is refused; the recorded rollback command remains the supported way to
restore the preceding release.

The first adoption of an already existing managed target also requires
`--adopt-existing`. Later local changes to managed content are treated as a
conflict and are not overwritten.

## Install for Grok

Grok loads user skills from `$GROK_HOME/skills` (default `~/.grok/skills`) and
user rules from `$GROK_HOME/rules/*.md`. The installer copies the same skills
and writes one managed rule file. It does not edit `config.toml` or disable
Claude/Cursor compatibility scans.

```powershell
python scripts/install_grok.py plan --grok-home "$HOME\.grok"
python scripts/install_grok.py apply --grok-home "$HOME\.grok" --expected-plan <plan-id>
```

After apply, `grok inspect` can list the loaded rule and skill sources. A
platform `--worktree` session is not the repository-local worktree policy;
use Git to create `<checkout>/.worktrees/<safe-name>` unless the user or
project explicitly allows the platform default.

## Install for OMP

OMP native user context is `$PI_CODING_AGENT_DIR/AGENTS.md` (default
`~/.omp/agent/AGENTS.md`). Skills are discovered one level under
`~/.omp/agent/skills/<name>/SKILL.md`. The installer copies skills into that
agent directory and inserts one marked block into `AGENTS.md`. It does not
edit `config.yml`, disable the Codex discovery provider, or delete `~/.codex`.
A named profile uses `--omp-home` pointing at that profile's `agent` directory.

```powershell
python scripts/install_omp.py plan --omp-home "$HOME\.omp\agent"
python scripts/install_omp.py apply --omp-home "$HOME\.omp\agent" --expected-plan <plan-id>
```

`/review`, `omp commit`, and `task` `isolated: true` remain available as
candidates. They are used only when they keep the required candidate scope,
authorization, and evidence; otherwise use `independent-review`,
`pre-commit-review`, and Git. Isolated task worktrees under `~/.omp/wt` are
not the repository-local `.worktrees/<safe-name>` policy.

An empty project-memory index can be seeded from current authority files
without scanning task history:

```powershell
python "$HOME\.omp\agent\skills\project-memory\scripts\project_memory.py" seed --project <repo>
python "$HOME\.omp\agent\skills\project-memory\scripts\project_memory.py" seed --project <repo> --apply
```

## Design boundary

Individual habits and experience come first. Shared defaults should reduce
repeated explanation, not impose a workflow. Keep personal configuration and
runtime records outside this source repository. There is no plugin marketplace,
automatic update service, or multi-user configuration center planned for the
foreseeable future. This release adds no unified cross-tool runtime or mandatory
migration lifecycle. Safety checks for explicitly requested project adoption
remain unchanged; ordinary development does not require adoption.

## Upgrade, recovery, and moved projects

- A plan includes retired directories and marked blocks. Their removal requires
  `--allow-removals` as well as the matching `--expected-plan`. Modified retired
  content is never removed automatically. Overlapping, excluded, reserved, and
  non-canonical manifest targets are rejected before installation.
- Mutating installer commands hold an OS lock. A persistent transaction record
  blocks another apply or rollback after an interrupted operation. Run
  `python scripts/install_codex.py recover --codex-home <home>` to restore the
  pre-operation managed content, then inspect a fresh plan. Recovery refuses
  unexpected managed edits. It does not modify text outside managed blocks.
- New backups validate metadata and directory digests before restoring and
  verify outputs afterward. Legacy v1/v2 backups remain readable but do not
  provide the new integrity guarantee. Digests detect accidental corruption,
  not deliberate tampering by an actor who controls the entire private store.
- An unchanged apply does not replace the last useful rollback point.
- The project adapter recognizes a single pre-remote root-commit profile after
  adding `origin`; conflicting candidates are not silently combined. Existing
  path-derived memory and recovery keys remain compatible.
- To associate a moved project's records explicitly, run the installed
  `skills/work-governance/scripts/link_identity.py` with `--kind memory`,
  `--kind work-state`, or `--kind adapter`, `--project <new-path>`, and
  `--previous-key <old-key>`. The default operation is a read-only preview.
  The old key is available in the existing index filename, profile, or work
  record; an old directory need not still exist.
  Apply that association using `--apply --expected-key <preview-project-key>`.
  It records one bounded local alias, never moves or copies record bodies, and
  refuses an occupied destination. Stores are separate and linked individually;
  there is no automatic cross-store migration. Normal helper commands resolve
  the association without changing the project's files.

## Preparing a public snapshot

`python scripts/check_public.py` scans tracked and non-ignored untracked source.
`python scripts/check_public.py --revision HEAD` also checks all ancestors of
the selected revision, including commit identities. `--deny-term` adds a private
project-name check; `--allowed-author` explicitly approves one public identity.
The checker reports locations and categories, not matching secret values. It
is a lightweight review aid, not proof that no private material exists.

Keep private history unchanged and prepare an independently reviewed, sanitized
snapshot for a future public repository. A license and the intended public
author identity must be decided before publication. This checkout has no public
license yet; no remote or publication is performed by these commands.
