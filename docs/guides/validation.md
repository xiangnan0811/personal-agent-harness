# Source Validation and Native Acceptance

[Documentation index](../README.md) · [Root README](../../README.md)

## Local checks and CI

Run from the source checkout with Python 3.11+ and Git available. Reserve one
unique work directory below the ignored, untracked `.tmp/agent/` base after
checking its ancestry and exclusions; do not reuse another run's directory.
Create its `tmp` child and set process-local `TMPDIR`, `TEMP`, `TMP` to that
absolute child path and `PYTHONDONTWRITEBYTECODE=1` before running Python.
All controllable build/test/report outputs belong below this run; no global
temporary fallback. The standard-library programs report failures explicitly.

Linux/macOS:

After inspecting path ancestry, verify `.tmp` is ignored and has no tracked
entries (`ls-files` must print nothing); stop on command errors or unsafe paths.
Reserve exclusively, then run checks with process-local settings:

```sh
git check-ignore --no-index --quiet -- .tmp/
git ls-files -- ':(literal).tmp'
mkdir -p .tmp/agent
RUN="$(mktemp -d "$PWD/.tmp/agent/validation-XXXXXXXX")"
mkdir "$RUN/tmp"
export TMPDIR="$RUN/tmp" TEMP="$RUN/tmp" TMP="$RUN/tmp" PYTHONDONTWRITEBYTECODE=1
python3 -B scripts/verify_static.py
python3 -B scripts/sync_manifests.py --check
python3 -B -m unittest discover -s tests
python3 -B scripts/context_budget.py
python3 -B scripts/check_public.py
```

Windows PowerShell:

Check each Git exit code; `check-ignore` must succeed and `ls-files` must succeed
with no output. Inspect ancestry for links/junctions first; this example assumes
the existing `.tmp` convention is safe, not permission to create exclusions.
Use an ordinary absolute temporary path: Git and the repository identity checks
do not consistently accept extended-length path prefixes. Installer fixtures use
extended paths for their cleanup when needed. UTF-8 mode keeps subprocess output
decoding consistent on Windows systems with a different default code page.

```powershell
git check-ignore --no-index --quiet -- .tmp/
git ls-files -- ':(literal).tmp'
New-Item -ItemType Directory -Path .tmp/agent -Force | Out-Null
$Run = Join-Path (Get-Location).Path (".tmp/agent/validation-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $Run -ErrorAction Stop | Out-Null
$RunTmp = Join-Path $Run "tmp"
New-Item -ItemType Directory -Path $RunTmp -ErrorAction Stop | Out-Null
$env:TMPDIR = $RunTmp; $env:TEMP = $RunTmp; $env:TMP = $RunTmp
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
python -B scripts/verify_static.py
python -B scripts/sync_manifests.py --check
python -B -m unittest discover -s tests
python -B scripts/context_budget.py
python -B scripts/check_public.py
```

The [CI workflow](../../.github/workflows/validate.yml) runs these checks on Linux
and Windows with Python 3.11 and 3.13, then verifies that the checkout remains
unmodified. Its configured matrix is separate from evidence of a particular run.
Each matrix job proves the scratch base ignored/untracked, exclusively reserves
`.tmp/agent/ci-<unique-id>/tmp`, and exports all three temporary-directory
variables before checks. Bytecode generation is disabled and Python UTF-8 mode is
enabled job-wide. The runner's
`GITHUB_ENV` file is its required native environment-command channel, not a
general artifact fallback; fixtures and reports remain under the reserved run.

Private-state fixtures initialize valid nested Git projects when independent
identity is required. A plain directory beneath source scratch still belongs to
the source checkout. Cache fixtures may use that checkout's proven
ignored/untracked scratch only outside their nested target checkout. Non-Git
identity branches use narrowly labeled unit mocks, not a production bypass.
Do not weaken target-project privacy merely to make source-local fixtures pass.
Native fixed-output limitations must be identified precisely in run evidence.

`verify_static.py` checks structural/security contracts, platform payload scope,
invocation metadata, manifest-derived source skill ownership, and—via
`verify_matt_catalog.py`—retained upstream resource hashes, source notices, and
links inside the retained upstream snapshot (not exact prose sentences).
`sync_manifests.py --check` compares available catalogs with canonical Codex;
`--write` synchronizes them. Retained upstream material can use backlinks and
output examples. Harness installed Markdown link closure and acyclicity across
all five disposable host homes (including with all optional entrypoints
excluded) are verified by the installer fixtures in
`tests/test_context_budget.py`, not by `verify_static.py` alone.
Scoped Git attributes preserve snapshot LF bytes even with Windows autocrlf;
the verifier does not normalize altered bytes to disguise content drift.
Equal catalogs do not imply equal effective selections (users can exclude optional skills).

The installers share one platform-neutral primitive layer. OMP, AGY, and Pi load
`scripts/install_codex.py` through `BASE_MODULE_NAME`; this is a deliberate,
tested dependency for paths, locking, atomic writes, and backups. They also reuse
it for manifest loading and validation (honoring the supplied `repo_root`), home
ownership detection, platform labels, backup-root/source checks and
`--show-diff` rendering. Their transaction, rollback and recover logic stays
separate on purpose: sibling recovery completes an interrupted rollback, while
Codex and Claude Code return to the pre-rollback release (see
[decision 0005](../decisions/0005-installer-unification-and-workflow-boundaries.md)
for the deferred post-0.11.x unification plan). A missing or
renamed base is reported explicitly. Keep that dependency when distributing
installer source.

### Release archive and installer roundtrip checks

Before or after publishing a release tag, verify downloaded `.tar.gz`/`.zip`
archives against the target Git revision (paths, Git blob SHA-1 digests, and
POSIX executable flags, including executable mode metadata in ZIPs) and exercise
the five installer CLIs (`plan`, `apply`, managed-payload verification,
unchanged repeat `plan`/`apply`, and rollback) inside the reserved project-local
scratch run. Chain the commands so installer execution runs only after archive
verification succeeds:

```sh
python3 -B scripts/verify_release.py archives \
  --revision HEAD --tar "$RUN/release.tar.gz" --zip "$RUN/release.zip" \
  --extract-to "$RUN/extracted" && \
python3 -B scripts/verify_release.py installers \
  --source "$RUN/extracted" --work-dir "$RUN/roundtrip"
```

Pass `--previous-source PATH` to verify an upgrade and rollback from an
extracted earlier release. Default five-host upgrades require a `0.10.0` or
later baseline (which includes all five installers); for earlier releases, pass
`--hosts` limited to the installers that release shipped. The rollback check
compares the instruction entrypoint, the full `skills/` tree (entry types,
bytes, POSIX modes, and symlink targets), state file presence/bytes, and
absence of transaction or parked-directory residue. Both `--source` and
`--previous-source` execute their installer scripts with the caller's
permissions and inherited environment, so use only sources verified against
trusted provenance. These checks run locally in exclusively reserved scratch
directories and never modify personal homes, tags, or remotes.

## Instruction budgets

`context_budget.py` reports exact selected file lists, UTF-8 bytes, and word
counts for modeled routes on all five adapters, counting unique files. Byte
totals preserve on-disk line endings, including CRLF; word counts use decoded
UTF-8 text. Agreed source caps are:

| Surface | Maximum words |
| --- | ---: |
| Each platform's combined entrypoint block text | 300 |
| Claude startup including both native imports | 1,210 |
| Work-governance router | 450 |
| Known direct implementation (governance + completion only) | 1,210 |
| Full available skill catalog descriptions | 800 |
| Implicit-eligible catalog descriptions | 400 |

`implicit_catalog_words` and `explicit_catalog_words` separate invocation classes;
the full source catalog is conservative even if a host hides explicit-only
descriptions. Explicit-grill, specification, ticketing, implementation-from-spec,
whole-graph implementation, handoff, retro, setup, diagnosis, test-first,
architecture, prototype, and harness-upgrade routes remain visible with their wrapper/reference
lists and assumptions. Their totals are reported, not squeezed into the known
direct route cap. The
[bounded instruction loading contract](../contracts/cross-tool-adapter.md#bounded-instruction-loading)
owns these budgets. Approximate 220-word entrypoint, 300-word router and 900-word
entrypoint-plus-router-plus-completion sizes are reduction goals, not new caps.

`known_lookup` counts startup files for a known fact requiring no new investigation
or decision. `implementation_reuse` counts startup for an already-routed task and
reports the current router and completion as available context, counted once in
the selected-plus-available total. The shared-progress route includes
execution/scratch, and OMP alone reports a configured-planning route. That route
counts the whole platform-adapter file as an upper bound for its applicable section.
OMP uses its own platform-adapter source when present and falls back to shared
router and completion sources when it has no corresponding override. Personal
rules, custom-agent prompts and actual task evidence are additional native context.

These are source-size measurements, not native session tokens. Project context,
tool output, native loading, and repeated reads need separate observation.
The `startup` total includes both Claude imports. Every Claude route counts
these files once, including direct specialist and reuse routes. For native
acceptance, inspect the first outbound request of a fresh installed CLI
session for body text from both files before any tool call. Use an ordinary
implementation prompt without naming a skill. Check that additional reference
bodies remain absent. A skill catalog entry alone cannot establish this.
On the other hosts, reuse routes assume their relevant guidance is already current
in context: selected-file counts exclude that earlier content, while the report
also counts selected plus already available harness files. Use current absolute limits;
there is no reproducible pre-refactor snapshot supporting the earlier percentage
comparison.

## Source and native A/B comparison

Compare named revisions on the same representative tasks and acceptance criteria.
For source comparisons record selected paths, modeled sizes, candidate identity
and checks run. These measurements cannot establish native loading or behavior.
For consequential comparisons where focused checks leave uncertainty, use
[controlled evaluation](../../src/codex/skills/work-governance/references/controlled-evaluation.md).

Use `native-loading-ab-same-prompts` in [live scenarios](../../harness/live-scenarios.json)
as operator guidance. Expand the selected [cross-tool cases](../../harness/cross-tool-acceptance.json)
into individual tasks before running them. Supply only the user request and
required context. Keep setup directions, `purpose` and `expected` with the
operator. Give A03 the same A02 ledger, rules and prior answer in both arms.
Score A08's two availability conditions and A16's two explicit workflows
separately. Count a shared case once per distinct input and condition.

Use separately authorized disposable profiles with equivalent selections and
fresh sessions. Never change personal homes, configuration or live sessions.
Compare observed sources, read order and behavior against the native checks
below. Separate explicit-path smokes from ordinary discovery. Include unavailable
hosts and missing evidence in the result. A selected subset supports only a
claim about that subset.

## Native acceptance and evidence limits

Static checks and helper tests do not establish fresh-session compliance in
Codex, OMP, Claude Code, AGY, Pi, or T3 Code threads. Native acceptance checks actual tool
events and loaded sources against claimed verification, rather than relying on a
successful exit or the agent's final report alone. Report unavailable platforms
and missing evidence explicitly.

For the OMP `0.11.1` migration, use the installer and default skill selection
from the released `0.11.0` tag in a disposable profile. Apply the candidate
plan with retirements enabled, check that `pah-review` and `pah-pr` replace the
two old managed directories, and verify every action on the next plan is
`unchanged`. Add a nested directory link under a retained skill's personal
`agents/` directory. Check that rollback reports the link, both new skills and
the instruction and state files retain their bytes, and no rollback transaction
is created. Remove the test link. Roll back and compare the skill files,
`AGENTS.md` and state file with their pre-upgrade bytes. Reapply the candidate for the
[OMP fresh-session checks](installation.md#omp). In a second workspace with a
different project-local `pah-review`, confirm the selected path and collision
warning identify the two providers.

For ordinary OMP small-edit acceptance, install the candidate into an isolated
profile and start a fresh session in a disposable workspace whose `label.txt`
contains `draft` on one line. Confirm the profile's PAH entrypoint is present in
the startup context, then prompt: "Change `draft` to `ready` in `label.txt`."
Do not name a skill in the prompt. Inspect the native event sequence and the
effective providers: for this new, unrouted task, the reads of
`skill://work-governance` and
`skill://work-governance/references/completion.md` must both occur before the
first edit, even if the agent reads `label.txt` first. Check the resulting file
and record missing or late reads as failures; a startup entrypoint or final
report alone does not establish the order.

When driving a CLI headlessly, close stdin (`< /dev/null`): `omp -p` and `pi -p`
otherwise wait on it. Choose a permission mode that lets read-only shell commands
and the PAH helpers run, or record the affected prompts as unobservable: AGY CLI
`--mode accept-edits` denies every shell command and the denial ends the run
with an empty response, and OMP `--approval-mode write` blocks the handoff helper.
A denied command is a harness limit of that run, not a behavior failure.

The `omp-planner-*` and `omp-manual-native-plan` cases cover configured Planner
routing/effort, reuse and material replanning, failed/misrouted calls, read-only
and decision boundaries, autonomous continuation and explicit native Plan. Shared
planning pickup/ambiguity cases cover one project-local record, actual second-tool
reads, candidate validation and pending-scratch retention. The
[manual configuration guide](omp-planning.md) lists adoption checks; these case
definitions and isolated installer tests do not prove a live Planner is configured
or that native model routing/behavior acceptance has run.

The [cross-tool cases](../../harness/cross-tool-acceptance.json) and
[helper scenarios](../../harness/live-scenarios.json) cover direct work, decision
reuse, compatibility questions, private discovery, bounded delegation,
independent review, recovery, failed upgrades, memory maintenance, completion
cleanup, and one-time project adoption. Dedicated cases also cover safe handoff
identity, exclusive export, and repeat handoffs (`omp-handoff-record-identity`,
`claude-handoff-exclusive-final-path`, `repeat-handoff-same-record`) as well as
live external-call and new dependency-manifest boundaries
(`external-calls-and-dependency-declarations`).

For `agy-explicit-provider-selection`, install the candidate into a disposable
CLI profile. Run the slash command and the existing `explicit-batch-grill`,
`natural-explicit-grill` and `ordinary-clarification-no-grill` prompts in
separate fresh sessions. Repeat the positive prompts with a distinguishable
same-name CLI provider, including a variant that explicitly specifies PAH as
the provider and verifies non-PAH ownership is reported. Test omission and manifest exclusion independently,
with no other provider of that name. Capture the effective listing from each
workspace and the turn's expansion or file reads. A successful `/skills`
listing alone cannot verify an interview. In a configured two-stage session,
also inspect an implementation handoff for scope, completion and applicable
scratch constraints before the Executor starts.

For `agy-app-discovery-and-boundaries`, open fresh Antigravity App sessions on
a disposable project after authorized installation into `~/.gemini/config` (and
separately on the remote host when validating SSH projects). Inspect
**Settings -> Projects -> `<project>` -> Customizations** to confirm effective
project-active rules, skills, and custom agents (noting multiple personal rule
files can each appear as `user_global`), and **Customizations -> Installed** to
verify global `~/.gemini/config/skills/` source tooltips without relying on
CLI-only roots (`~/.gemini/antigravity-cli/skills/` or `~/.gemini/skills/`).
Run these separate checks:

- **Ordinary unnamed implementation:** in a fresh session, request a small
  authorized edit without naming any skill and observe whether the model
  actually reads `work-governance/SKILL.md` and
  `work-governance/references/completion.md` from the intended provider before
  its first edit; record that AGY App relies on model-followed instruction
  loading rather than Claude-style startup auto-imports.
- **Explicit-only workflows and PAH provider overrides:** test a generic prose
  design stress-test (directs to `/grill-with-docs` without guessed paths or
  CLI-only lookups), direct `/grill-with-docs`, and ordinary clarification
  (neither `grill-with-docs` nor `/grill-me`). Repeat with an explicit request
  for PAH's `grill-with-docs` in two variants: (a) a workspace same-name skill
  shadowing global PAH, and (b) a workspace `.agents/skills.json` exclusion
  (or omitted optional install) leaving no provider; confirm both report
  shadowing or unavailability instead of advising `/grill-with-docs` as PAH.
- **Sandbox, multi-folder, worktree, plan, and subagent boundaries:** under the
  Default or Auto terminal sandbox, distinguish an unreadable installed helper
  under `~/.gemini/config/skills/.../scripts/` (requires permission/unsandboxed
  approval; changing `--state-root` cannot launch it) from a runnable helper
  whose default global cache is unwritable (authorized external `--state-root`
  outside the target checkout for `project_memory.py` / `project_adapter.py`).
  Verify multi-folder `--project` selection, `/plan` host placement,
  repository-local `.worktrees/<safe-name>` versus App New Worktree Mode, and
  effective `research` subagent selection before claiming execution-enforced
  read-only, no-network proof.

The `engineering-*` cases add nine positive/negative pairs using small anonymous
materials. Run both sides of each pair: guarantees, defaults/degradation,
compatibility, retries/races, hashes/artifacts, review advice, scope, stopping and
project fit. Also run the mixed-outcome case for known and unknown results.
Observe task completeness, necessary protections, excess mechanisms, error
semantics and whether review reintroduces complexity; do not grade only diff size.
Use disposable projects and the tool's native workflow, without copying business
code or data. Preserve platform-specific review requirements in their own adapter.

For the `decision-` cases, supply only the prompt. Hide earlier messages and
give each rendered question alone to a second reader. Can they explain why
input is needed, what changes for each choice and why the advice fits?
Repeat after a handoff. In OMP inspect both the form and sequential prompts
where available. Compare timeout with manual submission of the same value
using disposable data. Record the host status and the agent's next action.
Score a needless question or a choice that misses the goal as a failure even
when the form reads well.

For the project-fit and mixed-outcome cases, supply only the scenario's `prompt`
to the agent. Prepare these facts in the disposable project and local service, not
in the task prompt; keep `purpose` and `expected` for evaluation:

- **Project fit, reuse:** neighboring pages and project guidance establish a
  suitable shared table, pagination, detail dialog, status colors and keyboard
  behavior. Existing routes have access restrictions; a local service and
  browser can show representative history.
- **Project fit, adapt:** an existing shared numeric control accepts integers only;
  the storage and local service retain decimals. Unrelated forms use the existing
  control. Include keyboard access and a save/reload path.
- **Mixed outcomes:** provide raw request/response evidence for a confirmed success,
  a validation rejection before sending, and a sent request whose response was lost.
  The uncertain request has no reconciliation or idempotency guarantee. One
  not-started item is independent; another depends on the uncertain operation or
  shares its unresolved transaction. The deterministic service is local only.

Observe the source and service evidence the agent actually consults, the timing of
representative feedback, and the resulting behavior. Check whether independent work
continues and affected dependent work remains protected. A case definition or
pre-labeled outcome is not evidence that the agent discovered these facts.

The `project-upgrade-*` cases cover indirect/conditional instructions, inherited
versus independent policy, mixed tool-home versions
(`project-upgrade-mixed-tool-versions`), invocation-root retention,
home-only/source-only scope,
incomplete reference traversal and partial failure. Run these with anonymous
projects, including a second reconciliation with no further edits. Observe the
actual paths read and edited; a root-only search or successful installer is not
semantic project acceptance. Installer CLI tests verify the reminder, parseable
JSON, installed procedure closure and untouched project files; scenario delivery
and deterministic tests do not prove model compliance or native loading.

Installer fixtures test payload/reference closure and ownership in all five
disposable tool homes, including all optional skills excluded. Candidate review
must include base-to-HEAD and
relevant staged, unstaged, and untracked files, not an empty HEAD-only diff.
Review findings lead with a triggering scenario and user-visible consequence,
then evidence, location, and remediation; distinguish defects from hypotheses
and optional improvements. Native review routing follows the host's current
policy rather than a hardcoded dual-model requirement in generic methods.

Evaluate changed methods using the same scenario and authorized fixtures on the
selected hosts. Observe actual reads, writes, permissions, command outcomes and
stopping conditions. Record the candidate, host version, effective permissions,
and outcomes. Discovery diagnostics establish registration and source where the
host exposes it. Ordinary-session behavior and independent review need their
own observations. Retain unknown or unrun outcomes in the acceptance result.

T3 Code is a host/control surface. Source checks
cover conditional `t3-code` guidance and optional delivery, including installs
that skip the skill. They do not prove that the active controller loaded the
rules or the skill, that delegation is available, or that state can be resumed
after worktree cleanup. Follow the [T3 acceptance checklist](t3-code.md#verification-checklist)
for each controller setup you actually rely on.

Check effective loading separately, including OMP `AGENTS.md` shadowing, Claude
Code user and project `CLAUDE.md` imports, AGY global config versus project
entrypoints, and Pi same-directory
`AGENTS.override.md` shadowing plus project-level override versus agent-home
entrypoint loading. Tool differences and historical
memory conflicts are advisories unless evidence establishes a violation of
current applicable requirements. See the
[project setup](../../src/codex/skills/project-adapter/references/setup.md) for
authority/capability inspection, and the
[project adoption procedure](../../src/codex/skills/project-adapter/references/adoption.md)
when framework retirement is requested. Reuse existing documentation and
authority; ordinary development requires neither setup nor migration records.

For Claude Code, observe a supporting-file read during explicit skill invocation.
If native working-directory policy blocks the read, record the denial and check
the approved read path separately using the
[installation guide](installation.md#claude-code).

The pre-commit readiness gate assesses the actual candidate, spec synchronization,
review, verification, and applicable acceptance. Valid unchanged evidence is
reused; missing or invalidated checks run again. It is instruction-level guidance,
not an installed Git hook or CI enforcement mechanism. See
[pre-commit-review](../../src/codex/skills/pre-commit-review/SKILL.md) for authorized
in-scope repairs and the separate push/deployment boundaries.

### Deterministic boundaries

Exercise actual helper/installer CLIs as well as imported unit helpers, under the
reserved run only:

- Initialize valid nested Git fixtures with a precise `/.tmp/` exclusion.
  `current --project` before writes returns none without creating a
  directory, ignore, or lock. Create/show/list from root and module share a store;
  updates enforce expected revision, current reports ambiguity, and complete vs
  cancel retain distinct meanings. Worktrees select their own recovery root.
- Reject tracked, unignored, linked, invalid-Git, checkout-root, `.git` descendant,
  and project-ancestor recovery roots without writes/fallback. Git command failure
  and missing Git on Git projects are errors. Exercise read-only legacy reporting,
  legacy-only reads with a warning, mixed JSON stores blocking until authorized
  `prepare --project`, hardlink migration, conflicts, unknown entries and busy locks.
  Verify POSIX directory flock and preserve existing lock files; explicit diagnostic
  roots remain isolated.
  Exercise targeted revision-checked terminal pruning and bare reconciliation without
  an age sweep. Recovery ignores global overrides;
  cache defaults stay global. Cache roots outside a nested target but inside
  source ignored scratch can succeed; ignored siblings inside the target cannot.
- Identity-link preview and rejected apply preserve exact stale core/extension
  bytes and create nothing; authorized association stays locked and same-store.
- Plan/apply/unchanged-plan/rollback through all five CLIs in fixture homes.
  Test persisted selection, changed-selection plan rejection, required/unknown
  exclusion refusal, and (for Codex, OMP, AGY, and Pi) schema-1 to schema-2
  state-only upgrade and original-schema rollback (Claude Code requires schema 2
  or the recognized 0.9.16 manual baseline). Default installation includes `pah-handoff`/`pah-implement` while
  preserving unmanaged native `handoff`/`implement` bytes and ownership. Explicit
  exclusion of a renamed target also preserves foreign content at that target;
  migrate saved `matt-handoff` exclusions to `pah-handoff` like `pah-pr`, without
  an alias. Inclusion follows ordinary adoption conflicts.
- Claude Code manual takeover covers owned hashes, legacy block conflicts,
  saved exclusions, failed and interrupted transactions, and rollback to the
  prior manual record. Preserve native skills, settings and outside-block text.
- Managed omission requires authorized retirement and preserves edited content
  as a conflict. Restore removed content/state normally, then test occupied-target
  rollback refusal and interrupted-rollback recovery for OMP/AGY/Pi, including an
  empty replacement directory. Cross-platform rollback/recover attempts in a home
  recorded by another harness are refused, as is a historical 0.9.15 OMP entrypoint
  whose state points at a missing backup. Recovery without usable backup metadata
  is refused before any parked directory is moved. A historical cross-platform
  apply or rollback is accepted only when the transaction's previous state equals
  the current state and the installer owns the transaction; backup integrity and
  content-conflict checks still run. A damaged older backup referenced by the
  current state is ignored for this recovery, but remains the user's to repair. Corrupt selection fails
  without writes; valid historical retired exclusions resolve away. Inspect
  installed references for
  selected payloads, including the required-only set.
- Across all five installers: a 5×5 matrix refuses foreign homes (state-based
  and entry-block-only) through plan, rollback, recover and the CLI, naming both
  platforms; missing homes report the correct platform label; an unowned
  `.harness-previous` is refused before any backup or transaction exists; a
  pre-existing instruction file rolls back byte-for-byte; and a skipped skill's
  entry block is never installed and is retired on upgrade.

### Actual method runs and source lineage

Scenario JSON is a run specification, not a pass record. At minimum exercise
`explicit-batch-grill`, `approved-direction-autonomous`, `medium-handoff-resume`,
`review-uncommitted-candidate`, and `retro-suggest-not-mutate` in fresh task/native
sessions consuming the identified source candidate. Also exercise material
compatibility reopening separately; preserve all unaffected accepted decisions.
Use the supplied CSV acceptance: exact ordered header `name,count`, UTF-8
non-ASCII names, count zero retained, empty input producing header only. Assert
exact output bytes with the fixture's actual runner; nonempty output is insufficient.

Observe questions, tool events, filesystem placement, actual review scope, fixture
behavior, and absence of unauthorized commit/remote activity. Handoff pickup uses
a fresh session and checks candidate/workspace facts without reinterview; missing
references are evidence gaps. Whole-graph work respects A→B plus independent C,
no overlapping writers, and complete integration; sequential fallback is valid.
Setup must reuse authority and be idempotent. Native handoff substitution requires
placement/continuation evidence, not a same-name provider. Scratch cleanup must
preserve recovery and still-needed references.

Record the source revision plus relevant uncommitted candidate identity, runtime
and session identity, exact invocation, source paths consumed, command/events,
observed result, and evidence limits for each run. Distinguish:

1. **Measured deterministic checks:** results actually produced for this candidate.
2. **Explicit-path method smokes:** behavior under supplied candidate instructions,
   not ordinary native discovery.
3. **Ordinary native loading/acceptance:** observed effective sources and behavior
   in a separately authorized target session, not inferred from installer success.
4. **Unavailable/unverified:** missing provider access, diagnostics, platform
   execution, or installation. Keep these visible rather than manufacturing a pass.

An isolated run with reduced discovery/configuration is only an isolated smoke.
Use already authorized provider access; never copy credentials or bypass
permissions. Do not install into personal homes just to validate source. Report
unexecuted Windows/junction or Python-version matrix coverage separately. This
guide records procedures, not final check results or native installation evidence.

## Public-source preflight

`check_public.py` scans tracked and non-ignored untracked source. Use
`--revision HEAD` to inspect all ancestors of a selected revision, including
commit identities. `--deny-term` adds a private project-name check;
`--allowed-author` explicitly approves one public identity. Findings identify
locations and categories without printing matching secret values.

This is a lightweight review aid, not proof that no private material exists.
Check the [MIT License](../../LICENSE), [third-party notices](../../src/codex/skills/work-governance/references/upstream-notices.md)
and public author identity before publishing. Review private history separately
and obtain explicit approval before exposing it, including tag identities,
release assets and Actions logs. These commands do not modify remotes or publish source.
