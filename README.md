# Personal Agent Harness

Personal, tool-neutral engineering workflow rules with small installers for
**Codex, OMP, AGY, and Pi** and project setup procedures for **OMP, Codex, Claude
Code, AGY, and Pi**. Clear authorized work proceeds directly; explicit interviews,
specs, tickets, review, and recovery are used when useful, not as task prerequisites.

Agree on direction and major details, then continue through implementation,
necessary repairs, verification, and applicable review without routine approval
pauses. Project-specific instructions remain authoritative. Source changes do not
install guidance, change personal configuration, or authorize commits or release.

## What it provides

The shared catalog contains **47 skills**, covering **all 38 skills** in the pinned
Matt Pocock repository, including productivity, experimental and frozen methods.
See the [complete Matt catalog](src/codex/skills/work-governance/references/matt-catalog.md)
for every name, source and status. Five reference owners are required by
all installers; other entries can be omitted after explicit user selection or
verified native-equivalence selection. Availability in the catalog does not mean
that every skill is installed or loaded on every task.

The original harness methods remain available alongside the complete Matt catalog:

| Skill | Purpose |
| --- | --- |
| `work-governance` (required) | Short routing, authorization, execution, and completion contracts. |
| `project-adapter` (required) | Discover existing authority, stack, and verification entrypoints. |
| `project-memory` (required) | Retrieve pointers to current contracts and lasting decisions. |
| `independent-review` (required) | Evidence-based, read-only review of the actual candidate. |
| `pre-commit-review` (required) | Assess the actual commit candidate and reuse valid evidence. |
| `grill-with-docs` | Explicit batch interview or design stress-test; never automatic clarification. |
| `bounded-subagent-orchestration` | Bounded read-only investigation when useful and allowed. |
| `t3-code` | Lightweight T3 Code host governance adapter; conditional use in T3 threads, complementing host mechanics. |
| `trellis-requirement-routing` | Compatibility routing for existing Trellis-managed projects only. |
| `setup-project` | Inspect, propose, and apply authorized project setup without duplicating authority. |
| `to-spec` | Turn agreed direction into a buildable behavioral specification. |
| `to-tickets` | Slice approved work into complete, verifiable dependency-linked units. |
| `matt-implement` | Execute an approved request, spec, or ticket through completion. |
| `implement-spec` | Complete the whole approved graph, in parallel when safe or sequentially. |
| `matt-handoff` | Explicit compact continuation in dedicated project recovery storage. |
| `retro` | Evidence-backed improvement proposals without automatic rule/config edits. |
| `diagnosing-bugs` | Discriminating probes and responsible-cause repair using supplied failures. |
| `tdd` | Public-behavior tests and useful vertical red/green cycles. |
| `codebase-design` | Deep interfaces, real callers, locality, and proportionate complexity. |
| `improve-codebase-architecture` | Read-only assessment of concrete architecture friction. |
| `prototype` | Disposable runnable experiment answering one stated design question. |

`ask-matt` helps choose a method; `wayfinder` maintains the whole map of large
uncertain work, its decisions, dependencies and ready frontier. Other additions
include `research`, `triage`, `domain-modeling`, `teach`, `wizard`, writing methods
and the remaining upstream skills. Full methods and supporting resources ship
offline and load on demand, under the [compatibility rules](src/codex/skills/work-governance/references/matt-compatibility.md).
Previously this project selectively absorbed engineering ideas and omitted
standalone entrypoints and non-engineering categories; that scope is superseded.

User-command methods are explicit-only. Diagnosis, testing, and design methods
may be selected when relevant; host metadata and native invocation differ.
Ordinary necessary clarification stays conversational and does not invoke a deep
interview. Small work can remain in conversation; medium work may use a spec or
handoff; large work may use a dependency graph. No mandatory tracker or journal.
See the [workflow index](src/codex/skills/work-governance/references/workflows.md).

OMP uses a separately configured Planner for substantial planning while keeping
native Plan available for explicit user/project selection. Planner, Plan and Slow
can use independent model/effort settings. Follow the
[manual OMP configuration guide](docs/guides/omp-planning.md); source changes do
not update personal rules, agents, configuration or live sessions.

Pi uses its own agent home (`~/.pi/agent` by default, overridable with
`PI_CODING_AGENT_DIR`) and the shared skills. Keep that home separate from
Codex, OMP, and AGY homes; `plan`, `rollback`, and `recover` refuse a home
recorded by another platform, including unattributable state without a usable
backup. It has no mandatory Plan mode or subagent system: verify an installed
extension before relying on its planning or dispatch behavior, otherwise keep
shared planning/progress in the project-local work record.

T3 Code is a control surface for these tools, not a sixth platform. In T3
threads, the optional `t3-code` skill supplies lightweight PAH governance
without duplicating T3's host mechanics or replacing per-provider adapters.
Verify discovery with the actual controller and provider home; if the skill
is unavailable, normal PAH routing still applies. See the
[T3 Code host guide](docs/guides/t3-code.md) for worktree and recovery checks
and version-sensitive details. `omp` remains standalone; no T3/ACP bridge is included.

## Storage and authority

- **Authority:** reuse the project's existing canonical instructions and spec home.
  Tool entrypoints are thin pointers where needed, not competing policy copies.
- **Scratch:** controllable temporary tickets, reports, screenshots, scripts,
  prototypes, build/test outputs, ad-hoc plans and shared planning/progress outside native plan mode use a
  unique work directory under the selected project-local `.tmp`, `tmp`, `.temp`,
  or `temp` convention. Native plan-mode artifacts follow each tool's native
  conventions and remain strictly read-only to other tools. Clean only owned
  disposable files. When useful, one shared `work.md` carries the plan, progress,
  evidence and next action for cross-tool pickup; retain it while work/pickup is pending.
- **Recovery:** `<current-checkout-root>/.agent-state/` is a dedicated ignored,
  untracked store, separate from scratch. Each worktree has its own root; modules
  share their checkout's root. Explicit handoffs live in `handoffs/<unique-work-id>.md`.
  Pending recovery/handoffs survive scratch cleanup; no hidden global fallback.
- **Caches:** project-memory indexes and discovery profiles retain global private
  defaults and contain pointers/profile metadata, not transcripts or document bodies.
  An explicit cache in another checkout's proven ignored/untracked scratch is
  permitted only outside the protected target checkout.

Setup inspects authority, verification, storage, and selected native capabilities
before proposing concrete changes. It is not required before ordinary development.
Five-tool setup coverage is a procedure, not a claim of five native installations:
Claude Code has no global installer here. Reuse verified native
providers; when discovery cannot be verified, report the gap and use explicitly
labeled read-by-path method consumption where file access exists. The Codex,
OMP, AGY, and Pi installers and adapters are provided.

## Requirements

- **Python 3.11+** for installers, helpers, and checks; standard library only.
- **Git** for repository-aware helpers and source validation.
- Installed Markdown guidance can still be read without Python; helpers report
  errors when they cannot run.

## Quick install

This source targets **`0.9.18`**, matching all four installer manifests. Verify
the upstream tag and commit when choosing a release. An upgrade without an
explicit version selects the latest stable upstream tag by Semantic Version;
the installer itself uses this checkout and does not fetch releases.

AI-assisted installation/upgrade in a consumer project also reconciles its
PAH-derived project rules and on-demand references, unless you request home-only
work. Preserve the invoking project before changing to this source checkout.
Follow the [project-aware upgrade procedure](src/codex/skills/work-governance/references/upgrade-selection.md);
an unchanged home plan does not prove that project rules are current.

Run from the selected source checkout. Inspect `plan`, then replace `PLAN_ID`
with its returned id for `apply`. The explicitly selected target home must
already exist as a normal directory. These examples are instructions, not
installation authorization.

### Codex

```sh
python3 scripts/install_codex.py plan --codex-home "$HOME/.codex" --show-diff
python3 scripts/install_codex.py apply --codex-home "$HOME/.codex" --expected-plan PLAN_ID
```

### OMP

```sh
python3 scripts/install_omp.py plan --omp-home "$HOME/.omp/agent"
python3 scripts/install_omp.py apply --omp-home "$HOME/.omp/agent" --expected-plan PLAN_ID
```

### AGY

```sh
python3 scripts/install_agy.py plan --agy-home "$HOME/.gemini/config"
python3 scripts/install_agy.py apply --agy-home "$HOME/.gemini/config" --expected-plan PLAN_ID
```

### Pi

Pi's agent home defaults to `~/.pi/agent`; `PI_CODING_AGENT_DIR` overrides it.
The installer does not read that variable; pass the effective directory
explicitly. Do not point Pi at a Codex, OMP, or AGY home: a home recorded by
another platform is rejected instead of replacing its managed block. `plan`,
`rollback`, and `recover` share that ownership check; when existing state cannot
be attributed and its backup is unavailable, they refuse rather than overwrite
the entrypoint.

```sh
PI_HOME="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}"
python3 scripts/install_pi.py plan --pi-home "$PI_HOME"
python3 scripts/install_pi.py apply --pi-home "$PI_HOME" --expected-plan PLAN_ID
```

`plan` and `apply` accept repeatable `--skip-skill NAME` or mutually exclusive
`--all-skills`. Omitted flags reuse saved exclusions. Without saved selection,
all four installers select all skills. Harness `matt-handoff` and `matt-implement`
remain distinct from native `/handoff` and bundled `/implement`; native providers
are not replaced. Explicit exclusions can select a verified alternative.
Use the same selection for plan and apply. Required reference owners cannot be
skipped. Previously managed exclusions are removals, not silent unmanagement.

Taking over unmanaged content requires `--adopt-existing`; planned removals
require `--allow-removals`. Managed local edits remain conflicts. Skipped unmanaged
providers are untouched. Installation never searches or migrates legacy recovery.
See the [installation and recovery guide](docs/guides/installation.md) for
selection persistence, schema-1 upgrade, PowerShell, rollback, and helper examples.

## Validate the source

Follow the [validation guide](docs/guides/validation.md) to reserve source-local
scratch and set process-local `TMPDIR`, `TEMP`, `TMP`, and
`PYTHONDONTWRITEBYTECODE=1` **before** running checks. No suite-created global
temporary fallback is allowed. The integrated commands are:

```sh
python3 -B scripts/verify_static.py
python3 -B scripts/sync_manifests.py --check
python3 -B -m unittest discover -s tests
python3 -B scripts/context_budget.py
python3 -B scripts/check_public.py
```

CI is configured for Linux/Windows and Python 3.11/3.13. A configured matrix is
not evidence that it ran for this candidate. Source checks do not prove ordinary
native discovery or method behavior; explicit-path smokes and native installations
must be reported separately. This page does not claim final check results.

## Documentation

- [Documentation index](docs/README.md): workflows, setup, guides, and decisions.
- [Cross-tool adapter contract](docs/contracts/cross-tool-adapter.md): behavior,
  authorization, instruction budgets, and acceptance requirements.
- [T3 Code host guide](docs/guides/t3-code.md): controller selection, provider
  quirks, T3 worktrees/recovery, remote/mobile pairing, ToS boundaries, and
  verification.
- [Project setup](src/codex/skills/project-adapter/references/setup.md) and
  [tool coverage](src/codex/skills/project-adapter/references/tool-coverage.md).
- [One-time project adoption](src/codex/skills/project-adapter/references/adoption.md):
  framework retirement when requested, not every setup or task.
- [Development scratch](src/codex/skills/work-governance/references/development-scratch.md),
  [private recovery](src/codex/skills/work-governance/references/private-state.md), and
  [repository-local worktrees](src/codex/skills/work-governance/references/repository-worktrees.md).

Personal configuration remains outside source management; source-local ignored
scratch is not durable authority. A plugin marketplace, automatic update service,
and multi-user configuration center are outside the design. Public publication
still requires a license and approved author identity; this checkout has no public
license yet. Third-party method notices do not license the whole repository.
