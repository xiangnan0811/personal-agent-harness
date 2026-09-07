---
name: project-adapter
description: "Automatically establish or refresh a bounded private project profile when entering an unfamiliar repository or when its authority, stack, or verification entrypoints are not yet known. Do not use when the relevant project context is already available."
---

# Project Adapter

Discover enough project context to begin useful work without initializing a
framework or writing into the repository. Successful discovery is silent.

## Use

1. Run the installed helper's `show` command for the current project.
2. When no adapter exists, or its audit reports stale pointers, run `discover`.
3. Use only the returned relative authority sources, stack signals, and command
   entrypoints. Read repository files through the current environment's normal
   file tools and obey nearer project instructions.
4. Continue with `$project-memory` only when a durable prior decision may affect
   the request.

The helper is:

```text
$CODEX_HOME/skills/project-adapter/scripts/project_adapter.py
```

Discovery is read-only with respect to the project. It may create or replace one
bounded record in the user's private state directory. It must not create an
`AGENTS.md`, framework directory, task, specification, journal, ignore rule, or
other project file.

## Adoption intake

When the request is to migrate an existing project workflow, use this skill for
the inspection phase only:

1. Discover the authority, repository topology, current workflow material,
   enabled platforms, inheritance boundaries, contracts, tests, and normal
   verification entrypoints. For each enabled platform, use a fresh native
   session or diagnostic to inspect the effective instruction, configuration,
   permission, and extension sources when the runtime exposes them.
2. Prepare a concise decision packet covering authority placement, required and
   optional platforms, compatibility retention, deletion scope, durable
   information, any effective source that contradicts the declared inheritance
   boundary, and any compatibility entrypoint that the runtime discovers even
   when inheritance is disabled.
3. Do not edit the project while any material choice is unresolved. Ask the
   user through the available decision-interview skill, or through ordinary
   user interaction when that skill is not installed.
4. Keep the inventory, decision packet, and adoption-only recovery state outside
   the project. Discard or complete them before returning to normal development.
5. After adoption, use the ordinary work route. Do not require this intake for
   routine feature work or platform upgrades.

A declaration or launcher flag is not proof that inheritance is disabled. When
native diagnostics expose effective source labels, compare them with the
declared boundary without opening private user files. Treat an unexpected
foreign-platform source as a failed isolation check, and obtain authorization
before changing project files or runtime-owned user configuration.

Separate discovered candidates from applied sources. A disabled or shadowed
candidate is evidence, not an isolation failure. If a compatibility-named
project entrypoint cannot be disabled, keep it as a minimal pointer to the
canonical authority and move platform-specific guidance to the platform's
native adapter location. Do not let the pointer copy policy or become a second
authority.

Use native loading evidence to identify project-scoped memory outside the
repository that may still impose the retired workflow. Within the authorized
inspection scope, read only the relevant index and linked entries; do not scan
unrelated user configuration or memory. Distinguish an automatically loaded
index from a body retrieved on demand, and current disk content from an older
session snapshot. Report conflicts with current project authority and obtain
authorization before changing user-owned memory. After an authorized repair,
verify the affected loading path in a fresh native session; a disk edit alone
does not prove that an existing session stopped using stale context. If native
loading evidence or inspection permission is unavailable, report that limit.

## Boundaries

Read [references/private-profile.md](references/private-profile.md) before
changing identity or storage behavior. A profile is a disposable local cache,
not project authority. Current instructions and current repository evidence
remain authoritative.

Do not infer product decisions, risk policy, credentials, or private environment
values during discovery. A generated command is only a candidate entrypoint;
verify it against the referenced project manifest before executing it.
