---
name: project-adapter
description: "Establish or refresh a bounded private project profile when entering an unfamiliar repository or when its authority, stack, or verification entrypoints are unknown. Skip when the relevant context is already available."
---

# Project Adapter

Discover enough project context to begin useful work without initializing a
framework or writing into the repository. Successful discovery is silent.

## Use

In strict zero-write or read-only-sandbox tasks, run every helper invocation
(`show`, `audit`, etc.) with `python3 -B` or `PYTHONDONTWRITEBYTECODE=1` so
helper imports write no `.pyc` bytecode, and skip `discover`.

1. Run the installed helper's `show` command for the current project.
2. When it returns `profile`, run the read-only `audit` before reusing the cache;
   `show` alone does not establish freshness. Reuse only a `valid` result.
3. For `no_adapter` or `stale`, run `discover` when private cache writes are
   allowed; in strict zero-write or read-only-sandbox tasks, skip `discover`
   and finish bounded discovery from current repository files. Report `issues`
   or command errors as invalid-cache evidence; do not overwrite a damaged cache
   or infer that the project has no authority. Continue bounded discovery from
   current repository files when possible. A `needs_link` result requires an
   explicit identity association; do not link automatically.
4. Use only the returned relative authority sources, stack signals, and command
   entrypoints. Read repository files through the current environment's normal
   file tools and obey nearer project instructions.
5. Continue with `project-memory` only when a durable prior decision may affect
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
