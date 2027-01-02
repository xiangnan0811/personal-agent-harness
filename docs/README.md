# Documentation

Start with the [root README](../README.md) for purpose, supported installers,
requirements, and quick installation.

## Guides

- [Installation and recovery](guides/installation.md): platform homes, optional
  skill selection, PowerShell, schema upgrades, rollback, and project-aware helpers.
- [Source validation and native acceptance](guides/validation.md): local and CI
  checks, release archive and five-host installer roundtrip verification,
  instruction budgets, source versus native A/B evidence, and public-source preflight.
- [OMP planning configuration](guides/omp-planning.md): manual Planner model/agent
  setup and reconciliation of personal rules, with native Plan retained.
- [T3 Code host](guides/t3-code.md): T3 as a control surface, thin-skill governance
  split, provider quirks, worktree/remote/ToS boundaries, and verification.

## Engineering workflow and project setup

- [Workflow index](../src/codex/skills/work-governance/references/workflows.md):
  proportionate in-conversation work, specs, tickets, implementation, and recovery.
- [Execution contract](../src/codex/skills/work-governance/references/execution.md):
  carry agreed direction and shared planning/progress across tools without routine reapproval.
- [Explicit grill](../src/codex/skills/grill-with-docs/SKILL.md):
  fact-first batch interview or stress-test only when requested.
- [Project setup](../src/codex/skills/setup-project/SKILL.md) and
  [setup procedure](../src/codex/skills/project-adapter/references/setup.md):
  reuse one authority and apply only authorized pointers and exclusions.
- [Tool coverage](../src/codex/skills/project-adapter/references/tool-coverage.md):
  OMP, Codex, Claude Code, AGY, Pi, and T3 Code host discovery/equivalence
  evidence for native discovery and explicitly labeled manual consumption.
- [Specification](../src/codex/skills/work-governance/references/specification.md),
  [ticket slicing](../src/codex/skills/work-governance/references/ticket-slicing.md),
  [handoff](../src/codex/skills/work-governance/references/handoff.md), and
  [retrospective](../src/codex/skills/work-governance/references/retrospective.md)
  methods share existing authority rather than creating a second specification
  or changelog system.

The [complete shared catalog](skills.md) includes optional explicit
commands and model-eligible methods. Scratch is disposable project-local process
output; `.tmp/handoffs/` holds protected project-local continuation; memory/profile
caches retain global defaults. See installation for selection and storage details.

The [upstream notices](../src/codex/skills/work-governance/references/upstream-notices.md)
record adopted Matt and pstack methods. The
[legacy entrypoint map](../src/codex/skills/work-governance/references/matt-catalog.md)
guides updates to active project references.

## Shared contract and acceptance cases

The [cross-tool adapter contract](contracts/cross-tool-adapter.md) owns the shared
behavior and authorization boundaries. Its acceptance descriptions
are in [cross-tool acceptance](../harness/cross-tool-acceptance.json); helper and
installer scenarios are in [live scenarios](../harness/live-scenarios.json).
These descriptions are not evidence that native platform acceptance has run.

## Lasting decisions

- [Private user harness](decisions/0001-private-user-harness.md): source/runtime
  separation, private state, and design boundaries.
- [One-time project adoption](decisions/0002-one-time-project-adoption.md):
  migration choices, authority reuse, and post-adoption development.
- [Implementation basis](decisions/0003-implementation-basis.md): identity,
  recovery, compatibility, and on-demand procedures accepted for the 0.9.0 source.
- [Selective upstream adoption and skill ownership](decisions/0004-selective-skill-ownership.md):
  Matt and pstack adaptations, consolidated entrypoints, and migration.
- [Installer unification plan and 0.11.5–0.11.6 boundaries](decisions/0005-installer-unification-and-workflow-boundaries.md):
  deferred sibling-installer wrapper unification, interrupted-rollback direction,
  and preserved platform/recovery boundaries.
- [Explicit-only delivery and cleanup methods](decisions/0006-explicit-delivery-and-cleanup-methods.md):
  `pah-deliver` and `pah-cleanup` as explicit-only entries for 0.11.9.
- [Delivery chain ends at release](decisions/0007-delivery-chain-ends-at-release.md):
  delivery runs through merge and release, never deploy or cleanup.
- [Cleanup judges value](decisions/0008-cleanup-judges-value.md): cleanup
  removes the site of finished work instead of defaulting to inventory.
- [Resumable delivery and public read-only checks](decisions/0009-resumable-delivery-and-public-read-only-checks.md):
  resume from a verified stage, prove squash merges by PR, run public read-only
  checks without asking.
- [Proportionate safeguards](decisions/0010-proportionate-safeguards.md):
  safeguards sized to the audience with a real trigger; added operator steps are
  the user's decision.
- [Request framing methods](decisions/0011-request-framing.md): explicit-only,
  read-only `pah-reframe` and `pah-sharpen`.
- [Paseo host assessment](decisions/0012-paseo-host-assessment.md): Paseo is a
  host, not a platform; project authority outranks host and plugin prompts.

## Release notes

- [0.16.1](releases/0.16.1.md) — Taking over as lead enters native Lead, with a lighter pre-start check and fresh workers for new scopes.
- [0.16.0](releases/0.16.0.md) — Enter native Alma Lead from a conversation and keep ordinary work available without Alma.
- [0.15.1](releases/0.15.1.md) — Shorter guidance across five hosts and clearer handoff and request-framing rules.
- [0.15.0](releases/0.15.0.md) — Audit documentation and agent instructions on request, and compare changes with controlled trials.
- [0.14.0](releases/0.14.0.md) — Coordinate independent sessions for one project with `pah-lead`.
- [0.13.1](releases/0.13.1.md) — Safer recovery after interrupted migration, file-level Git checks and cancellation handling.
- [0.13.0](releases/0.13.0.md) — Independent handoff snapshots, checkout recovery migration and scoped cleanup.
- [0.12.4](releases/0.12.4.md) — Fewer routine questions and clearer permission choices in OMP.
- [0.12.3](releases/0.12.3.md) — Progress updates, task recovery and temporary storage during long runs.
- [0.12.2](releases/0.12.2.md) — Self-contained questions, practical tradeoffs and clearer consent in OMP.
- [0.12.1](releases/0.12.1.md) — Lighter OMP delegation, clearer cleanup decisions and less repeated commit review.
- [0.12.0](releases/0.12.0.md) — Direct routing, lighter methods, practical planning and delegation, and candidate-bound evidence reuse.
- [0.11.17](releases/0.11.17.md) — Paseo host boundaries in the on-demand platform adapter notes, decision record 0012, and a complete decision index.
- [0.11.16](releases/0.11.16.md) — OMP-specific coordination, evidence reuse, native edit and context guidance, and accurate installer previews.
- [0.11.15](releases/0.11.15.md) — Optional explicit-only `pah-reframe` and `pah-sharpen` request-framing methods; read-only, evidence-bound and stopped before implementation.
- [0.11.14](releases/0.11.14.md) — Safeguards are sized to the project's audience and need a real trigger, added operator steps are the user's decision, and review findings bind only through a reachable trigger.
- [0.11.13](releases/0.11.13.md) — `pah-deliver` resumes from a verified stage, `pah-cleanup` proves squash merges by the merged PR, and public read-only checks no longer need a question.
- [0.11.12](releases/0.11.12.md) — `pah-cleanup` now judges value and cleans the site of finished work instead of defaulting to inventory.
- [0.11.11](releases/0.11.11.md) — `pah-deliver` now delivers through merge and release (default `to-release`), never deploying or cleaning up.
- [0.11.10](releases/0.11.10.md) — Tighter `pah-deliver` and `pah-cleanup` boundaries, and decision record 0006.
- [0.11.9](releases/0.11.9.md) — Explicit-only delivery and cleanup methods, and clearer authority, self-review and status reporting.
- [0.11.8](releases/0.11.8.md) — Documentation synchronization and runtime skill/entrypoint guardrail fixes.
- [0.11.7](releases/0.11.7.md) — Reusable release verification script and 0.11.5–0.11.6 decision record.
- [0.11.6](releases/0.11.6.md) — Approval for live external calls and new dependency declarations.
- [0.11.5](releases/0.11.5.md) — Plain-language explicit workflows, leaner routing and handoffs, safer installers.
- [0.11.4](releases/0.11.4.md) — OMP implementation guidance and safer shared handoffs.
- [0.11.3](releases/0.11.3.md) — Antigravity App and CLI workflow adaptation.
- [0.11.2](releases/0.11.2.md) — Claude startup governance and accurate install previews.
- [0.11.1](releases/0.11.1.md) — Review and PR skill renames, host invocation and installer fixes.
- [0.11.0](releases/0.11.0.md) — Skill consolidation and upgrade instructions.
- [0.10.0](https://github.com/xiangnan0811/personal-agent-harness/releases/tag/0.10.0) —
  Selective fusion and Claude Code installer.

## Installed skill references

These are canonical shared sources used by all five installer manifests.
Installed references resolve from the loaded skill directory.

- [Completion](../src/codex/skills/work-governance/references/completion.md):
  specification synchronization and observable verification.
- [Private work state](../src/codex/skills/work-governance/references/private-state.md),
  [project profiles](../src/codex/skills/project-adapter/references/private-profile.md),
  and [memory retrieval](../src/codex/skills/project-memory/references/retrieval-policy.md).
- [Installation/upgrade](../src/codex/skills/work-governance/references/upgrade-selection.md)
  and [project reconciliation](../src/codex/skills/work-governance/references/project-upgrade.md):
  selected source, referenced project rules, preserved decisions and separate verification.
- [Platform adapters](../src/codex/skills/work-governance/references/platform-adapters.md).
- [Project adoption](../src/codex/skills/project-adapter/references/adoption.md),
  [repository-local worktrees](../src/codex/skills/work-governance/references/repository-worktrees.md),
  and [development scratch](../src/codex/skills/work-governance/references/development-scratch.md).
