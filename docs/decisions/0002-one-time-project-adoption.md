# One-Time Project Adoption

- Status: accepted; interview/adoption-artifact-location clauses partially superseded
- Scope: migration of an existing project workflow into the personal harness

## Current supersession

The [cross-tool contract](../contracts/cross-tool-adapter.md#8-one-time-project-adoption)
now keeps read-only inspection results in conversation; separately authorized
inventory, decision-packet and report materialization uses project-local scratch.
Dedicated project-local recovery/handoffs remain separate and may survive scratch
cleanup. This supersedes the outside-project/discard-before-resume clause below,
not the inspection, authorization or durable-authority boundaries. Ordinary
clarification handles missing material choices; a deep grill requires explicit
request, even when the skill is available. Already agreed choices need no second
approval. The historical clauses are retained for rationale.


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
- **Historical, clarified by current contract:** material choices are presented
  before migration edits; a decision-interview skill was optional and ordinary
  interaction sufficient when unavailable. Today ordinary clarification suffices
  regardless of skill availability; grilling is explicitly requested only.
- Each project declares its authority repository, code targets, required and
  optional platforms, and cross-platform inheritance boundary.
- Inspect and reuse the existing documentation/specification system. Root
  `spec/` may be reused when already established, but must not be selected by
  default without inspection; present concrete destinations and impacts, and resolve
  new layout or authority choices with the user before moving material. Recommend
  broader documentation repair as a separate post-migration task.
- Every required platform receives a fresh native acceptance run. Optional
  platform absence is reported as an evidence limit.
- Where the runtime exposes them, that run checks effective instruction,
  configuration, permission, and extension source labels. Declarations and
  launcher flags alone do not prove inheritance isolation.
- Tool differences, shared root `AGENTS.md` loading and historical preference
  conflicts are advisories by default. Evidence of violations of current applicable
  requirements fails the corresponding checks and blocks dependent work; effective
  loading evidence can suffice without harmful execution or renewed confirmation. Changes
  to user-owned configuration or memory still require authorization.
- Runtime diagnostics distinguish discovered candidates from applied sources.
  Disabled or shadowed candidates are recorded but do not fail isolation.
- Preserve a shared entrypoint when it is canonical project authority. A secondary
  compatibility entrypoint remains only a minimal pointer to that authority.
  Platform-specific guidance stays in the platform's native adapter location.
- Prefer native loading of existing authority. Create compatibility entrypoints
  only when needed by the actual runtime; adding one can suppress native fallback.
  Inspect existing entrypoints before adaptation or removal. Reuse normal loading
  acceptance without a universal tool version or an extra migration gate.
- **Historical, superseded for artifact placement/lifecycle:** migration-only
  inventories, decision packets, compatibility notes, recovery state and reports
  stayed outside the project or were discarded before normal development resumed.
- The completed project retains only durable contracts, lasting decisions, and
  platform adapters needed for ordinary development. Temporary compatibility
  adapters are removed after replacement checks pass.
- After automatic acceptance, recommend fresh-session manual acceptance and
  supply an ordinary read-only analysis prompt that asks the session to discover
  authority independently. Give expected paths and retired-workflow checks to the
  user separately for comparison after the response. Report automatic evidence, warnings
  and unverified limits separately; manual acceptance is mandatory only when
  explicitly required by the user.

## Consequences

Migration remains deliberate without adding a permanent project lifecycle.
Projects with different platform coverage can use the same harness contract,
and later development is not required to understand the migration process.
The harness must keep migration intake and post-adoption behavior in its
acceptance scenarios so future adapters do not regress into framework-driven
project workflows.
