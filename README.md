# Personal Agent Harness

Personal, tool-neutral engineering workflow rules with small installers for
**OMP, Codex, Claude Code, AGY, and Pi**. Clear authorized work proceeds directly; explicit interviews,
specs, tickets, review, and recovery are used when useful, not as task prerequisites.

Answer known queries and continue already-routed work directly. For new edits,
load the applicable minimal governance and completion guidance before changing
files; direct specialists and assigned children follow their role instructions.
Reuse current authority and evidence. Continue authorized work through
necessary repairs, verification and applicable review without routine approval
pauses. Project and host requirements remain authoritative. Source changes do not
install guidance, change personal configuration, or authorize commits or release.

## What it provides

The shared workflow selectively integrates PAH, Matt Pocock Skills and pstack.
The [source and adaptation notes](src/codex/skills/work-governance/references/upstream-notices.md)
identify adopted revisions, methods and licenses. Five reference owners are required by
all installers; other entries can be omitted after explicit user selection or
verified native-equivalence selection. Availability in the catalog does not mean
that every skill is installed or loaded on every task.

Selected methods are shown below. See the [complete skill catalog](docs/skills.md).

| Skill | Purpose |
| --- | --- |
| `work-governance` (required) | Short routing, authorization, execution, and completion contracts. |
| `project-adapter` (required) | Discover existing authority, stack, and verification entrypoints. |
| `project-memory` (required) | Retrieve pointers to current contracts and lasting decisions. |
| `pah-review` (required) | Evidence-based, read-only review of the actual candidate. |
| `pre-commit-review` (required) | Assess the actual commit candidate and reuse valid evidence. |
| `grill-with-docs` | Explicit batch interview or design stress-test; never automatic clarification. |
| `bounded-subagent-orchestration` | Bounded read-only investigation when useful and allowed. |
| `t3-code` | Lightweight T3 Code host governance adapter; conditional use in T3 threads, complementing host mechanics. |
| `trellis-requirement-routing` | Compatibility routing for existing Trellis-managed projects only. |
| `setup-project` | Inspect, propose, and apply authorized project setup without duplicating authority. |
| `to-spec` | Turn agreed direction into a buildable behavioral specification. |
| `to-tickets` | Slice approved work into complete, verifiable dependency-linked units. |
| `pah-implement` | Execute an approved request, ticket, or whole specification through completion. |
| `pah-lead` | Coordinate independent sessions through one project's assignment, adapting to changes and verifying each outcome. |
| `pah-deliver` | Deliver finished work through `to-pr`, `to-merge` or `to-release` (default `to-release`); never deploys or cleans up. |
| `pah-cleanup` | Clean the site after finished work: delete useless branches, worktrees and intermediates by evidence, keep the valuable or unconfirmable. |
| `pah-docs` | Explicitly audit a reader's path to a working result, or write and reorganize documentation within the requested scope. |
| `pah-no-prose` | Explicitly audit agent instructions for duplication and propose evidence-based cuts. Read-only by default. |
| `pah-reframe` | Reframe a request with up to eight evidence-bound terms and a rewritten brief; read-only. |
| `pah-sharpen` | Deepen a request against real project constraints and rewrite it with evidence-bound methods; read-only. |
| `pah-handoff` | Explicit compact continuation in dedicated project recovery storage. |
| `retro` | Evidence-backed improvement proposals without automatic rule/config edits. |
| `diagnosing-bugs` | Discriminating probes and responsible-cause repair using supplied failures. |
| `tdd` | Public-behavior tests and useful vertical red/green cycles. |
| `codebase-design` | Deep interfaces, real callers, locality, and proportionate complexity. |
| `improve-codebase-architecture` | Read-only assessment of concrete architecture friction. |
| `prototype` | Disposable runnable experiment answering one stated design question. |

Runtime acceptance and formal checks use the project's verification surface.
Comparisons, iterative experiments and confirmed unattended work reuse execution
and existing task records. Upgrades from earlier catalogs can use the
[legacy entrypoint map](src/codex/skills/work-governance/references/matt-catalog.md).

The [skill catalog](docs/skills.md) lists which skills require explicit invocation
and which the model may select. Native invocation varies by host.
Ordinary necessary clarification stays conversational and does not invoke a deep
interview. Use planning or delegation when their benefit exceeds their coordination
cost, or when the current host requires them. Small work can remain in conversation;
a spec, handoff or dependency graph is available when useful. No mandatory tracker or journal.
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
- **Recovery:** `<current-checkout-root>/.tmp/handoffs/` is an ignored, untracked
  continuation store. Each worktree has its own root; modules share their checkout's
  root. Explicit handoffs are flat `<uuid>.md` files. Pending recovery and referenced
  scratch survive cleanup; no hidden global fallback. Read-only legacy-only access
  uses `.agent-state` with a warning; mixed JSON stores block reads until authorized
  pickup prepares migration. Migration preserves conflicts without overwriting them.
- **Caches:** project-memory indexes and discovery profiles retain global private
  defaults and contain pointers/profile metadata, not transcripts or document bodies.
  An explicit cache in another checkout's proven ignored/untracked scratch is
  permitted only outside the protected target checkout.

Setup inspects authority, verification, storage, and selected native capabilities
before proposing concrete changes. It is not required before ordinary development.
Verify discovery on the selected host in a fresh session. Where native discovery
cannot be verified, report the gap and label any read-by-path consumption.

## Requirements

- **Python 3.11+** for installers, helpers, and checks; standard library only.
- **Git** for repository-aware helpers and source validation.
- Installed Markdown guidance can still be read without Python; helpers report
  errors when they cannot run.

## Coordinate a batch of work

Ask “Use `pah-lead` to fix order search, investigate export latency and report
both results. Use at most two sessions. Local edits and checks only.” You can
also ask “lead” or “统筹” as a directive, accept a suggestion to lead, or select
the trusted Alma Lead role. Ordinary parallel work stays on the usual route;
mentions, questions and an old assignment do not start a lead run.

On a supported Alma host the request switches this conversation automatically.
The lead coordinates independent sessions and leaves execution to them. Ask to
return to ordinary mode at any time. If activation would change persistent
hooks without permission, PAH skips it and explains the limitation. Ordinary
work needs no Alma installation. In ordinary mode the agent continues what it
can with available tools. If a switch is uncertain it checks the current role
before dispatching or resuming direct work.

Add a related fix, pause an item or ask for progress while work continues. The
lead checks changes against current evidence and keeps each item's endpoint.
In this example it can fix search but only investigate export latency. Start a
separate assignment for another project. To switch leads, request a transfer,
then give the returned handoff to the new session and explicitly ask it to take
over. Native session controls vary. See [PAH Lead](src/codex/skills/pah-lead/SKILL.md).

## Quick install

This source targets **`0.16.1`**, matching the five installer manifests. Verify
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
python3 scripts/install_omp.py plan --omp-home "$HOME/.omp/agent" --show-diff
python3 scripts/install_omp.py apply --omp-home "$HOME/.omp/agent" --expected-plan PLAN_ID
```

### Claude Code

```sh
CLAUDE_PAH_HOME="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
python3 scripts/install_claude.py plan --claude-home "$CLAUDE_PAH_HOME" --show-diff
python3 scripts/install_claude.py apply --claude-home "$CLAUDE_PAH_HOME" --expected-plan PLAN_ID
```

### AGY

```sh
python3 scripts/install_agy.py plan --agy-home "$HOME/.gemini/config" --show-diff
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
python3 scripts/install_pi.py plan --pi-home "$PI_HOME" --show-diff
python3 scripts/install_pi.py apply --pi-home "$PI_HOME" --expected-plan PLAN_ID
```

`plan` and `apply` accept repeatable `--skip-skill NAME` or mutually exclusive
`--all-skills`. Omitted flags reuse saved exclusions. Without saved selection,
all five installers select all skills. Saved `matt-handoff` exclusions migrate to
`pah-handoff`, as with `pah-pr`; no old-name alias is installed. Harness `pah-handoff` and `pah-implement`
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

For release `.tar.gz`/`.zip` archive verification and isolated five-host
installer roundtrips (`scripts/verify_release.py`), see the
[release verification section](docs/guides/validation.md#release-archive-and-installer-roundtrip-checks).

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
and multi-user configuration center are outside the design.

## License

PAH is available under the [MIT License](LICENSE). Keep the applicable
[third-party notices and credits](src/codex/skills/work-governance/references/upstream-notices.md)
when redistributing the included materials.
