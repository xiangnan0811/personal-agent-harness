# One-Time Project Adoption

- Status: accepted
- Scope: migration of an existing project workflow into the personal harness

## Context

Experience across existing projects showed that a workflow migration has different risks
from ordinary feature work. The initial inventory can expose authority,
repository topology, platform coverage, inheritance, compatibility, and
deletion choices that belong to the project owner. A migration can also leave
temporary task instructions or reports that later interrupt normal development
or become public repository material.

## Decision

- The first migration session is read-only and establishes the evidence needed
  for the project adoption decision.
- Material choices are presented to the user before migration edits. A
  decision-interview skill is optional; ordinary user interaction is sufficient
  when it is unavailable.
- Each project declares its authority repository, code targets, required and
  optional platforms, and cross-platform inheritance boundary.
- Every required platform receives a fresh native acceptance run. Optional
  platform absence is reported as an evidence limit.
- Where the runtime exposes them, that run checks effective instruction,
  configuration, permission, and extension source labels. Declarations and
  launcher flags alone do not prove inheritance isolation.
- An unexpected foreign-platform source stops migration edits until the user
  authorizes the appropriate project or runtime-owned configuration change.
- Runtime diagnostics distinguish discovered candidates from applied sources.
  Disabled or shadowed candidates are recorded but do not fail isolation.
- A compatibility-named entrypoint that cannot be disabled remains only as a
  minimal pointer to the canonical authority. Platform-specific guidance stays
  in the platform's native adapter location.
- Migration-only inventories, decision packets, compatibility notes, recovery
  state, and reports stay outside the project or are discarded before normal
  development resumes.
- The completed project retains only durable contracts, lasting decisions, and
  platform adapters needed for ordinary development. Temporary compatibility
  adapters are removed after replacement checks pass.

## Consequences

Migration remains deliberate without adding a permanent project lifecycle.
Projects with different platform coverage can use the same harness contract,
and later development is not required to understand the migration process.
The harness must keep migration intake and post-adoption behavior in its
acceptance scenarios so future adapters do not regress into framework-driven
project workflows.
