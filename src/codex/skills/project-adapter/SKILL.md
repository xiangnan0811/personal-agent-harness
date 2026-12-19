---
name: project-adapter
description: "Establish or refresh a bounded private project profile when entering an unfamiliar repository or when its authority, stack, or verification entrypoints are unknown. Skip when the relevant context is already available."
---

# Project Adapter

Use when project authority, stack or verification entrypoints are unknown, or a
profile needs refresh. Skip when relevant context is already available. Discovery
is silent and never initializes a framework or writes project files.

Run `scripts/project_adapter.py` from the loaded skill root, not the project
cwd. In strict zero-write or read-only sandboxes, invoke every helper with
`python3 -B` or `PYTHONDONTWRITEBYTECODE=1` and skip `discover`.

1. Run `show` for the current project. If it returns `profile`, run `audit`;
   reuse only a `valid` result.
2. For `no_adapter` or `stale`, run `discover` only when private cache writes
   are allowed; otherwise inspect current repository files. Report `issues` or
   errors as invalid-cache evidence, do not overwrite a damaged cache or infer
   absent authority, and continue bounded repository discovery. `needs_link`
   requires explicit identity association; never link automatically.
3. Use returned relative authority sources, stack signals and command
   entrypoints; obey nearer project instructions. Verify candidate commands
   against the referenced manifest before running them. Consult `project-memory`
   only when a relevant durable decision may affect the request.

Discovery may create or replace one bounded private cache record. The cache is
not project authority. Do not infer product decisions, risk policy, credentials
or private environment values. For a requested workflow migration, read
[adoption](references/adoption.md) before inspection; unresolved material
migration choices block edits. For changes to identity or storage behavior, read
[private profile](references/private-profile.md).
