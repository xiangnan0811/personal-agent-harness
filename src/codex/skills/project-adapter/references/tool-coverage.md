# Project tool coverage

Use the explicitly selected Codex, OMP, Claude Code, AGY or Pi installer and the target's observed help, diagnostics and source labels. Inspect only relevant sources and keep credentials and unrelated histories out of evidence.

## OMP

Inspect effective project authority and skill providers. Native OMP user context can shadow other user context; same-name native skills can win over Codex/Claude copies. Record overlaps without disabling providers. Keep native review routing in the OMP entrypoint, not generic methods.

Keep native `/handoff` available. The harness exports project-local continuation through the distinct `matt-handoff` skill, included by default; neither command replaces the other. Before explicitly omitting `matt-handoff` in favor of a native method, verify its output location, accepted choices, candidate coverage and lifecycle behavior. Native compaction alone is not equivalent to a recovery document. Never overwrite unknown provider content. Session-only CLI diagnostics do not establish ordinary-session discovery.

## Codex

Use existing installer plan/apply interfaces for separately authorized delivery; inspect actual loaded project authority and selected skill provider afterward. Command-oriented wrappers carry `disable-model-invocation: true` and Codex `policy.allow_implicit_invocation: false`; method skills set implicit true. Verify supported invocation on the target instead of asserting that another host interprets these metadata fields identically. Review must cover the actual base-to-HEAD and relevant staged/unstaged/untracked candidate; no implicit commit or publication.

## Claude Code

Use `install_claude.py` for separately authorized delivery. Pass the effective config directory with `--claude-home`. Skill discovery is native under `skills/<name>/SKILL.md`; the user block goes in `CLAUDE.md`. Inspect project and ancestor `CLAUDE.md`, imports and scoped rules before changing project entrypoints. Verify any `AGENTS.md` fallback with the actual runtime, or propose a thin authorized pointer to canonical authority. Discovery from initialization is distinct from ordinary-session loading and behavior.

## AGY

Use `install_agy.py` for authorized delivery to the shared AGY config directory
(`--agy-home`, conventionally `~/.gemini/config`; for Antigravity App SSH remote
projects, install into the remote host's `~/.gemini/config`). Inspect effective
providers by surface:

- **Antigravity App:** Inspect project-effective rules, skills, plugins, and
  custom agents in **Settings -> Projects -> `<project>` -> Customizations**
  (multiple personal rule files can each appear as `user_global`), and inspect
  global source paths/manifests in **Customizations -> Installed** (hover the
  **Global** badge). The App ignores CLI-only `~/.gemini/antigravity-cli/skills/`
  and `~/.gemini/skills/` roots and rereads rules/skills before each turn without
  `/skills reload`. Direct generic prose requests for explicit-only skills to
  `/<skill-name>` rather than treating `agy -p "/skills"` as App-authoritative or
  guessing file paths; when the user specifies **PAH**, inspect workspace
  customization sources (`personal_customization_dir`, `.agents/`, `skills.json`)
  and report higher-priority shadowing, exclusions, or unverifiable global
  selection rather than advising a shadowed/missing slash command as PAH.
- **Antigravity CLI:** From the target workspace, inspect effective skill `name`,
  `path`, and `model_invocable` with `agy -p "/skills" --output-format json`.
  When the user specifies **PAH** as the provider, report if a different
  provider owns that name.
  CLI skills under `~/.gemini/antigravity-cli/skills/` and `~/.gemini/skills/`
  take precedence over workspace and config skills. Check cross-tool
  `~/.agents/skills/` on supported CLI versions.

On both surfaces, inspect workspace `.agents/`, manifests (`skills.json`,
`rules.json`, `plugins.json`), plugins, and repository personal folders. Rules
accumulate from applicable project files, `AGENTS.md` and `GEMINI.md` under both
`~/.gemini/` and `~/.gemini/config/`, and `~/.gemini/config/rules/*.md`. Verify
effective `research` agent selection before claiming execution-enforced
read-only, no-network proof, because a same-name custom agent can override the
built-in `research` subagent.

Preserve built-in skills and slash commands. Native `/plan` (and CLI `--mode plan`)
artifacts use AGY host placement with native approval boundaries; other tools'
plans remain read-only and controllable scratch stays project-local. Neither
temporary `invoke_subagent` branch/shared workspaces nor App's New Worktree Mode
replaces repository-local `.worktrees/<safe-name>` without an explicit override;
in multi-folder App Projects verify checkout roots and pass explicit `--project`.
Distinguish two sandbox limits: if the sandbox blocks reading/executing installed
helpers under `~/.gemini/config/skills/`, changing `--state-root` cannot launch
the script (use an explicit permission grant or approved unsandboxed run); if
the helper can run and only the default global cache is unwritable, use
permission/unsandboxed approval or an authorized external `--state-root` outside
the target checkout (both `project_memory.py` and `project_adapter.py` use
`--state-root`).

## Pi

Use the `install_pi.py` plan/apply interfaces for separately authorized delivery to the Pi agent home (conventionally `~/.pi/agent` via `--pi-home`; `PI_CODING_AGENT_DIR` overrides the default but the installer does not read it, so pass the effective path explicitly). Do not share an agent home with Codex, OMP, or AGY; `plan`, `rollback`, and `recover` refuse a home recorded by another platform; when state cannot be attributed and its backup is unavailable, they refuse rather than overwrite the entrypoint. Inspect effective context sources: a same-directory `AGENTS.override.md` replaces `AGENTS.md`/`CLAUDE.md`, and discovered context can load without project trust even though project `.pi` settings, extensions, and skills require it. Preserve built-in tools, packages, and slash commands; do not edit `settings.json`, `auth.json`, `models.json`, `models-store.json`, `mcp.json`, `keybindings.json`, `trust.json`, `extensions/`, or installed packages. Pi has no mandatory Plan or subagent system; verify an installed extension's dispatch/wait behavior, model/effort, and write scope before relying on it, otherwise use the shared project-local work record. `disable-model-invocation: true` remains explicit-only. Same-name skill collisions follow discovery order; report them rather than overwriting or disabling providers.

## T3 Code (host)

T3 Code is a host/control surface, not a platform with an installer. Inspect the
actual T3 version, selected provider, provider home, permission mode, worktree
cleanup, and exposed orchestration tools. Use `t3-code` when available in a T3
thread; otherwise continue normal PAH routing. Confirm loaded entrypoints and project authority for the actual controller and
effective provider home you use (such as Codex, Claude Code, Pi, or
Antigravity). Read project authority explicitly if omitted. Consult the T3 Code
host guide (`docs/guides/t3-code.md`) for version-sensitive provider checks.
Keep repository-local `.worktrees` as the default; T3's native location needs
an explicit user or project override. Verify recovery retention and pickup before
relying on cleanup. Full access is not read-only proof. Record the observed T3
version, provider, tools, actual path/branch, and writes before/after. `omp`
remains standalone; no T3/ACP bridge is supported here.

## Manual fallback and evidence

When native discovery cannot be verified but file access is available, provide an exact installed/source method path: “Read `<actual-path>/work-governance/references/execution.md` and its completion reference; continue the authorized work under existing decisions.” Choose the relevant actual method, not a guessed path. Label this manual consumption. Do not claim it proves ordinary skill discovery.

For every substitution record the target/tool version when observed, source/provider, invocation, tested behavior, artifact path and remaining limits. A same-name directory or reported command is only a candidate. Selection flags enforce an operator decision; installers do not discover equivalence. Source changes require reinspection, not automatic equivalence inheritance.
