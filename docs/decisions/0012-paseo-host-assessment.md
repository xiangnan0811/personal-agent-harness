# Paseo Host Assessment

- Status: accepted
- Continues the [cross-tool adapter contract](../contracts/cross-tool-adapter.md)
  host-versus-platform boundary and the optional
  [`t3-code`](../guides/t3-code.md) precedent.

## Context

Moving daily work across PAH's five providers (OMP, Codex, Claude Code, AGY,
and Pi) from a terminal workbench (Herdr) to Paseo raised two questions:
whether Paseo conflicts with PAH, and whether PAH needs new platform support
or workflow changes.

Assessment against Paseo 0.20.2 and PAH 0.11.16 found these differences that
matter to PAH:

- **Providers keep their own homes.** Built-in providers launch from the daemon
  environment: Claude Code through the Agent SDK (`user`, `project` and `local`
  settings), Codex `app-server`, Pi `--mode rpc`, OMP `--mode rpc-ui`, and AGY
  `agy acp` through Paseo's built-in provider plugin. PAH entrypoints and skills
  load as they do outside Paseo.
- **Plugins inject standing instructions into every provider, AGY included.**
  They can direct UI rendering, temporary-file locations and PR/push workflows,
  so they compete with project authority rather than only spending context.
- **Paseo installs six global skills.** `paseo`, `paseo-advisor`,
  `paseo-committee`, `paseo-handoff`, `paseo-help` and `paseo-plugin` land in the
  provider skill roots without colliding with PAH names. `paseo-handoff` triggers
  implicitly on "handoff" and launches a live agent, whereas PAH's explicit-only
  `matt-handoff` writes `.agent-state/handoffs/<id>.md`.
- **Default modes are not read-only.** OMP defaults to `full` and AGY to
  `full-access`; AGY `plan` still executes edits after approval. The daemon stops
  an agent raising its own mode but does not cap the modes it gives children or
  schedules.
- **OMP native `/plan` is a TUI handler** and arrives as an ordinary turn over
  `rpc-ui`; OMP's `planner` task still works.
- **Worktree cleanup can remove recovery state.** Forced or clean archive of a
  Paseo worktree deletes checkout-local ignored files, including `.agent-state/`
  handoffs. Fresh-agent schedules run unattended and archive their run workspace
  by default.

## Decisions

### Paseo is a host, not a sixth platform

Under the existing [cross-tool adapter contract](../contracts/cross-tool-adapter.md),
a control surface driving supported providers does not change
`required_platforms`, installers, manifests, release checks, or startup
entrypoints. PAH adds no `paseo` skill and no startup trigger line; host and
plugin prompt text stays outside PAH's source word budgets.

The operational boundaries below are written to a "Paseo host" section in the
on-demand `work-governance/references/platform-adapters.md` (Codex and OMP
variants), like the T3 section, at no startup cost. The plugin conflicts are
already visible in daily use, so a record that only agents reading `docs/`
would see is not enough. A separate skill or startup rule waits for evidence
that the on-demand section is missed.

### Project authority and PAH authorization outrank host and plugin prompts

Paseo's injected host and plugin instructions govern host UI and control-plane
mechanics, never project authority. They do not authorize commits, pushes,
force-pushes, PR mutations, or writing controllable scratch outside the
project-local scratch convention. When a plugin directive conflicts with
current project authority or PAH authorization and scratch boundaries, project
authority and PAH win unless the user explicitly invokes that host workflow.

A host action the developer sends, such as a Follow-up batch listing fixes,
pushes and thread replies, is that explicit invocation, limited to the listed
actions for that batch; merging and archiving stay with the user. Files the
host renders may live in project-local scratch, which Paseo can load, so the
rendering convention needs no scratch exception.

### Keep provider workflows, read-only verification, and skill boundaries intact

- **Read-only and child-scope boundaries.** Runtime approval modes, daemon
  ceiling checks, and Paseo dispatch tools (`create_agent`, `paseo-advisor`,
  `paseo-committee`) do not widen task scope or guarantee no-write execution.
  For read-only work under default-unattended modes (OMP `full`, AGY
  `full-access`) or non-read-only `plan` modes (AGY), rely on tool constraints
  and before/after checkout state.
- **Handoff distinction.** Treat `paseo-handoff` as Paseo's live agent-to-agent
  dispatch mechanism and `matt-handoff` as PAH's explicit file-based recovery
  export under `.agent-state/handoffs/`.
- **OMP Plan and transport scope.** Use an interactive OMP session when native
  Plan is selected; keep OMP's `rpc-ui` transport separate from the T3-specific
  ACP bridge decision.
- **Worktrees and unattended runs.** PAH's repository-local
  `.worktrees/<safe-name>` default and explicit-override rules still apply.
  Keep a Paseo worktree until candidate edits and needed `.agent-state/`
  continuation are durably preserved outside it. When an agent creates or
  changes a fresh-agent schedule or heartbeat, apply
  [PAH's task-specific unattended confirmation](../../src/codex/skills/work-governance/references/bounded-runs.md#run-unattended-after-task-specific-confirmation);
  schedules the user creates directly need no further proposal.

### Herdr-to-Paseo transition

Keep write ownership of a checkout with one host at a time and finish terminal
sessions before importing them into Paseo. Passive Herdr status hooks gated on
`HERDR_ENV=1` (such as Pi's `herdr-agent-state.ts`) remain inert outside Herdr,
whereas Pi's `pi-subagents` `machine: "local"` requires `HERDR_ENV=1` and
`HERDR_PANE_ID` (or `REX_SESSION`) and fails under Paseo unless reconfigured
away from local terminal-tab placement.

## Consequences

No PAH installer, manifest, entrypoint or skill changes for Paseo 0.20.2. The
only runtime change is the on-demand "Paseo host" section in
`platform-adapters.md`, and the cross-tool adapter contract names Paseo beside
T3 Code.

The findings reflect Paseo 0.20.2 and live `agy acp` and OMP `rpc-ui` probes. A
Claude Code session inside Paseo loaded the global entrypoint, `work-governance`,
the PAH and Paseo skills and the plugin instructions together. Fresh-session
loading for Codex and Pi inside Paseo, and third-party worktree-manager plugins,
remain unverified. Version-sensitive details belong in the platform-adapters
section or a future operations guide, not in this record.
