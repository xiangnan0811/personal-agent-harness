# Personal Agent Harness

Personal, tool-neutral workflow rules with small adapters for **Codex, Grok,
and OMP**. Clear work proceeds directly; discovery, decision questions, review,
and recovery are used when the work needs them.

Deliver the minimal complete implementation under current contracts, preserve
necessary safeguards, and add mechanisms only for concrete needs. Continue
through required repairs and verification, then stop once requirements and checks
pass without material unresolved issues.

The source repository stays separate from business repositories and coding-tool
runtime directories. Project-specific instructions remain authoritative.

## What it provides

| Skill | Purpose |
| --- | --- |
| `work-governance` | Route implementation and investigation; verify outcomes and synchronize specs. |
| `project-adapter` | Discover existing project authority and verification commands. |
| `project-memory` | Retrieve pointers to current contracts and lasting decisions. |
| `grill-with-docs` | Resolve material user-owned decisions after checking existing evidence. |
| `bounded-subagent-orchestration` | Coordinate bounded read-only investigation when useful and allowed. |
| `independent-review` | Review an explicit scope without editing it. |
| `pre-commit-review` | Check the actual commit candidate and reuse valid evidence. |

The installers also include the temporary `trellis-requirement-routing`
compatibility adapter for existing Trellis projects. Ordinary development does
not require project adoption or a task journal.

Discovery profiles, memory indexes, and cross-session recovery records stay in
bounded private state outside project repositories. Memory stores pointers,
not document bodies or conversation history.

## Scope and boundaries

- Installers manage shared skills and small platform entrypoints: two marked
  Codex user `AGENTS.md` blocks, one Grok rule file, and one OMP agent-home
  `AGENTS.md` block.
- Source edits do not install or upgrade the harness. Each consumer installation,
  upgrade, or repository adaptation needs separate explicit authorization.
- Tool configuration, system skills, agent definitions, secrets, caches, and
  task history remain outside installer management.
- Each tool keeps its native discovery, permissions, child-agent, and memory
  mechanisms. Other tools can use the shared contract; installers are supplied
  only for Codex, Grok, and OMP.

## Requirements

- **Python 3.11+** for installers, helpers, and checks; standard library only.
- **Git** for repository-aware helpers and source validation.
- Installed Markdown guidance can still be used without Python; helpers report
  errors when they cannot run.

## Quick install

This source targets **`0.9.8`**, matching all three installer manifests. Verify
the upstream tag and commit when choosing a release. An upgrade without an
explicit version selects the latest stable upstream tag by Semantic Version;
the installer itself uses this checkout and does not fetch releases.

Run from the selected source checkout. Inspect `plan` first, then replace
`PLAN_ID` with the returned plan id before running `apply`. Use your actual
tool-home path if it differs from these conventional locations.
The target home must already exist as a normal directory.

### Codex

```sh
python3 scripts/install_codex.py plan --codex-home "$HOME/.codex" --show-diff
python3 scripts/install_codex.py apply --codex-home "$HOME/.codex" --expected-plan PLAN_ID
```

### Grok

```sh
python3 scripts/install_grok.py plan --grok-home "$HOME/.grok"
python3 scripts/install_grok.py apply --grok-home "$HOME/.grok" --expected-plan PLAN_ID
```

### OMP

```sh
python3 scripts/install_omp.py plan --omp-home "$HOME/.omp/agent"
python3 scripts/install_omp.py apply --omp-home "$HOME/.omp/agent" --expected-plan PLAN_ID
```

Taking over existing unmanaged content requires `--adopt-existing`;
planned removals require `--allow-removals`.
Local edits to managed content are treated as conflicts and preserved;
`--adopt-existing` does not override them.
See the [installation and recovery guide](docs/guides/installation.md) for
PowerShell examples, custom homes, upgrades, rollback, and interrupted operations.

## Validate the source

Use `python3` on Linux/macOS or `python` on Windows:

```sh
python3 scripts/verify_static.py
python3 scripts/sync_manifests.py --check
python3 -m unittest discover -s tests
python3 scripts/context_budget.py
python3 scripts/check_public.py
```

CI runs these checks on Linux and Windows with Python 3.11 and 3.13. Passing
source checks does not establish fresh-session loading or behavior in a coding
tool. See the [validation guide](docs/guides/validation.md) for evidence limits
and native acceptance.

## Documentation

- [Documentation index](docs/README.md): guides, contracts, decisions, and
  installed skill references.
- [Cross-tool adapter contract](docs/contracts/cross-tool-adapter.md): shared
  behavior, authorization boundaries, and acceptance requirements.
- [One-time project adoption](src/codex/skills/project-adapter/references/adoption.md):
  read-only inventory, existing authority, and migration acceptance.
- [Repository-local worktrees](src/codex/skills/work-governance/references/repository-worktrees.md)
  and [development scratch](src/codex/skills/work-governance/references/development-scratch.md):
  on-demand location, isolation, and cleanup procedures.

Keep personal configuration and runtime records outside this source repository.
A plugin marketplace, automatic update service, and multi-user configuration
center are outside the current design. Public publication also requires a license
and an approved author identity; this checkout has no public license yet.
