# T3 Code Host Integration

[Documentation index](../README.md) · [Root README](../../README.md) · [Installation](installation.md)

T3 Code is a control surface that drives installed provider CLIs and ACP agents.
It is not a project platform and has no separate PAH installer. This guide covers
the source-level `t3-code` adapter and operational practices; it does not install
T3, edit T3 configuration, or prove native acceptance.

## Adapter design: thin skill, thick ops guide

`t3-code/SKILL.md` intentionally contains only stable, mechanism-agnostic
governance invariants (scope precedence, read-only verification under Full Access,
self-contained child briefs, full candidate fidelity, ephemeral worktree/state
boundaries, and secret/authority checks). It avoids repeating T3's injected
orchestrator prompt or hardcoding fast-changing tool names, parameter limits, and
version-specific bugs.

All provider quirks, T3 worktree/checkpoint internals, remote/mobile pairing
recipes, ToS boundaries, and community pitfalls live here for human operators.
Reverify behaviors against your actual T3 version and exposed tools before
relying on any observation below.

## Controller and provider architecture

The optional shared `t3-code` skill is available through all five installers:

- **Codex:** default or shared `~/.codex`.
- **Claude Code:** its actual config directory (`~/.claude` or `CLAUDE_CONFIG_DIR`).
- **OMP:** standalone agent home only (`omp` is not a T3 provider here; no ACP
  bridge, stdio shim, or fork is included).
- **AGY:** `~/.gemini/config` (linked into T3's Antigravity global skills).
- **Pi:** the existing Pi agent home.

Verify the `t3-code` skill, normal PAH rules and skills in the selected provider's
effective home. Use that provider's own installer.

### Controller selection and loading

PAH does not pick a controller. Verify a fresh session with the actual
controller provider, model, and effective provider home you rely on (such as
Codex, Claude Code, Pi, or Antigravity). Changing controllers or provider homes can change rule and skill
discovery. Use `t3-code` before PAH routing only if available in the active T3
session; otherwise continue ordinary PAH routing. If project rules are omitted,
read the canonical sources explicitly and record that as manual loading.

Some Antigravity profiles may omit rules or T3 MCP tools. Treat this as a
provider-specific caveat to verify, not as a default controller assumption.

### Provider matrix and observed quirks (version-sensitive)

| Provider | T3 runtime home | PAH entrypoint | PAH skills | Version-sensitive quirks to verify |
| --- | --- | --- | --- | --- |
| Claude Code | Default `~/.claude`; separate `CLAUDE_CONFIG_DIR` is isolated | `CLAUDE.md` and project authority | Config-dir `skills` + project `.claude/skills` (config-dir wins on name collision) | One skill per message; Full Access can still prompt; Plan mode may repeat `t3_thread_read` prompts; separate config dir needs its own PAH install |
| Codex | Default/shared `~/.codex`; extra managed accounts use a T3 shadow home; custom `CODEX_HOME` is isolated | `AGENTS.md` | `~/.codex/skills` + project `.agents/skills` | Subscription sharing ("Connect with ChatGPT") may reject native `spawn_agent` (`subscription_sharing_unsupported_capability`) and stall the parent—use `delegate_task` or CLI login; shadow-home conflicts can disable the provider |
| Pi | Existing Pi install and home | Agent-home `AGENTS.md`; project authority | Agent-home skills, project `.pi/skills`, shared `.agents/skills` | Async `pi-subagents` may be invisible in the Agents UI (prefer `delegate_task`); parent can remain `running` after a steered delegate notice; may fall back to Supervised; extension stderr may be dropped; project `.pi` needs trust |
| Antigravity | T3-managed official ACP runtime with separate sign-in/profile | Global/project rules may not load | Linked global `~/.gemini/config/skills` or `~/.gemini/antigravity-cli/skills` + project `.agents/skills`, `.gemini/skills`, `.agent/skills` | Global/project rules, MCP servers, and hooks may be excluded/ignored; T3 MCP tools (`delegate_task`, `t3_thread_launch`) may be dropped by schema size limits; fallback to native `invoke_subagent` for read-only work or switch controller |
| `omp` | Standalone only (excluded by user decision) | Standalone OMP home | Standalone OMP home | Not integrated; do not add `omp acp`, a shim, or a fork in PAH |
| `OmO` | Separate Pi fork; may run via T3's Pi provider | Pi adapter, not OMP | Pi skills | Do not apply OMP `RULES.md` or OMP Planner procedures |

## Worktrees, checkpoints, and local state

These are operational settings and T3 behaviors (not automatic changes):

- **Worktree location and attachment:** PAH defaults to the primary checkout's
  `.worktrees/<safe-name>` and respects project prohibitions and explicit path
  choices. Use T3's native worktree location only after an explicit user or
  project override. T3 may default to a per-machine location such as
  `~/.t3/worktrees`. If it cannot create or attach the required repository-local
  checkout, report the limitation; do not silently use another location or
  imply that T3 turn diffs or PR tools cover an unattached checkout. For the
  default procedure, see the [repository-local worktree policy](../../src/codex/skills/work-governance/references/repository-worktrees.md).
- **Cleanup policies:**
  - *Uncommitted changes* (default): preserves tracked edits and untracked
    files, but **deletes ignored files** such as `.env`, build output, and
    checkout-local `.agent-state`.
  - *Any local files*: can preserve ignored files except `node_modules`. Verify
    what happens in your version for the specific action you intend to use.
  - *Edited tracked files*: preserves tracked edits only.
- **Thread deletion:** deleting a thread's worktree can pass `force: true` and
  discard uncommitted changes without confirmation. Verify recovery and candidate
  retention before deleting a thread; do not export state without a request.
- **Checkpoints:** T3 saves hidden Git refs under `.git/refs/t3/checkpoints/`
  using a temporary index (`git add -A -- .`), capturing tracked and untracked
  files (excluding ignored files). Keep secrets ignored so untracked secrets do
  not enter checkpoint objects. Checkpoint revert coordinates workspace and
  conversation and runs `git clean -fd`, removing untracked files while keeping
  ignored files. Checkpoints are not commits or review candidates.
- **Project setup scripts (`t3.json`):** inspect `t3.json` before enabling
  worktrees. `runOnWorktreeCreate` can execute automatically with `async: true`
  by default (wait for setup before trusting dependencies/tests), `runOnSettle`
  runs on settle, and `t3.json` has no instructions field—keep project authority
  in canonical instruction files.

### Recovery and explicit handoff

PAH looks for `.agent-state` in the current checkout by default. Before relying
on recovery in a T3-managed worktree, use a disposable project to test the
intended cleanup action with a non-sensitive recovery record. Then reopen the
checkout and verify that `private_work_state.py current --project <checkout> --id <id>`
finds the same record and matches the workspace. File survival alone does not
prove pickup. Protect or reconstruct the candidate separately; a handoff does
not preserve edits or untracked files by itself.

If retention or pickup is unverified, keep the source checkout until the work
finishes or its continuation is durably carried in a surviving store. An
[explicit handoff](../../src/codex/skills/work-governance/references/handoff.md)
exported inside a T3 worktree lives in that worktree's own recovery root
(`.agent-state` by default, or another safe `--state-root` inside the same
checkout) and is removed with it; merely reading it into a session does not
replace persistent recovery, so keep the worktree while that handoff is the only
durable copy. Return its exact path and verify the new session can read it and
re-identify the candidate. Do not silently relocate, copy, or merge recovery
stores, and do not assume another checkout will find the old record
automatically.

## Remote/mobile access and ToS boundaries

### Mobile and remote pairing

- **Prefer `tailscale serve` over public exposure:** T3 binds locally (e.g.,
  `localhost:3773`). Expose it only across your private tailnet via:

  ```sh
  tailscale serve --bg 3773
  ```

  **Never use `tailscale funnel`**, which exposes your local coding agent
  control plane to the public internet. Alternatively, use T3 Connect under
  *Settings -> Sharing & access* when managed tunneling is preferred.
- **Keep the host awake:** host sleep severs mobile sessions.
- **Credential hygiene:** pairing links/tokens act as full credentials; never
  create or share them unasked, and do not treat `t3 thread list|show` as
  read-only proof if it opens a full-access session.
- **Remote safety mode:** avoid running unattended `Full Access` from mobile
  when quick diff review is difficult; prefer **Supervised** mode with approval
  prompts, or restrict `Full Access` to disposable isolated worktrees backed by
  deterministic tests/hooks and clean Git state.

### Subscription ToS operational boundaries

- **Official BYOS CLI vs. proxy gateways:** T3 drives locally installed and
  authenticated official CLIs (`claude auth login`, `codex login`, etc.),
  avoiding the high-risk OAuth-token extraction, header spoofing, and
  multi-account proxy rotation patterns that trigger gateway bans.
- **Personal interactive limits still apply:** consumer plans (Pro/Max/Plus) are
  for interactive individual work. Avoid unattended multi-thread automation
  loops that burn extreme token volumes via parallel `delegate_task` swarms;
  use usage-billed API keys for heavy automated workflows.
- **Network/region stability:** keep the host machine in a stable, supported
  network environment rather than authenticating across shifting mobile/VPN IPs.

## Delegation and community runtime pitfalls

Verify current T3 behavior before assuming any of these limits still apply:

- **`parent_not_active` wake race:** rapid delegation during an SDK wake turn
  before T3 commits the parent run state can fail with `parent_not_active`.
- **Project/worktree inheritance:** `delegate_task` inherits the parent thread's
  `projectId`/worktree (cross-repository delegation is constrained; `t3_thread_launch`
  or `create_threads` open top-level threads and should not be used for routine
  fan-out).
- **Mixed fan-out serialization:** combining native foreground subagent calls
  and MCP `delegate_task` in one assistant message can serialize execution;
  prefer homogeneous batches.
- **Prompt caching cost inflation:** delegated SDK child processes can hit
  different prompt-cache TTL tiers than native subagents, raising token burn in
  long tool loops.
- **Resuming vs. recreating child threads:** follow T3's current continuation
  guidance (`t3_thread_send` vs. new `delegate_task`) instead of forcing brand-new
  child worktrees on every follow-up when T3 permits resuming.
- **Contract edge cases:** `role` (`review`, `research`, etc.) and `runtimeMode`
  are labels/approvals, not write sandboxes (`interactionMode: "plan"` varies by
  provider); `mode: "wait"` times out (e.g., 45s) without canceling the child—do
  not spawn duplicates on timeout, and use `task_cancel` rather than
  `t3_thread_interrupt` on a `childThreadId`; `isolation: "worktree"` branches
  from the parent commit and excludes uncommitted edits (use `shared` for the
  active candidate); `task` and `title` have host length caps (e.g., 120k/512
  chars); do not invoke `preview_*` unasked for self-verification when project
  tests suffice.

## Verification checklist

Source checks (verify delivery and word budgets, not T3 runtime behavior):

```sh
python3 -B scripts/verify_static.py
python3 -B scripts/sync_manifests.py --check
python3 -B -m unittest discover -s tests
python3 -B scripts/context_budget.py
python3 -B scripts/check_public.py
```

Follow the [validation guide](validation.md) for source-local scratch rules.

Native T3 acceptance, in a disposable project:

1. Start a fresh T3 thread for each controller setup you rely on. Record the T3
   version, provider, controller model and effective provider home.
2. Confirm which project rules and PAH entrypoints actually load. When
   `t3-code` is available, confirm it is read before normal routing; when skipped
   or unavailable, confirm ordinary PAH routing still works. Record manual
   loading separately, and verify `work-governance` before implementation.
3. If delegation is part of your workflow, verify the actual tools exposed by
   that controller (for example `orchestrator_capabilities` and `delegate_task`).
   Run one self-contained, non-recursive read-only child review and compare
   `git status` and diff before and after. Follow native continuation without
   polling. If delegation is unavailable, report the gap and continue locally
   where allowed. Full Access is not a no-write guarantee.
4. If using worktrees, verify Git registration, branch and actual execution path
   under `.worktrees/` by default. If explicitly opting into T3's native location,
   verify that path and any T3 diff/PR attachment you intend to rely on.
5. If relying on recovery, run the cleanup-and-pickup check above, or verify
   that the new session can read the exact authorized handoff. Record the action
   and result; don't infer pickup from policy names or file survival.

Record observed tools, commands, checkout and before/after writes. Do not claim
native acceptance for another controller or from source checks alone.

## Troubleshooting

- **`t3-code` not visible:** verify the skill is installed in the provider home
  T3 actually loads (`~/.codex`, `~/.claude` / `CLAUDE_CONFIG_DIR`, Pi home, or
  linked `~/.gemini/config/skills` for AGY). Continue normal PAH routing if the
  skill is not available; do not change provider setup implicitly.
- **T3 tools missing on Antigravity:** record provider and T3 version; use native
  AGY `invoke_subagent` for read-only work or switch controller to Claude Code or
  Codex.
- **Child thread not visible:** use `delegate_task`; Pi async subagents and some
  native subagent paths may not appear in the Agents UI.
- **Review child wrote files:** stop, inspect the full diff, and repair or
  discard only with authorization.
- **Worktree cleanup deleted recovery:** report the loss and check for a known
  authorized handoff or backup. Do not automatically search, restore, or merge
  stores. Verify future retention and pickup before relying on that cleanup policy.
- **Codex native subagent failure:** switch to `delegate_task` or CLI login; do
  not retry the failing native path.
- **Mobile connection drops:** switch from `tailscale funnel` to `tailscale serve --bg 3773`
  (or T3 Connect), disable host sleep, and re-issue short-lived pairing links.

## Non-goals

This adapter does not install T3, create a T3 provider for `omp`, add an ACP
bridge or fork, edit T3/provider configuration, or make T3 a required project
platform. It does not prove native T3 acceptance or replace per-provider PAH
adapters.
