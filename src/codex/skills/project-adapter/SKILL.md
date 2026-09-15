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

Run `scripts/project_adapter.py` from this skill directory (the folder that
contains `SKILL.md`). Resolve that helper from the loaded skill root, never
from the project cwd. Shared identity code lives in the sibling
`work-governance/scripts/` directory delivered with this harness.

Discovery is read-only with respect to the project. It may create or replace one
bounded record in the user's private state directory. It must not create an
`AGENTS.md`, framework directory, task, specification, journal, ignore rule, or
other project file.

## Adoption intake

Only for a requested workflow migration, read [adoption](references/adoption.md)
before the inspection phase. Unresolved material migration choices block edits;
ordinary discovery, development and platform upgrades do not require this intake.

## Boundaries

Read [references/private-profile.md](references/private-profile.md) before
changing identity or storage behavior. A profile is a disposable local cache,
not project authority. Current instructions and current repository evidence
remain authoritative.

Do not infer product decisions, risk policy, credentials, or private environment
values during discovery. A generated command is only a candidate entrypoint;
verify it against the referenced project manifest before executing it.
