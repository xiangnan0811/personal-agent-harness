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

### Bounded instruction loading

Platform entrypoints contain triggers and minimal authorization boundaries.
For implementation, including small changes, load work-governance before editing
unless already routed earlier in the session. A clear request or supplied project
authority alone does not establish a prior route. New non-trivial investigations
also use the router; direct specialists and assigned child roles do not.
Reuse current authority already available in context rather than repeating
discovery or memory retrieval. Re-read when unavailable, stale, conflicting,
or outside the established scope.

The installed work-governance `references/completion.md` owns engineering judgment,
specification and observable-verification procedures. Implementers read it before
editing; review and commit skills read it when those requirements are not
already available as current reference text; project specs alone do not replace
that text. Specialist skills keep their own role boundaries and do not
depend on the router. Recovery, upgrades, worktrees, platform diagnostics and
project-adoption and development-scratch details load only for their operations. Local reference paths
must remain valid in every installed adapter without the source repository.

Keep work-governance at most 450 whitespace-delimited words and each platform's
combined always-on blocks at most 250, including titles and metadata. Measure
the complete known-project implementation path, including extracted completion
rules: at most 875 words on each platform. This is an absolute design budget,
not a measured historical reduction; the earlier percentage target had no
preserved source baseline and is withdrawn. These are source budgets, not native
token guarantees. Report catalog
metadata separately; the installed skill catalog of names and descriptions is
itself an always-on surface and stays at most 250 words in total. Project
documents, tool outputs and repeated reads are not
covered. Native acceptance must record actual loaded files and extra reads,
verify retained behaviors, and disclose unavailable platforms. Static assertions
and simulated agents do not establish installed fresh-session compliance.

Rule ownership: work-governance owns routing; completion owns engineering judgment,
specification and observable verification; independent-review owns read-only scope and repair
review; pre-commit-review owns candidate identity, evidence reuse and authorized
repair; project-memory owns retrieval; project-adapter owns discovery and its
on-demand adoption procedure. Decision-document thresholds stay with
grill-with-docs. Short role safeguards may repeat; do not duplicate complete
procedures or introduce a mandatory shared megafile.

Verification claims must correspond to observed command results or explicitly
supplied candidate-bound evidence. An inferred failure is not an executed test.
Read-only commit assessments compare index entries with the evidence tree using
read-only Git commands, not write-tree or temporary index construction.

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

Codex, Grok Build and Claude Code retain their native review workflows.
Tool-specific review orchestration belongs only in that tool's native
entrypoint, never in generic skills or shared project instructions.
Shared contracts retain project quality, evidence and authorization requirements.

Claude Code uses the same general engineering rules and acceptance criteria.
This repository has no Claude installer; source changes do not automatically
reach its existing sessions. Delivery and effective loading require separately
authorized adaptation and native acceptance.

Changes to the harness source authorize only that source checkout. The user
decides adoption and upgrade timing for each consumer project and platform.
Installation, upgrades and edits in consumer repositories require separate
explicit authorization for those targets; discovering a consumer is not
authorization to change it.

### Repository-local worktrees

Worktree use is optional. Project prohibitions and explicit user path choices
take precedence. When needed for authorized work, new worktrees belong under
the owning primary checkout's `.worktrees/<safe-name>`, not a global shared
root or another linked worktree. Identify the primary checkout from Git's
registered worktrees before resolving the absolute target. An ambiguous or
unavailable primary checkout must be resolved before creation.

Use a filesystem-safe single directory component, reject traversal and
symlink/junction escapes, and refuse occupied paths or branch conflicts.
Ensure `/.worktrees/` is ignored before creation; changing ignore configuration
requires appropriate scope and branch authorization. Create with an explicit
absolute path and intended base revision. Verify Git registration, branch and
actual execution directory before editing or testing. Missing local setup is
not permission to copy secrets or install dependencies.

The IDE must open or include the actual worktree directory; worktree edits do
not become primary-checkout changes. Each platform adapter must use a supported
explicit-directory workflow. A platform's global worktree setting is not a
per-repository substitute. If the native task mechanism cannot select that
directory, report the limit rather than silently using a different location
or claiming that a shell directory change relocated the task. Task creation
retains user authorization. Existing worktrees are not moved, deleted, or
migrated implicitly. This contract does not change runtime settings.

### Project-local development scratch

All platform entrypoints trigger the installed work-governance
`references/development-scratch.md` before creating or cleaning development
scratch, including direct specialist work. The reference owns the operational
placement, exclusion, exception and cleanup procedure; load it only for those
operations. Read-only scope and nearer project rules remain controlling.

Agent-generated temporary scripts, logs, downloads, screenshots, disposable
fixtures, path/PID handoff notes, command continuation files and verification
outputs use one suitable project-root `tmp`, `.tmp`,
`temp` or `.temp` base. Reuse the project convention; otherwise prefer `.tmp`
among suitable existing bases, then `tmp`, `.temp`, `temp`; default to `.tmp`
when none is suitable. Each current worktree uses its own root. Work uses unique
`<base>/agent/<unique-work-id>/` subdirectories reserved exclusively before any
file write, with precise Git ignores and
applicable build, packaging and backup exclusions. A mixed base is not entirely
disposable. Tracked files and symlink/junction escapes are protected.

Use controllable output paths and process-local temporary directory settings;
do not silently fall back outside the project or replace an inaccessible root
with a module-local base. General write permission does not authorize a different
scratch location; an alternative requires explicit location authorization.
Capacity, access and runtime
boundaries remain real constraints. Same-filesystem atomic intermediates and
unconfigurable tool internals have documented exceptions. Native caches, private
recovery state, indexes and profiles retain their existing contracts; adoption
inspection does not gain project-write permission.

Successful work cleans scratch that is no longer needed or in use. Failure,
interruption and pending handoff retain necessary evidence with paths, purposes
and sizes; clean after resolution or handoff when no longer needed. The user may
clean manually, and authorized tools may clean across tool ownership after
confirming no remaining need or active usage. Uncertain artifacts are retained
and reported. No age-based automatic deletion, background cleaner or task ledger
is introduced. Existing scattered files are not implicitly migrated or deleted.

These are instruction-level constraints, not filesystem interception. Installed
reference delivery and static checks do not prove native compliance; the
cross-tool acceptance scenarios exercise placement, concurrency, lifecycle and
exceptions in authorized disposable projects.

### Complete implementation and proportionate safeguards

All managed entrypoints carry the same short principle: deliver the minimal
complete implementation under current contracts; new mechanisms need a current
purpose. The [completion reference](../../src/codex/skills/work-governance/references/completion.md#engineering-judgment)
is the single maintained engineering procedure for implementation, review and
commit. It covers guarantee provenance, direct solutions, necessary protections,
error responsibilities, impact and cost judgment, and stopping after sufficient
verification. Apply it during ordinary work without extra reports, scoring,
approval gates or proof artifacts. Complete affected responsibilities and retain
existing protection obligations; diff size alone is not an acceptance criterion.

The paired acceptance cases cover internal guarantees versus external validation,
defaults and degradation, compatibility, retries and races, hashes and artifacts,
review advice, implementation scope, and verification stopping. They distinguish
unneeded mechanisms from current obligations using small anonymous materials.
Static delivery checks establish rule and case coverage, not improved model behavior.

### Specification synchronization

Removing a workflow framework does not remove the completion requirement to
keep code, specifications, and regression evidence consistent. Each platform
must apply this gate through its own instruction mechanism:

1. Before authorized implementation, identify the existing authoritative spec.
   A contract, configuration catalog, or operational guide can already be the
   spec; do not create a duplicate document or task history.
2. When external behavior, defaults, configuration combinations, cross-module
   effects, API/data contracts, or failure/recovery semantics change, synchronize
   that spec and focused regression evidence. Current contracts record those
   behavior commitments even when details can also be recovered from code.
   "Recoverable from code" filters incidental implementation details and
   decision rationale, not the commitments. Include precedence, exceptions,
   and affected consumers. Correcting documentation of existing behavior must
   be grounded in code and tests, not a rewrite of behavior to fit stale prose.
3. At completion, name the updated spec and checks, or give an evidence-based
   no-change reason for behavior-preserving or editorial work. Missing or
   contradictory required specs/tests prevent completion. Required changes
   outside authorized scope are reported as remaining work, not silently made.
4. Reviews enforce the same rule without writing. Name-inventory tests and a
   changed Markdown file do not prove semantic agreement. Static harness checks
   prove rule presence, not native platform compliance; required native checks
   are reported separately.

This is a completion gate, not a mandatory task directory, plan, journal,
archive, or additional installation. Nearer project authority and explicit
read-only or limited scope remain controlling.

### Commit readiness and evidence reuse

On a commit request or before an authorized commit, invoke the available
pre-commit review capability. If unavailable, apply equivalent project rules
without silently installing a skill or skipping the gate. Check the actual
candidate, not an assumed whole working tree: base revision, selected paths,
staged content, and required unstaged/untracked material. Protect unrelated
edits, temporary artifacts, and secrets.

Check specification synchronization, proportional code review, required tests
and builds, and applicable acceptance. Distinguish commit requirements from
release requirements. Keep a compact scope/content identity and check evidence
in the conversation or existing private state, not a repository receipt.

If the immediately preceding turn completed review, repair, and post-repair
verification, and those results cover the unchanged candidate with no blockers,
only check scope identity and evidence coverage; do not repeat full review or
tests. Partial staging, subsequent changes, changed verification conditions,
or missing scope identity invalidate affected evidence. Retain unaffected
results and perform only missing or invalidated checks. Prior instruction
wording or an unsupported completion claim is not sufficient evidence.

A commit request includes necessary in-scope repairs by the main agent.
Preserve earlier repair authorization across follow-up commit requests.
The main agent confirms reported problems before choosing repairs; suggestions
are not execution orders. Prefer the responsible source or fewer mechanisms.
Confirmed review, test, formatting, lint, and hook failures require repair,
affected revalidation, and continuation, not routine approval questions.
Never ignore failures, bypass hooks, or weaken tests to obtain a pass.
Read-only reviewers return findings to the main agent without writing; their
restriction must not stop the authorized repair workflow.
Explicit no-modification instructions, unrelated edits, and independently
restricted destructive, dependency, database/schema, permission, deployment,
and remote operations remain outside implied repair authorization.

Unresolved required checks block committing after in-scope repair attempts;
not-applicable checks need a reason. A gate cannot silently waive requirements
or initiate independently unauthorized operations. Recheck the final index
before the caller executes an authorized commit. READY is not authorization.
Instruction-level gates are not claimed as Git hook or CI enforcement.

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
When implementation delegation is explicitly authorized, pass applicable
constraints and acceptance conditions; children do not restart full governance.

### Project-memory retrieval before non-trivial decisions

Before non-trivial implementation, diagnosis, or release work, retrieve the
few relevant current project contracts and decision records before narrowing the
scope or asking the user about a choice. This includes fixed dependency or
runtime versions, compatibility constraints, and accepted behavior. Historical
summaries are leads only. When the current authority already settles a choice,
do not ask the user to repeat it; conflicts are investigated and reported.

### Comprehensive independent review

Follow the current tool's native review workflow and current project requirements.
Use an independent read-only review when explicitly requested or required by the
project. A comprehensive review starts from the
complete relevant change, not only the reported symptom: inventory sibling
behaviors and variants, shared callers, query or workflow modes, persistence,
exports, retries, batch paths, contracts, tests, configuration, and operational
evidence. The reviewer records coverage and evidence limits before concluding;
missing coverage or target-environment evidence remains a blocker or explicit
limit. The reviewer does not write or delegate the review.
Review checks duplicate guarantees, silent correction, speculative compatibility,
unnecessary state and abstraction. Findings explain current triggers, actual
impact and responsibility. Uncertain hypotheses and optional hardening remain
clearly labeled and do not become blocking defects merely through review.
Repair review reuses valid coverage; reopen investigation for new evidence,
candidate or condition changes, or an explicit expanded request. After current
requirements and necessary checks pass without material unresolved issues, stop.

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

A requested harness upgrade defaults to the latest stable upstream release by
Semantic Version order (optional `v` prefix, excluding prereleases), unless the
user specifies a version. Verify upstream tags and the selected commit; a stale
checkout or untagged main is not proof of latest. If verification is unavailable
or no stable release exists, report unresolved selection. Do not downgrade
implicitly. Project instructions retain the selection policy rather than a
fixed version. Record tag, commit, and manifest version in execution evidence;
report mismatches without rewriting the upstream release. Preserve local edits,
inspect the installation plan, retain rollback, and verify both installed
content and project adaptation. Explicitly authorized local source changes may
be applied as a disclosed overlay on the released baseline. This is agent
guidance, not an automatic updater or installer version-selection option.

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

Inspect the existing documentation and specification system: actual `docs/`,
`documents/` or custom directories, indexes, authority links and documentation
checks. Reuse suitable existing locations, including an existing root `spec/`.
Do not default to root `spec/` without project inspection. Present a concrete source-to-destination proposal
and link/check impacts before relocation; obtain the user's choice for new
layout or authority changes, reusing prior approval when already settled. If no
system exists, recommend and confirm a minimal home. Suggest broader documentation
debt as a separate task after harness migration rather than silently restructuring
it. Migration-caused broken links remain within the authorized repair scope.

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
Historical preferences that differ from project rules are reported with their
impact, not automatically treated as migration blockers. Do not disable ordinary
memory merely to produce passing acceptance evidence.

The completed project retains only durable contracts, lasting decision records,
and platform adapters needed for ordinary development. Migration checklists,
task lifecycle instructions, temporary compatibility notes, and migration
reports do not become normal project workflow. An existing framework adapter
may remain only as an explicitly temporary bridge until its project has passed
the replacement checks, then it is removed.

After automatic acceptance passes, recommend manual acceptance and provide a
copyable prompt tailored to the project and required platforms. Ask for a fresh
ordinary session with usual memory, hooks and extensions to analyze a representative
development request read-only, independently locate authority, cite its sources
and explain verification commands. Do not supply expected paths or retired-workflow
answers in that initial prompt. Give the user separate comparison notes with
approved paths, verification entrypoints and retired-workflow checks. Report
conflicts and unobservable behavior without edits or publication.
Separate automated results, advisories and evidence limits from manual results.
Manual acceptance is recommended, not a new blocking gate unless the user
explicitly required it. The runtime handoff template is in the project adapter's
`references/adoption.md`; migration prompts stay outside project workflow.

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
user files. An unexpected source or tool difference is an advisory by default:
report its observed effect. Native shared root `AGENTS.md` loading, including
Grok Build or OMP loading canonical project authority, does not itself violate
cross-platform isolation. Evidence establishing a violation of current applicable
isolation, permission or workflow requirements fails that check and blocks only
dependent work. Effective loading evidence can suffice; do not wait for harmful
execution or ask the user to reconfirm existing requirements. Missing diagnostics
are evidence limits, not behavior failures;
unverified required checks cannot be claimed as passed. The adapter obtains
authorization before configuration or memory changes outside the existing scope.

Diagnostics must distinguish a source that the runtime merely discovers from
one that it applies. A disabled, shadowed, or otherwise inactive candidate is
reported as diagnostic evidence, but it does not fail isolation. Acceptance is
based on the effective source set and the resulting behavior.

Shared `AGENTS.md` is project authority when the project declares it so, not
configuration owned by another tool. Prefer native loading of an existing
authority entrypoint; create a secondary compatibility file only when the actual
runtime needs it. Check version, instruction settings and existing entrypoints
through the normal loading acceptance, without imposing a universal version or
extra gate. In particular, do not automatically create `CLAUDE.md` when native
`AGENTS.md` fallback works: adding it can change fallback selection. Inspect
existing entrypoints and their references before any authorized adaptation or
removal. Platform-specific fallback details live in the adoption reference.

Some runtimes always discover a compatibility-named project entrypoint. Preserve
it if it is canonical project authority. A secondary entrypoint remains a minimal
pointer to the canonical project authority. Place platform-specific guidance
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
