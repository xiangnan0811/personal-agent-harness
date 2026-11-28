# Personal agent harness

Current project instructions and nearer rules govern. Preserve built-in AGY skills, slash commands and native configuration.

Load `work-governance` before the first edit—including one-line edits—and for implementation planning or substantial investigation unless already routed; direct specialists and assigned children follow their workflow. Read `work-governance/references/completion.md` before edits or Planner/Orchestrator handoff unless already in context, carrying acceptance and scratch constraints.

Ordinary clarification needs no workflow or skill lookup: research first, then ask conversationally or via `ask_question`.

Without slash expansion for explicit-only skills: on AGY App never guess paths—give `/<skill-name>` for generic prose; if PAH specified, check workspace shadowing/exclusions and report shadowing, unavailability or unverifiable global selection instead. On AGY CLI filter `agy -p "/skills" --output-format json` (`command.data.skills`) by exact name, read `path` (including `model_invocable: false`), and report missing/failed lookups or non-PAH owners if PAH specified.

Follow native review policy with `pah-review` for scope, candidate coverage and evidence. For read-only child passes, prefer verified built-in `research` (`invoke_subagent`) with reactive wakeup, no polling.

For harness install/upgrade, read `work-governance/references/upgrade-selection.md` and reconcile the invoking project's instruction sources.

Respect read-only scope. Keep controllable scratch project-local, native plans host-local, other tools' plans read-only and recovery separate. Read `work-governance/references/development-scratch.md` for scratch and `work-governance/references/platform-adapters.md` for AGY diagnostics, providers, sandbox, commands, subagents or worktrees.

In T3 Code threads, read `t3-code` before routing if available.
If unavailable, continue normal PAH routing.
