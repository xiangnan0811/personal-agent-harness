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
Claude Code's managed user `CLAUDE.md` imports the installed work-governance
body and its completion reference at startup, including for ordinary unnamed
requests. Relative imports resolve within the selected Claude home. Their
presence in context supplies the governance text before the first model action.
Answer known queries and continue already-routed work directly. For new
implementation, including small changes, load work-governance before editing
unless already routed earlier in the session. A clear request or supplied project
authority alone does not establish a prior route. New non-trivial investigations
also use the router; direct specialists and assigned child roles do not.
Reuse current authority already available in context rather than repeating
discovery or memory retrieval. Re-read when unavailable, stale, conflicting,
or outside the established scope.

The installed work-governance `references/completion.md` solely owns engineering
judgment, specification synchronization, quality feedback and stopping. Implementers
read it before editing unless its current guidance is already in context; review
and commit skills read it when its current text is unavailable. Project specs
alone do not replace it. The on-demand
`references/execution.md` owns implementation continuation and carries pointers
to existing authority, not duplicate transcripts/specs. Specialist skills retain
their role boundaries without restarting the router. Recovery, upgrades, worktrees,
platform diagnostics, adoption and scratch details load only for their operations.
Local reference paths remain valid in every installed adapter without the source
repository, including when optional wrapper skills are omitted.

Keep work-governance at most 450 whitespace-delimited words and each platform's
combined entrypoint block text at most 300, including titles and metadata.
Count Claude's two imports in its startup total (at most 1210 words) and once
in every route. OMP uses the shared router, completion and pre-commit review
unless overridden. Its platform notes have an OMP-specific source. Assigned
children skip main routing and apply their role and relevant checks. Compare
required model and effort with native results before accepting a pass.
Other workflow references remain on demand. The complete
known-project direct implementation path remains governance plus completion only,
at most 1210 words per platform including its entrypoint. Explicit method-path
totals are reported separately, not squeezed into the direct-route cap.
The approximate 220-word entrypoint, 300-word router and 900-word direct-path
sizes are reduction goals, not additional hard limits.
The full source catalog of names/descriptions stays at most 800 words; its
model-eligible subset stays at most 400. Report implicit and explicit catalog
words separately; full catalog accounting remains conservative even where a host
hides explicit-only descriptions. These are finite source budgets, not native
token guarantees. Project documents, tool outputs and repeated reads are not
covered. Native acceptance records actual loaded files and extra reads, verifies
retained behaviors and discloses unavailable platforms. Static assertions and
simulated agents do not establish installed fresh-session compliance.

Proportionate safeguards belong to completion's engineering judgment and bind
every platform. A safeguard fits the project's stated audience, scale and threat
model, else the simplest design meeting the request, and needs a trigger plausible
in real use, a user-visible consequence and a reason existing mechanisms miss it.
Setup, deployment, upgrade, configuration, credential and manual steps are product
surface: an added step is stated against the current path for the user to decide.
A review finding binds only through a trigger reachable in the stated use; other
hardening is optional and never widens the change. Safeguards that guard real
failures (authentication, authorization, data integrity, real races, published
compatibility, explicit recovery) stay. Host-specific planner, reviewer and
orchestration prompts supply the same counterweight locally; they are not owned
by this repository.

Rule ownership: work-governance owns routing and execution.md owns implementation
continuation; completion owns engineering judgment, specification synchronization,
quality feedback and stopping; `pah-review` owns read-only scope and repair
review; pre-commit-review owns candidate identity, evidence reuse and authorized
repair; project-memory owns retrieval; project-adapter owns discovery and its
on-demand setup/adoption methods. Grill owns explicit interviews and decision-document
thresholds; `request-framing` owns the shared read-only reframe/sharpen
contract and the two optional skills own their explicit procedures.
workflows.md is an on-demand human/method index, not another router. Short role
safeguards may repeat; do not duplicate complete procedures or introduce a
mandatory shared megafile.

Verification claims must correspond to observed command results or explicitly
supplied candidate-bound evidence. An inferred failure is not an executed test.
Read-only commit assessments compare the whole index with the evidence tree
(using `--quiet --no-relative --no-ext-diff --no-textconv --ignore-submodules=none`
and treating exit codes greater than `1` as verification errors), or
with recorded per-path Git file modes, object identities (ordinary file blobs
accounting for clean/smudge filter safety, symlink target text for `120000`, and
submodule commit OIDs for `160000`), and path sets (including additions and
deletions) when the candidate existed only in the working tree, using read-only
Git commands, not write-tree, `hash-object -w` or temporary index construction;
if Git-normalized content cannot be verified safely, report an evidence gap
rather than reusing prior evidence.

### 1. One project authority

- A project has one canonical instruction surface.
- Other tool entrypoints are thin pointers or adapters to that authority.
- An adapter must not copy a second, divergent project policy.
- Project-local instructions remain nearer and stronger than generic harness
  guidance.

### 2. Shared behavior, local runtime

Shared contracts may define review behavior, evidence requirements, scope,
authorization, completion and project-local artifact placement. They do not
standardize file-discovery syntax, shell names, permission grammar, sandbox
settings, child dispatch APIs, memory switches or native recovery serialization.
The `.tmp/handoffs` placement convention below concerns harness continuation
storage, not a requirement to replace a host's internal recovery implementation.

The same role name may exist on several platforms, but discovery, scheduling,
permissions, isolation and native recovery remain platform-local.

Each tool retains its current native review policy. Provider/model routing and
eligibility belong to the host, never generic skills or shared project instructions.
The OMP source block is a thin pointer to current OMP native policy, not a second
mandatory dual-provider policy. Independent review retains read-only scope,
actual candidate coverage and evidence requirements; disclose missing required
coverage rather than claiming another provider's identity.

OMP, Codex, Claude Code, AGY and Pi share project procedures and provide
host-specific installation. Verify native loading through target diagnostics,
with separately authorized installation and fresh-session acceptance. Label
read-by-path consumption as manual evidence.

A host/control surface that drives several supported tools, such as T3 Code or
Paseo, is
not another project platform and does not change `required_platforms`. Its host
mechanics—threads, worktrees, child dispatch, permission modes and provider
homes—remain host-local. An installed host adapter may translate PAH work policy
into those mechanics without replacing each provider's native adapter or making
the host's injected instructions part of project authority. Use an optional
host skill only when available in the active host session; otherwise follow
ordinary PAH routing under current project authority.

Changes to the harness source authorize only that source checkout. The user
decides adoption and upgrade timing for each consumer project and platform.
Installation, upgrades and edits in consumer repositories require separate
explicit authorization for those targets; discovering a consumer is not
authorization to change it. A requested installation/upgrade in an identified
consumer project includes reconciliation of its proven PAH-derived guidance,
unless the user restricts the request to the tool home. Independent project
decisions and other consumers remain outside that implied repair scope.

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
explicit-directory workflow by default. A platform's global worktree setting is
not a per-repository substitute. Using a host-managed worktree location (such as
T3 or AGY App's New Worktree Mode) instead requires an explicit user or project
override. If the native task mechanism cannot select
the required directory, report the limit rather than silently using a different
location or claiming that a shell directory change relocated the task. Task creation
retains user authorization. Existing worktrees are not moved, deleted, or
migrated implicitly. This contract does not change runtime settings.

### Project-local development scratch

All platform entrypoints trigger the installed work-governance
`references/development-scratch.md` before creating or cleaning development
scratch, including direct specialist work. The reference owns the operational
placement, exclusion, exception and cleanup procedure; load it only for those
operations. Read-only scope and nearer project rules remain controlling.

All controllable agent-generated process notes, reports, temporary scripts,
logs, downloads, screenshots, disposable fixtures, path/PID notes, command
continuation files, build/test/verification outputs, and ad-hoc temporary plans
outside native plan mode use one project-root `tmp`, `.tmp`,
`temp` or `.temp` base. Reuse the project convention; otherwise prefer `.tmp`
among suitable existing bases, then `tmp`, `.temp`, `temp`; default to `.tmp`
when none is suitable. Each current worktree uses its own root. Work uses unique
`<base>/agent/<unique-work-id>/` subdirectories reserved exclusively before any
file write, with precise Git ignores and
applicable build, packaging and backup exclusions. A mixed base is not entirely
disposable. Tracked files and symlink/junction escapes are protected. Plan files
produced by a tool's native plan/planning mode follow that tool's native
placement and workflow conventions and are not required to live in the
project-local temporary directory; tools may inspect another tool's native
plan-mode artifacts read-only when relevant, but must never modify, overwrite,
or delete another tool's plan-mode artifacts.

Use controllable output paths and process-local temporary directory settings;
do not silently fall back outside the project or replace an inaccessible root
with a module-local base. General write permission does not authorize a different
scratch location; an alternative requires explicit location authorization.
Capacity, access and runtime
boundaries remain real constraints. Same-filesystem atomic intermediates and
unconfigurable tool internals have documented exceptions whose exact paths and
limitations must be identified, not used as a general fallback. Native caches,
indexes and profiles retain their contracts. Harness recovery is separate from
disposable scratch; adoption inspection gains no project-write permission.

Successful work cleans scratch that is no longer needed or in use. Failure,
interruption and pending handoff retain necessary evidence with paths, purposes
and sizes; clean after resolution or handoff when no longer needed. The user may
clean manually, and authorized tools may clean disposable scratch across tool
ownership after confirming no remaining need or active usage; never modify or
delete another tool's native plan-mode artifacts. Uncertain artifacts are retained
and reported. No age-based automatic deletion, background cleaner or task ledger
is introduced. Existing scattered files are not implicitly migrated or deleted.

These are instruction-level constraints, not filesystem interception. Installed
reference delivery and static checks do not prove native compliance; the
cross-tool acceptance scenarios exercise placement, concurrency, lifecycle and
exceptions in authorized disposable projects.

### Separate project-local recovery

Harness recovery defaults to `<current-checkout-root>/.tmp/handoffs/`; use the
inspected Git root, or the explicit project directory for a non-Git project.
Each worktree has its own store; module invocations share that checkout's store
without rekeying workspace-relative identities. Private means untracked/nonpublic,
not global. Dedicated custom recovery roots for record operations require explicit
selection and normal path/ignore/untracked safety; never use the checkout itself,
`.git` or an ancestor of the project. No auto-ignore, global fallback or remote-based
merging. Read-only default access uses legacy-only checkout-local `.agent-state`
with a warning and no mutation; mixed JSON stores block reads until prepared.
For authorized pickup with legacy data, the method runs `prepare --project P` as
an internal helper step. It migrates safe entries by hardlink without overwriting
destinations; unknown entries, conflicts and busy locks are preserved and reported.
POSIX default access uses a directory flock; never unlink existing lock files,
and the old lock sentinel may remain. Explicit
`--state-root` selects an isolated diagnostic store, not migration; installation
never scans for legacy stores.

Before relying on recovery across host-managed worktree cleanup, verify both
retention and actual pickup. If either is unverified, keep the checkout until
work finishes or continuation is durably preserved outside it. A handoff
exported in a linked worktree lives in that worktree's `.tmp/handoffs` and
disappears with it; the export reports this so the worktree is not deleted while
that handoff is the only durable copy (reading it into a session alone is not
durable). Do not silently relocate or merge existing stores.

Reads of an absent store create nothing. Existing local stores and all mutations
must pass shape and containing-worktree ignore/untracked checks before use.
An outer checkout's ignore rules do not authorize a nested worktree's store.
Check actual private file paths before writing or publishing, including staging
and migration destinations. A directory match can hide a file-level exception.
Git metadata, links, tracked entries or command failures fail closed. This is
ordinary filesystem safety, not a race-proof boundary or protection from later
intentional force-add. Preserve bounded records, revision checks, locks,
interrupted-write behavior, explicit ambiguity and immutable terminal records.
Project-memory/profile defaults remain global pointer/profile caches, not recovery.
An explicit legacy `--state-root` is diagnostic selection, not an import operation.
Cache roots remain outside the whole protected target checkout (or explicit
non-Git project directory), even when invoked from a module. An explicit cache
may use another checkout's positively proven ignored/untracked subtree.
Adapter roots also cannot contain the target project. This path-based exception
does not alter global cache defaults or distinguish CLI from environment paths.
All controllable verification temp outputs use one reserved source-local scratch
run; independent target fixtures are valid nested Git repositories.

Recovery commands resolve roots after parsing: `create` and `current` require
`--project`, even when `--state-root` is supplied. `export-handoff` accepts only
`--project PATH`. Other commands require explicit `--project` or `--state-root`.
No cwd default. Both record-command arguments, when supplied, are validated. Identity-link
preview/rejected apply preserve core/extension bytes; authorized associations
are locked and same-store, never record moves.

Records and extensions use `records/*.json` and `extensions/*.json` under the
recovery root. Only a missing extension permits a core-only read. An invalid
extension must fail without reviving cancelled work. A conflicting cancellation
requires a later core update to resume work through legacy compatibility.
Explicit handoffs use
`<checkout>/.tmp/handoffs/<uuid>.md`: nonblank UTF-8
without NUL, at most 32 KiB, with exclusive final-path creation and exact payload
bytes. The installed work-governance `scripts/private_work_state.py export-handoff
--project PATH` receives content on stdin and always generates an independent UUID;
it accepts neither `--id` nor `--state-root`. Export preflights root safety without
creating or mutating JSON task records. Look up `current --project PATH` without
`--goal`, or use `current --id` for a known ID. If ambiguous, compare summaries and
recheck a uniquely matching goal, scope and next action in the same workspace via
`--id`; otherwise associate no record. Put a verified record ID and any custom
record `--state-root` in the body only, for pickup lookup. After successful export,
retire only a known consumed superseded handoff. Include the exact handoff path,
installed handoff method pointer, agreement, reasons, evidence, permissions and next
action so pickup is self-contained.

If the helper or recovery lookup is missing or denied, or the destination is
unsafe or the generated destination is occupied,
stop and report the concrete blocker. Preserve existing
handoffs and records; never substitute Claude Write/Edit, arbitrary shell
redirection to the target, replacement rename or another unsafe fallback. A native equivalent
may substitute only when actual final-path no-clobber behavior, continuation
semantics, authorization, lifecycle and output placement are verified. Ordinary
Claude Write is not eligible. These are instruction-level obligations, not
claims that host permissions enforce them.

Carry the execution contract, exact candidate/workspace evidence, pending action
and source pointers, never transcripts/secrets. Process reports/tickets stay in
scratch and are referenced; retain still-needed artifacts. Missing references are
evidence gaps, not license to invent prior decisions. Pending handoffs survive
scratch cleanup and arbitrary handoff files are not swept by JSON pruning.
On pickup, a referenced recovery record is checked with `current --id` (passing
the recorded `--state-root` when non-default) and kept current. The caller removes
the spent Markdown only after completion and when no longer needed; `pah-cleanup`
is the scoped fallback. Only `tidy --project P` or locked retirement removes
empty recovery directories. Never unlink `.store.lock`. Snapshot export and targeted
prune never migrate other work. Scope a legacy or custom prune with `--state-root`.
Reject targeted default-store retirement while a legacy core or extension for
that ID remains. Finish migration and inspect the terminal revision again.
After a name collision look for `legacy-<original-name>.md` before the ordinary
basename and verify identity. Pass any configured record root on every lookup.
A read-only pickup deletes nothing. Terminal records are immutable; only targeted
`prune --project P --id ID --expected-revision N` removes them immediately. Bare
`prune` reconciles interrupted work only; it performs no age sweep.


### Complete implementation and proportionate safeguards

Every implementation route loads the same principle from completion's
engineering judgment: deliver the minimal complete implementation under current
contracts, preferring no new mechanism without a current purpose. Exercise the
ordinary default and a real consumer path early when they can expose a relevant
mistake; reuse applicable independent evidence and do not repeat valid checks.
Entrypoints do not repeat it. The [completion reference](../../src/codex/skills/work-governance/references/completion.md#engineering-judgment)
is the single maintained engineering procedure for implementation, review and
commit. It covers guarantee provenance, direct solutions, necessary protections,
project conventions and reuse, proportionate risk and known/unknown outcomes,
early representative feedback, error ownership, impact and cost judgment, and
stopping after sufficient verification. Apply it during ordinary work without extra
reports, scoring, approval gates or proof artifacts. Complete affected responsibilities
and retain existing protection obligations; diff size alone is not an acceptance criterion.
Check results are reported as `passed`, `failed`, `canceled`, `not-run`, `pending`
or `unknown`; `pending` and `unknown` are never reported as green.

The paired acceptance cases cover internal guarantees versus external validation,
defaults and degradation, compatibility, retries and races, hashes and artifacts,
review advice, implementation scope, verification stopping, and reuse versus
adapting an unsuitable component. A mixed-outcome case exercises known and unknown
results and distinguishes independent work from work affected by uncertainty.
They distinguish unneeded mechanisms from current obligations using small anonymous
materials.
Static delivery checks establish rule and case coverage, not improved model behavior.

### Explicit interviews and autonomous implementation

Governance remains the short routing/authorization owner. Clear authorized work
proceeds. Research facts and prior authority before asking only necessary ordinary
clarification through conversation/native questions. An unresolved user-owned
decision does not automatically invoke `grill-with-docs`.

The host entrypoint carries the minimum decision guidance even after handoff
or during ordinary clarification. Main resolves equivalent technical choices
and translates specialist findings into user outcomes. Someone returning
without the transcript should understand the goal, current obstacle, reason
for asking, consequences of each choice and grounds for any recommendation
from the visible question alone. Revisit the premise when no choice fits.
Keep advice distinct from consent. A timeout with populated fields grants
no authority. OMP puts the practical question in each group's legend and its
brief context before the choices. Each label carries its own action and impact
in case earlier text scrolls away. Apply the same decision standard in chat.

In-scope fixes continue across review rounds while authorized and making
progress. Diagnose recurring failures. Respect explicit stops, including local
review limits and narrowly scoped exceptions. A change of batch alone does
not renew or broaden consent. Exhaust compliant alternatives before offering
an allowed exception and explain what assurance would be lost. Follow the shared
[decision examples](../../src/codex/skills/work-governance/references/user-decisions.md)
for complex cases. These are model instructions, with behavior evaluated in
the native interface.

Grill requires a slash command or unambiguous natural-language grill/stress-test
request; its source declares `disable-model-invocation: true` and Codex metadata
sets `policy.allow_implicit_invocation: false`. Host metadata differences need
observation, not an equivalence assumption. The interview researches first,
groups useful currently answerable related decisions into a coherent round and
respects dependencies. Explain examples/consequences before jargon and allow a
requested demonstration instead of forcing a recommendation. No fixed question
count, mandatory native question UI, manufactured decisions or dependent questions
before prerequisites. Finish with concise direction, major details and acceptance;
prior explicit agreement needs no ceremonial second approval. Read-only interviews
write no documents and authorize no implementation. Explicit-only means the
model never starts the workflow on its own; an unambiguous request in the user's
own words is explicit invocation. Claude Code then reads the skill's `SKILL.md`
from the selected config directory and follows it, asking briefly only when the
request is ambiguous; a denied read is reported with the slash command as the
alternative. An expanded slash command proceeds within the original scope.

The execution contract carries goal, settled major decisions/reasons, scope and
exclusions, acceptance, authorization boundaries, delegated technical choices and
genuinely unresolved decisions, using pointers to current authority. Small work
needs no artifact. Medium work may stay in-session, use a spec or hand off directly;
large work may use spec → tickets → implementation. Choose from uncertainty,
dependencies and session needs, not file counts; explicit user route choices govern.
No mandatory spec, ticket, tracker or interview.

After agreed direction and implementation authorization, continue through coding,
necessary repairs, verification and applicable review. Reports are not gates.
Reask only when new evidence invalidates a material assumption, current authority
cannot settle it, and user-owned behavior/scope/compatibility/risk/external
authorization changes. Explain the changed scenario and impact, pause only
dependent work and preserve unaffected decisions. Missing evidence calls for
research, not a preference question; recoverable implementation choices stay
agent-owned. Use supplied candidate-bound failures without rerunning merely to
reconfirm the user; perform discriminating/relevant checks.

An implementation request never implies dependency installation, commit, push,
publication, consumer-project upgrades, or destructive actions. Task-relevant
public checks can proceed after confirming the endpoint is read-only and its
URL, headers and body carry no project data. Credentials, project data
transfers, charges and changes to external state need authorization. Prefer
mocks or local data when sufficient. An unavailable environment limits
evidence and does not warrant asking the user. User-named dependencies may join
an existing manifest; creating a manifest, adding an unnamed dependency or
installing dependencies needs approval.

Unfamiliar/large work may stage discovery/prototypes before dependent
implementation. Mid-implementation pauses require an expressly agreed milestone
or the material-change condition above. New sessions/tools/workers validate facts
without reopening settled choices. Whole-spec execution respects a validated
dependency frontier and nonoverlapping writers. Use permitted serial execution
when parallelism is unsuitable. Report missing required routes and pause only
dependent work; never silently reduce the graph or infer permission for a
branch, worktree, commit or merge.

### Planning and portable progress

The [execution reference](../../src/codex/skills/work-governance/references/execution.md)
owns planning quality and shared plan/progress records. Choose a plan proportionate
to uncertainty and dependencies; mechanical work and settled decisions need no
new planning stage unless current host or project policy requires one. Planning,
model routing, native mode selection and implementation authorization are distinct. A host may
require its configured planning specialist before dependent work; those model,
effort and dispatch choices remain host-local. A planning return is neither user
approval, independent review nor a reason for routine reapproval. Selected native
modes retain their real read-only/approval boundaries. Existing user-owned decision
and read-only limits continue to apply.

When authorized work needs persistent progress or cross-tool pickup, reuse its
existing work record or maintain `work.md` under its uniquely reserved project-local
scratch directory. It carries the execution contract, current candidate/workspace,
decisions, dependencies, evidence, progress, blockers, owner and next action with
links to authority. One executor writes it at a time. Pickup uses exact paths/task
identity and checks current authorization and candidate facts; ambiguous records
are resolved instead of selecting the newest. Shared placement does not prove
automatic native discovery or another runtime's access. Existing recovery may
reference the record; pending work/pickup keeps its scratch from cleanup.

Native plan originals/exports keep their host ownership. After native approval
and exit, authorized execution can author a separate shared work record citing
that snapshot; later progress is maintained there, without modifying native
artifacts or creating a second project authority. Small work and read-only reports
can stay in conversation; no universal task file or record database is required.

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
only check scope identity and evidence coverage (required independent review
must cover the repaired candidate); do not repeat full review or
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

### Task-scoped coordination

[PAH Lead](../../src/codex/skills/pah-lead/SKILL.md) is optional and discoverable
for natural-language selection. Entry requires explicit invocation, a directive
to lead or 统筹, user designation as the new lead of a led assignment,
acceptance of a suggestion to lead, or a trusted native Alma Lead role
selection. Complexity, ordinary parallel work, a quoted mention, a question
about leading or an old assignment is insufficient; workers never promote
themselves. No setup, new startup import, service, shared registry, mandatory
task file or unauthorized persistent hooks. With hook management enabled, Herdr
activation proceeds when a read-only check finds exactly one Alma gate command
for its platform in each existing Claude and Codex profile, and missing,
duplicate or differing profile entries need authority or the ordinary path.
Alma refreshing its own gate script needs no separate authority. The scope closes with this assignment; never
start another automatically. Decline other projects and keep moving on the
current one.

The lead owns the current set of user outcomes, coordination, shared decisions
and integrated acceptance. Group by deliverable, preserve each endpoint and
apply user changes during the run. Reassign only after reconciling prior writes.
Workers own detailed execution within their briefs and retain native routing.
The lead alone adds independent sessions. Repairs stay with the owner of the
change; unrelated scopes and new work on long histories get fresh sessions
instead of growing one worker's context. Report
unsupported controls honestly, including when a requested provider cannot
coordinate independent sessions.

Dedicated Alma Lead behavior applies only after verifying the active native
state belongs to the current session and assignment. A CLI self-registration
may skip a ready message: verify the matching state and assume the dedicated
instructions immediately. The dedicated lead coordinates and verifies; it does
not execute assignment work directly. Apply PAH intent checks before native
skill actions where routing is controllable. Verify actual host selection
separately. Where the host gate does not cover the running agent, the role is
instruction-only and still binding. Entry is judged unavailable only from native
status, start or the host check, not from partial probes; in an Alma
conversation a Lead request whose entry is unavailable asks before direct
assignment work. On explicit exit stop
only the current active role and preserve writers. During uncertain transitions
preserve restrictions and reconcile state before dispatch or direct work.
Outside Alma or in confirmed ordinary mode,
use permitted delegation or serial work. Disclose gaps on a Lead request,
hold work requiring unavailable native Lead, sessions or mandatory review,
and continue unaffected work. Failed or ambiguous launches retain their scope
until live native state and any unregistered session are reconciled.

An express grant can cover named temporary local collaboration operations for
the run. Never infer branch, worktree, commit or merge authority from leadership.
Keep temporary integration separate from original branch history, release and
cleanup permissions. Preserve all existing worktree and review requirements.

Only a user-directed [transfer](../../src/codex/skills/pah-lead/references/transfer.md)
changes coordinators. A snapshot conveys context. Confirm the previous lead has
yielded or independently verify it can no longer coordinate. Reconcile outstanding
writers and current authority before exercising control. Mode does not travel
with a snapshot: the pickup request names Lead, and a designated receiver enters
or reuses native Lead through the normal entry path before dispatch or direct
work. Use Alma thread controls within the same hook rules. Verify membership and
placement before writes.
The protocol is cooperative, with no automatic takeover or guaranteed native
thread migration.

### Delivery and cleanup methods

`pah-deliver` and `pah-cleanup` are explicit-only methods (`disable-model-invocation`).
Invoking a skill selects a method; it adds no authority beyond the user's request
and the method's stated scope. The project's own delivery, release and
retirement contracts govern; the methods add candidate binding and stop points,
and expressly authorized direct Git actions remain valid outside them.

`pah-deliver` delivers finished work along the chain `to-pr`, `to-merge`,
`to-release`. A named endpoint includes the earlier stages and caps the request's
authority; invoking it with no endpoint selects `to-release` (the user's own
choice), which ends at the merge when the project has no release. `to-pr`
commits, pushes the verified SHA to a named same-repository PR head branch (one
push URL matching the resolved repository, one explicit refspec,
`--no-follow-tags`, no force), creates or updates the PR, and monitors the
project's checks to a terminal state for the verified head SHA. It reviews the
full range that becomes public, applies `pre-commit-review` to a new commit,
resolves an existing PR before pushing, rechecks the expected remote head
immediately before each mutation and stops on detected drift (it does not claim
race-free). On resume, identify the candidate from the user-named PR or work
record, bind the merge result to the intended base and reuse checks for its
SHA. Report the pending action as `not-run` when the PR lookup fails or is
ambiguous. A PR closed without merging stops delivery. A merged or closed PR's
head is never pushed again by this delivery. `to-merge` squashes by default
unless the project prescribes otherwise, binds the merge to the verified head,
never bypasses a check, and verifies the result against the verified range.
`to-release` follows the project's own release mechanism (a release tool's
release PR is a second merge). Manual tags are annotated and must resolve to the
release SHA after its checks pass; a tag is created only when the name is absent
locally and on the remote, and an existing one is reused only if annotated at
that SHA. The method resumes from
a verified release PR, tag or release when one exists, and verifies the
release and project artifacts. It does not tag by hand where a tool owns it.
Problems at any stage are repaired in scope and re-verified; the method stops
when the repair is large, authority is missing or the problem cannot be
resolved. Deployment, post-merge cleanup and `to-deploy` are outside the method
and never simulated or reported done. The endpoint record lives in the existing
work record or handoff; no ledger or schema is added.

`pah-cleanup` cleans the site after finished work and judges by evidence, not
age, size, extension or path. A bare invocation covers the finished work's
branches, worktrees, remote branches and intermediates; a named scope narrows it
and a request only to look is an inventory. It deletes what is shown merged,
superseded or useless. The request covers read-only PR or MR lookups through
the configured repository client. A merged PR or MR proves a squash or rebase
when its head matches the target tip and its merge result is reachable from the
retained ref. If no PR or MR exists, a reachable commit with the tip's tree and
the fork point as its parent also proves the merge. If a required lookup fails,
keep the affected branch and report why. Delete local branches by an exact-tip
operation after rechecking the current branch and worktrees, worktrees without
force once they hold nothing of value, the work's own remote branches while
their tips still match the recorded ones, and inspected intermediates and
finished handoffs. If a target moves or cannot be deleted, report it and
continue with independent targets.
Check current dependencies and authoritative copies before classifying unknowns.
Historical mentions alone do not establish a retention need. Keep scratch
project-local. Preserve unfinished or deliberately deferred work, pending handoff
and work record dependencies, tracked files and anything whose source, purpose
or value remains uncertain. Report why. Tags, releases, stashes, other people's work and
another tool's native plan artifacts are left alone, and it never prunes or
garbage collects. The project's own cleanup procedure governs when it exists.
Completion is reported only after a final-state check.

### Documentation and instruction audits

All five installers offer `pah-docs` and `pah-no-prose` as optional explicit-only
methods. Their [documentation](../../src/codex/skills/work-governance/references/documentation.md)
and [instruction audit](../../src/codex/skills/work-governance/references/instruction-audit.md)
procedures remain available with shared guidance when either entry is omitted.
An audit returns evidence and recommendations in conversation. Editing a guide,
running trials and changing host settings each retain their own authority.
[Controlled comparisons](../../src/codex/skills/work-governance/references/controlled-evaluation.md)
apply when comparing behavior can change a decision. A normal edit requires
neither an audit nor a model experiment. Keep comparisons separate from required
independent review and distinguish observed loading from catalog availability.

### Request-framing methods

`pah-reframe` and `pah-sharpen` are explicit-only, read-only methods. Invoking
them selects a way to rewrite the request, not authority to implement it. They
run only when the user names or clearly asks for the method; ordinary
clarification and prose polishing do not load them. They do not write the
workspace, scratch, recovery state or a private cache, and they stop at a
rewritten request in the conversation only when their gate permits it.

`pah-reframe` names at most eight terms with no minimum, counting candidate
labels as terms, and uses project terminology first. It states one working
interpretation, marks inference, asks at most one decision-changing question
when the material is ambiguous, and does not choose scope for the user.
Supported readings that point to different change sites, layers or owners are
ambiguous even when both could be pursued; they are not merged into one rewrite.
`pah-sharpen` first establishes three to five checkable project facts with
`path:line`, each stating what it makes necessary or rules out; with fewer than
two, it asks one question or stops rather than substituting generic best
practice. User quotations support recommendations but do not count as gate
facts. Every recommendation carries a project or user basis, a real trigger and
the user-visible consequence. A public source is verified, labelled
`未验证示例` without a URL when it is only illustrative, or reported as
`无已验证来源` when none is claimed; a term that depends on an unconfirmed
source is removed. Both methods keep project data out of external searches and
may mention `prototype` without running it.

### 3. Native capabilities first

An adapter uses the platform's native file-inspection, search, shell, and
review facilities. A capability supplied by one platform is not a prerequisite
for another platform. A missing optional capability is reported as an evidence
limit, not silently emulated with an unrelated tool.

Explicit project setup inspects and reuses one authority, spec homes, manifest-owned
checks and local artifact conventions. It proposes concrete changes before
authorized application, creates no empty recovery/task tree, and is idempotent.
Absent authority defaults to a proposed root `AGENTS.md`, not an automatically
created second system. Capability evidence records effective sources, providers,
overlaps, invocation/storage constraints and missing diagnostics.

Setup and user-home delivery cover OMP, Codex, Claude Code, AGY and Pi.
Verify selected and shadowed providers in the actual runtime. Report missing
native evidence and identify any explicitly labeled manual consumption.

On AGY CLI an explicit natural-language workflow request and its slash command
must resolve to the same effective provider in the current workspace. For a
request without native expansion, read the path AGY lists for that name,
including explicit-only entries. If the user specified PAH as the provider,
report when a different provider owns that name. Report an unavailable skill or failed lookup.
On AGY App (desktop), global customization shares `~/.gemini/config` without
reading CLI-only skill roots; unlike Claude Code's startup imports, AGY App
relies on model-followed instruction loading for `work-governance` and
`completion.md`. For a generic explicit-only workflow requested in prose
without native slash expansion, direct the user to its native slash command
rather than guessing a path or treating CLI-only listings as App-authoritative;
when the user specifies PAH as the provider, inspect active workspace
customization sources for higher-priority shadowing or exclusions first and
report shadowing, unavailability, or unverifiable global selection rather than
advising a shadowed or missing command as PAH. Distinguish AGY App sandbox
blocks on reading/executing installed helper scripts (which cannot be resolved
by changing `--state-root`) from cache-write blocks, verify actual checkout
roots in multi-folder projects, and verify effective `research` subagent
selection before claiming execution-enforced read-only, no-network proof.
Respect skipped, excluded and shadowed providers. Ordinary clarification stays
in conversation. An implementation Planner or App Orchestrator passes applicable
completion and scratch requirements to its Executor within the existing authorization.

### 4. Native child-agent dispatch

Child agents are dispatched only through the current platform's supported
mechanism. Follow required host or project delegation; otherwise delegate when
bounded work benefits from it and authorization permits. Balance useful parallel
work against dispatch and integration cost, keeping ownership and shared decisions
clear. A shared role contract may require bounded scope, no recursion, no child
writes, and parent-owned decisions, but it must not prescribe how a platform
creates or waits for a child. Pass applicable scope, constraints and acceptance;
children do not restart full governance. Where optional dispatch is unavailable,
complete the authorized scope directly as host policy permits.

### Project-memory retrieval before non-trivial decisions

Before asking about a non-trivial implementation, diagnosis, or release decision
that existing records may settle, retrieve the few relevant current project
contracts and decision records. Reuse authority already in context and facts
recoverable from code and tests. This includes fixed dependency or
runtime versions, compatibility constraints, and accepted behavior. Historical
summaries are leads only. When the current authority already settles a choice,
do not ask the user to repeat it; conflicts are investigated and reported.

### Comprehensive independent review

Follow the current tool's native review workflow and current project requirements.
Use an independent read-only review when explicitly requested or required by the
project. Preserve actual candidate coverage: relevant base-to-HEAD changes plus
staged, unstaged and untracked material; HEAD-only review is insufficient.
Self-review is labeled as such and is never reported as independent evidence;
when required independent review is unavailable, report that gap instead of ready.
A comprehensive review starts from the complete relevant change, not only the
reported symptom: inventory sibling
behaviors and variants, shared callers, query or workflow modes, persistence,
exports, retries, batch paths, contracts, tests, configuration, and operational
evidence. The reviewer records coverage and evidence limits before concluding;
missing coverage or target-environment evidence remains a blocker or explicit
limit. The reviewer does not write or delegate the review.
Review checks duplicate guarantees, silent correction, speculative compatibility,
unnecessary state and abstraction, and added safeguards, configuration or operator
steps without a trigger plausible in the stated use. Each finding leads with a
concrete triggering scenario and user-visible consequence, then evidence, location,
responsibility and remediation. Distinguish verified defects (a trigger reachable in
the stated use), hypotheses and optional improvements;
uncertain hardening does not become blocking merely through review.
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
investigate equivalence instead of assuming it. Treat supplied candidate-bound
failure evidence as ground truth; do not rerun merely to reconfirm it. Use safe,
authorized discriminating probes for the cause and relevant post-repair checks.
If unavailable, report changed conditions and unresolved cause rather than inventing
a diagnosis.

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

Installation and upgrade must account for the invoking consumer project even
when the tool-home plan is unchanged. Capture that target before changing to the
source checkout and read the selected source's upgrade procedure, since installed
guidance may be stale. The canonical on-demand
[project reconciliation procedure](../../src/codex/skills/work-governance/references/project-upgrade.md)
owns instruction-source traversal, provenance, minimal edits and verification.
Follow active and conditional authority references through inherited/root/tool
entrypoints, nested scopes and included rules/configuration; a short entrypoint
or keyword search alone is insufficient. Inspect all relevant PAH behavior,
including workflow routing, approval, review, names/providers, storage and checks.
Update proven inherited rules at their owning sources; preserve independent
project choices and resolve material ambiguity before changing that policy.
Keep entrypoints concise and reuse existing on-demand authority.

Home-only/read-only requests do not permit project edits. Source-only changes do
not permit consumer upgrades; ancestor/external references do not grant writes
outside the target. Missing references, uncertain activation and inaccessible
sources remain coverage gaps. Report home installation, project reconciliation
and native loading separately; do not equate installer success with project
completion. Reconciliation is idempotent and preserves existing local changes.
Home rollback and scoped project recovery are separate; never claim an atomic
transaction across them. The installers emit a source-procedure pointer
on stderr after successful plan/apply commands (including no-op apply), preserving
apply's JSON stdout. They do not scan or rewrite the invoking project themselves.

Tool upgrades trigger revalidation of the affected adapter when they can change
instruction loading, native tools, permissions, child dispatch, memory, model
selection, or state reporting. Routine upgrades of a workflow framework are
not required when the project contract and native acceptance remain valid.

An upstream framework may be evaluated as a source of ideas or a compatibility
layer, but it is not the authority for the project's durable contracts.

### Selected skill delivery

The five manifests declare the same available skill catalog. Each installation
can select a subset. Required reference owners are `work-governance`,
`project-adapter`, `project-memory`, `pah-review` and `pre-commit-review`.
Other skills may be excluded by explicit user/native-equivalence selection.
Shared harness references remain under required owners, with closed acyclic installed
links. PAH adopts selected Matt and pstack methods into those owners. Record
adopted versions or commits, permissions and local adaptations in the
[upstream notices](../../src/codex/skills/work-governance/references/upstream-notices.md).
Future adoption is user-directed and may skip upstream versions. Checks verify
retained offline assets and resource closure. Native entrypoints are deliberate
and carry their effective invocation metadata. Use the
[migration map](../../src/codex/skills/work-governance/references/matt-catalog.md)
for retired names and their surviving work contracts.

OMP alone uses sparse replacements from `src/omp/skills/<installed-name>/` over
the corresponding shared `src/codex/skills` files. A missing variant directory
falls back to the shared source, including for older releases. A present variant
is a checked repository-local regular tree and may replace only eligible existing
base-relative files; new or normally ignored names are rejected. Plan, diff
preview and staging use the same resolved bytes. Other platforms continue using
their shared sources and behavior. Manifest mappings, installed names and paths,
ownership, selections, the OMP managed entrypoint and state/backup schemas do not
change; no source-selection configuration or extra operator step is required.

Project-native verification owns repeatable behavior checks and formal models.
Reports distinguish local feedback, candidate verification, deployment identity
and target acceptance. Comparative experiments, optimization and unattended
work use execution and existing progress. Confirm unattended scope, evidence,
resources and stopping conditions for each real task before starting.

Installer `plan/apply` accept repeatable `--skip-skill NAME` or mutually exclusive
`--all-skills`; rollback/recover reject selection flags. Supplied names replace the
whole exclusion set; omission reuses saved selection. Unknown/path-like/required
names are rejected; duplicate requested names normalize to sorted unique names.
On upgrade from before 0.11.0, the saved optional `code-review` exclusion is
retired. The required review owner is now `pah-review`. A saved `pr` exclusion
carries over to optional `pah-pr`. A saved exclusion of both
`matt-implement` and `implement-spec` carries forward to `pah-implement`. Other
valid retired names drop from the saved selection. Explicit selections use the
current catalog and override saved choices.

Without saved selection, all five installers include the full catalog on fresh
install, Codex, OMP, AGY, and Pi do so on schema-1 upgrade, and Claude Code
preserves saved exclusions during its separate 0.9.16 manual-baseline takeover. Harness `pah-handoff` and `pah-implement` use
distinct names to preserve native `/handoff` and bundled `/implement`; no aliases
claim those native names. Confirmed analogous provider collisions use distinct
harness names rather than overwriting or disabling native capabilities.
Explicit selection overrides defaults; skipped unmanaged content stays
untouched/unowned. Native substitution still requires observed behavioral
equivalence. Selection is not automatic provider discovery. Skipping a skill also
skips the entry block that belongs to it (Codex `grill-with-docs`) and retires an
already installed one.

Resolved exclusions participate in plan identity even when actions match. A changed
selection invalidates apply before writes. Installation state schema 2 adds required
`skipped_skills`; exact schema-1 state remains readable without mutation on
Codex, OMP, AGY, and Pi (Claude Code requires schema 2 or the recognized 0.9.16
manual baseline). Selection
syntax is validated independently of today's catalog. Backups preserve previous
schema/value and rollback restores it semantically unchanged. State-only migrations
and selection changes cannot disappear as payload no-ops.

Omitting an owned skill is retirement: show removal, require `--allow-removals`,
and refuse local edits or missing retired content. OMP, AGY and Pi also refuse
retirement while a skill directory contains unmanaged entries. Re-inclusion and
first ownership of byte-identical foreign content use normal explicit adoption.
Rollback/recover use recorded actions/manifests, not today's
selection. Restoration and interruption guards cover current targets plus every
backup-touched retired target. A target expected absent must remain absent, even
if its new occupant is an empty directory or replacement native provider.
OMP, AGY, and Pi retain block-granular restoration and unrelated text. Rollback
of an installation made by 0.11.5 or later leaves a pre-existing instruction file
byte-identical (older installs may differ in trailing blank lines), keeps text
the user added after the block on its own line, and removes a file the
installer created once only whitespace remains. On POSIX,
existing instruction files retain their modes. Current block backups store the
original mode for restoration when an instruction file must be recreated.
Every installation state records its owning platform; ownership is decided from
state, backup or managed entry blocks before the state schema is validated, and
a refusal names both the target home and its owner.
Claude Code shares the Codex installation transaction with a distinct platform
owner and managed `CLAUDE.md` block. Migration of the known manual baseline
verifies its version, historical required owners, recorded hash algorithm, owned
digests and block. Rollback
restores the previous manual state and managed block bytes, preserving user text
outside the block. Other Claude configuration and projects remain outside home
installation.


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

After inspection, present only unresolved material user-owned choices before
migration edits. These include authority placement, enabled platforms,
compatibility retention, deletion scope and durable information. Ordinary
clarification suffices; invoke a deep decision interview only on explicit request.
Prior agreement carries forward without another ceremonial approval.

Inspect the existing documentation and specification system: actual `docs/`,
`documents/` or custom directories, indexes, authority links and documentation
checks. Reuse suitable existing locations, including an existing root `spec/`.
Do not default to root `spec/` without project inspection. Present a concrete source-to-destination proposal
and link/check impacts before relocation; obtain the user's choice for new
layout or authority changes, reusing prior approval when already settled. If no
system exists, recommend and confirm a minimal home. Suggest broader documentation
debt as a separate task after harness migration rather than silently restructuring
it. Migration-caused broken links remain within the authorized repair scope.

Do not edit project authority or migration targets while those choices remain
unresolved. Read-only inspection keeps its inventory/decision packet in conversation.
Separately authorized materialization uses project-local scratch; necessary recovery
and explicit handoffs use the dedicated project-local recovery store, not a global
substitute. Do not create artifacts merely to prove inspection occurred.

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
`references/adoption.md`; migration prompts remain temporary process artifacts.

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
OMP, AGY, or Pi loading canonical project authority, does not itself violate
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
