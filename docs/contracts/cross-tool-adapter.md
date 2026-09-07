# Cross-Tool Project Adapter Contract

- Status: accepted
- Scope: user-level harness guidance and project-local adapters

## Purpose

Keep one project behavior contract usable from several coding tools without
making one tool's runtime configuration the authority for another tool.

The project owns its rules, evidence requirements, verification gates, and
authorization boundaries. Each tool owns the way it discovers, schedules, and
constrains work. The harness defines the boundary between those two layers.

## Normative principles

### 1. One project authority

- A project has one canonical instruction surface.
- Other tool entrypoints are thin pointers or adapters to that authority.
- An adapter must not copy a second, divergent project policy.
- Project-local instructions remain nearer and stronger than generic harness
  guidance.

### 2. Shared behavior, local runtime

Shared contracts may define review behavior, evidence requirements, scope
limits, authorization, and completion criteria. They must not define a tool's
file-discovery syntax, shell name, permission grammar, sandbox setting, child
dispatch API, memory switch, or recovery storage format.

The same role name may exist on several platforms, but role discovery,
scheduling, permissions, isolation, and recovery remain platform-local.

### 3. Native capabilities first

An adapter uses the platform's native file-inspection, search, shell, and
review facilities. A capability supplied by one platform is not a prerequisite
for another platform. A missing optional capability is reported as an evidence
limit, not silently emulated with an unrelated tool.

### 4. Native child-agent dispatch

Child agents are dispatched only through the current platform's supported
mechanism. A shared role contract may require bounded scope, no recursion, no
child writes, and parent-owned decisions, but it must not prescribe how a
platform creates or waits for a child.

### 5. Read-only specialist proof

A read-only specialist review records, when the platform exposes them:

1. the selected role and its profile identity;
2. the supplied scope and evidence paths;
3. the tools actually used;
4. writes, Git, network, and child-agent activity observed or prohibited;
5. the worktree or relevant state before and after the review;
6. unavailable evidence and environment warnings.

The specialist does not choose product intent, edit the workspace, change task
state, or claim target-environment success from local evidence alone.

Report prompt-only constraints, tool restrictions, and execution-enforced
read-only permissions separately. An unchanged workspace proves observed
behavior, not an inability to write. Use runtime records rather than role names
or agent self-reports to establish tools used and context inheritance; mark
unavailable evidence as unverified. Do not require a new permission mechanism
merely to strengthen the label attached to an otherwise valid bounded review.

### 6. Cross-tool acceptance sequence

For each supported platform, validate this sequence with its native runtime:

1. **Entry point** — the platform loads the canonical project authority.
2. **Capability discovery** — shared behavior contracts and local roles are
   discoverable without importing another platform's configuration.
3. **Role selection** — the requested role is selected with a platform-local
   identity.
4. **Bounded execution** — the role follows the supplied scope and remains
   read-only when the scenario requires it.
5. **State comparison** — the parent compares relevant state before and after.
6. **Evidence report** — the result separates findings, verification, limits,
   and environment warnings.

Passing one platform does not prove another platform's runtime behavior. Each
adapter needs its own native acceptance run.

A restricted probe that disables normally enabled memory, hooks, or extensions
proves only that probe's configuration, not ordinary fresh-session acceptance.
Record such deviations and the remaining required checks. After a repair,
repeat the affected checks and retain still-valid evidence for unaffected ones;
do not claim completion while a required check remains unverified.

For command-based verification, record the interpreter or runtime version, exact
command, working directory, and necessary non-secret environment settings.
Inspect side effects before execution. When isolation changes those conditions,
verify equivalence instead of assuming it. Reproduce a reported failure under
the documented conditions, safely or in an authorized disposable copy, before
blaming the documented command. If this is unavailable, report the changed
conditions and the unresolved cause rather than inventing a diagnosis.

### 7. Upgrade policy

Tool upgrades trigger revalidation of the affected adapter when they can change
instruction loading, native tools, permissions, child dispatch, memory, model
selection, or state reporting. Routine upgrades of a workflow framework are
not required when the project contract and native acceptance remain valid.

An upstream framework may be evaluated as a source of ideas or a compatibility
layer, but it is not the authority for the project's durable contracts.

### 8. One-time project adoption

Project adoption or migration is a separate, one-time activity. It is not the
normal development workflow and must not leave a migration lifecycle in the
project after adoption is complete.

The first session for an adoption request is inspection-only. Before any
project edit, it records enough evidence to establish:

- the canonical authority and repository topology;
- current framework or workflow material and its replacement candidates;
- enabled, required, and optional coding platforms;
- platform-specific adapters and cross-platform inheritance boundaries;
- current contracts, tests, build entrypoints, and relevant Git state.

After that inspection, unresolved material choices must be presented to the
user before migration edits begin. This includes authority placement, which
platforms are enabled, compatibility retention, deletion scope, and what
information is durable. A decision-interview skill is useful but optional; a
platform may ask the same questions through its ordinary user interaction when
the skill is unavailable.

The migration session must not create or modify project files while those
choices remain unresolved. Its inventory, decision packet, temporary prompts,
and migration-only recovery state stay outside the project or are discarded
before normal development resumes.

Repository cleanup alone does not establish that the old workflow is inactive.
Use native loading evidence to identify relevant project-scoped memory outside
the repository. Within authorized inspection scope, inspect only the relevant
index and linked entries, not unrelated user configuration or memory. Separate
an automatically loaded index, a body retrieved on demand, current disk content,
and an older session snapshot. Report any policy conflicting with current
project authority; changing user-owned memory requires authorization. Verify an
authorized repair through the affected loading path in a fresh native session.
Unavailable loading evidence or inspection permission remains an explicit limit.

The completed project retains only durable contracts, lasting decision records,
and platform adapters needed for ordinary development. Migration checklists,
task lifecycle instructions, temporary compatibility notes, and migration
reports do not become normal project workflow. An existing framework adapter
may remain only as an explicitly temporary bridge until its project has passed
the replacement checks, then it is removed.

### 9. Project topology and platform availability

An adapter declaration distinguishes the repository that owns the project
authority from repositories that are only code targets. It also declares which
platforms are required for acceptance and which are optional. An unavailable
optional platform is an explicit evidence limit, not a failure of the project
contract. A required platform must complete its native acceptance run.

Cross-platform inheritance is declared as a boundary, not as shared project
configuration. When a platform can inherit another tool's settings, the
project records whether that inheritance is disabled, where the runtime switch
is maintained, and whether a platform-local launcher reinforces it. User-level
settings are not copied into the project.

A declaration, environment flag, or launcher argument is not sufficient
acceptance evidence. In a fresh native session, each enabled platform inspects
the effective instruction, configuration, permission, and extension source
labels that its runtime exposes. This check does not require opening private
user files. If a foreign platform source remains active despite a disabled
inheritance declaration, isolation has not passed. The adapter reports the
conflict and obtains authorization before changing project files or
runtime-owned user configuration.

Diagnostics must distinguish a source that the runtime merely discovers from
one that it applies. A disabled, shadowed, or otherwise inactive candidate is
reported as diagnostic evidence, but it does not fail isolation. Acceptance is
based on the effective source set and the resulting behavior.

Some runtimes always discover a compatibility-named project entrypoint. When
that discovery cannot be disabled, keep the compatibility file as a minimal
pointer to the canonical project authority and place platform-specific guidance
in the platform's native adapter location. The pointer must not copy policy or
become a second authority. An unavoidable scan of a foreign extension directory
is handled the same way: report it separately, then verify that the selected
extension and active configuration come from the declared native sources.

## Adapter declaration

Every platform adapter should document these fields without copying another
platform's syntax:

| Field | Required statement |
| --- | --- |
| `entrypoint` | Canonical project instruction loaded first |
| `file_inspection` | Native read, search, and discovery capabilities |
| `shell_permissions` | Native shell and permission boundary |
| `child_dispatch` | Native role selection, execution, and wait behavior |
| `memory` | Whether memory is enabled and where its authority lives |
| `read_only_proof` | Constraint mechanism, observed behavior, state comparison, and unverified enforcement limits |
| `state_comparison` | Before/after state checked by the parent |
| `limits` | Missing capabilities, warnings, and unavailable environments |

Project adoption should additionally declare:

| Field | Required statement |
| --- | --- |
| `authority_root` | Repository or directory that owns the canonical project authority |
| `code_targets` | Other repositories or directories edited as part of the project |
| `required_platforms` | Platforms that must pass native acceptance |
| `optional_platforms` | Platforms enabled when available but not required everywhere |
| `inheritance_policy` | Declared inheritance state, runtime owner, fresh native evidence of effective loaded sources, and separately reported inactive candidates |
| `migration_lifecycle` | Inspection gate, user decision gate, replacement checks, and removal point |

## Explicit non-goals

This contract does not:

- install or configure a coding tool;
- standardize platform-specific permission or sandbox syntax;
- require one platform's file-inspection service on another platform;
- copy project-specific business rules into the user-level harness;
- preserve routine transcripts, task chronology, or runtime logs;
- make a workflow framework a required runtime dependency;
- turn a one-time migration checklist or temporary decision packet into normal
  project workflow;
- make an optional platform a universal project prerequisite.

The corresponding machine-readable acceptance cases live in
[`harness/cross-tool-acceptance.json`](../../harness/cross-tool-acceptance.json).
