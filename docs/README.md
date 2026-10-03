# Documentation

Start with the [root README](../README.md) for purpose, supported installers,
requirements, and quick installation.

## Guides

- [Installation and recovery](guides/installation.md): platform homes,
  PowerShell commands, upgrades, rollback, backup protection, and moved projects.
- [Source validation and native acceptance](guides/validation.md): local and CI
  checks, instruction budgets, platform evidence, and public-source preflight.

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

## Installed skill references

These are canonical shared sources used by all three installer manifests.
Installed references resolve from the loaded skill directory.

- [Completion](../src/codex/skills/work-governance/references/completion.md):
  specification synchronization and observable verification.
- [Private work state](../src/codex/skills/work-governance/references/private-state.md),
  [project profiles](../src/codex/skills/project-adapter/references/private-profile.md),
  and [memory retrieval](../src/codex/skills/project-memory/references/retrieval-policy.md).
- [Upgrade selection](../src/codex/skills/work-governance/references/upgrade-selection.md)
  and [platform adapters](../src/codex/skills/work-governance/references/platform-adapters.md).
- [Project adoption](../src/codex/skills/project-adapter/references/adoption.md),
  [repository-local worktrees](../src/codex/skills/work-governance/references/repository-worktrees.md),
  and [development scratch](../src/codex/skills/work-governance/references/development-scratch.md).
