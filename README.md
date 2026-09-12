# Personal Agent Harness

Personal, tool-neutral workflow rules with small platform adapters. The source
repository is separate from every business repository and from each platform's
runtime directory.

The current release manages only:

- the generic `work-governance`, `project-adapter`, `project-memory`,
  `grill-with-docs`, `bounded-subagent-orchestration`, and
  `independent-review`, and `pre-commit-review` skills;
- the temporary `trellis-requirement-routing` compatibility adapter;
- two marked blocks in the Codex user `AGENTS.md` file.

`work-governance` includes a standard-library helper for minimal cross-session
recovery state. The data stays under the user's stable local state directory
(`~/.local/state` by default), never under a project repository or the versioned
source, and completed records expire after seven days.

`project-memory` provides bounded two-stage retrieval. Its private topic index
stores only project keys and pointers to authoritative repository files, never
document bodies or conversation history. A project index is limited to 128
entries and 128 KiB. Searches do not write metrics or other state.

`project-adapter` performs bounded read-only discovery for an unfamiliar
repository. It stores only an anonymous project key, relative authority and
build pointers, stack signals, and generated command entrypoints in the user's
private state directory. It never initializes a framework or writes project
files.

The accepted architecture and its tradeoffs are recorded in
[`docs/decisions/0001-private-user-harness.md`](docs/decisions/0001-private-user-harness.md).
The one-time project adoption lifecycle is recorded in
[`docs/decisions/0002-one-time-project-adoption.md`](docs/decisions/0002-one-time-project-adoption.md).

Cross-tool projects can use the tool-neutral adapter contract in
[`docs/contracts/cross-tool-adapter.md`](docs/contracts/cross-tool-adapter.md)
and its acceptance cases in
[`harness/cross-tool-acceptance.json`](harness/cross-tool-acceptance.json).
These are reference contracts, not additional platform installers. Codex,
Grok Build, Claude Code, and future tools keep their native discovery,
permissions, child-agent, and memory mechanisms separate.

Read-heavy investigation may use a bounded read-only subagent, while all
requirements, decisions, writes, and final verification remain with the main
agent. High-risk changes receive a separate read-only review when the platform
provides an allowed independent reviewer.

Authorized behavior changes also pass a specification synchronization gate:
reuse the project's existing contract, catalog, or guide, update it with focused
regression evidence, and report the spec/checks or an evidence-based no-change
reason. Missing or contradictory required specs/tests prevent completion.
This adds no task journal or framework. The tool-neutral requirements are in
[the adapter contract](docs/contracts/cross-tool-adapter.md#specification-synchronization).

It does not manage Codex configuration, system skills, agents, project files,
secrets, caches, or task history.

The current acceptance set covers direct work, decision reuse, compatibility
questions, private discovery, bounded delegation, independent review,
cross-session recovery, failed-upgrade preservation, in-place memory
maintenance, seven-day completion cleanup, and one-time project adoption.

Project adoption starts with a read-only inventory and a user decision gate.
Migration-only records stay outside the project and are not required for later
normal development. Required and optional platforms, the authority repository,
code targets, and cross-platform inheritance boundaries are declared per
project rather than assumed globally.

## Repository-local worktrees

Version 0.6.0 adds an optional worktree location policy: explicitly create new
worktrees under the owning primary checkout's `.worktrees/<safe-name>`, verify
ignore rules and Git registration, and open the actual directory in the IDE.
Project bans and explicit user paths take precedence. Existing worktrees and
global app settings are not migrated or modified.

For Codex App, add the explicitly created directory as a project and use Local
mode. App-managed Worktree creation is not used when it cannot select that
directory. This is agent guidance, not an override of the App's UI settings.
The installer updates user-level guidance; existing project authorities need
their own narrow adaptation for other platforms. Static checks and Git fixture
tests do not establish fresh-session native platform compliance.

## Validate

Version 0.5.0 adds the pre-commit readiness gate. Commit requests check the exact
candidate, spec synchronization, review, verification, and applicable acceptance.
Completed review and post-repair verification are reused when the candidate and
conditions are unchanged; only missing or invalidated checks run again. This
is instruction-level governance, not an installed Git hook or CI enforcement.
Version 0.5.1 clarifies that a commit request includes necessary in-scope
repairs by the main agent: fix findings, rerun affected checks, and continue
without routine approval questions. Never ignore failures or bypass hooks.
Read-only reviewers return findings to the main agent; their restrictions do
not stop authorized repairs. The gate alone does not authorize unrelated
changes, independently restricted operations, pushes, or deployment.

Python 3.11 or newer and Git are required for the complete validation set.
The helpers use only the standard library. Current local acceptance is on
Windows; other operating systems and coding tools need their own native checks.

```powershell
python scripts/verify_static.py
python -m unittest discover -s tests -v
```

## Install for Codex

For an upgrade request without a version, the agent selects the latest stable
upstream tag by Semantic Version order, excluding prereleases. An explicit
version overrides this default. Verify the tag and commit before running the
installer from that source; do not assume the current checkout is latest.
Project guidance follows this policy instead of pinning a release. The installer
itself remains source-local: it does not fetch or choose releases. Report a tag
and manifest version mismatch without rewriting the release. Authorized local
source changes are identified separately as an overlay, not a released version.

Always inspect a plan before applying it:

```powershell
python scripts/install_codex.py plan --codex-home "$HOME\.codex" --show-diff
python scripts/install_codex.py apply --codex-home "$HOME\.codex" --expected-plan <plan-id>
```

The installer validates the complete manifest and Semantic Version before it
inspects managed sources. Applying an older candidate over a newer installed
release is refused; the recorded rollback command remains the supported way to
restore the preceding release.

The first adoption of an already existing managed target also requires
`--adopt-existing`. Later local changes to managed content are treated as a
conflict and are not overwritten.

## Design boundary

Individual habits and experience come first. Shared defaults should reduce
repeated explanation, not impose a workflow. Keep personal configuration and
runtime records outside this source repository. There is no plugin marketplace,
automatic update service, or multi-user configuration center planned for the
foreseeable future. This release adds no unified cross-tool runtime or mandatory
migration lifecycle. Safety checks for explicitly requested project adoption
remain unchanged; ordinary development does not require adoption.

## Upgrade, recovery, and moved projects

- A plan includes retired directories and marked blocks. Their removal requires
  `--allow-removals` as well as the matching `--expected-plan`. Modified retired
  content is never removed automatically. Overlapping, excluded, reserved, and
  non-canonical manifest targets are rejected before installation.
- Mutating installer commands hold an OS lock. A persistent transaction record
  blocks another apply or rollback after an interrupted operation. Run
  `python scripts/install_codex.py recover --codex-home <home>` to restore the
  pre-operation managed content, then inspect a fresh plan. Recovery refuses
  unexpected managed edits. It does not modify text outside managed blocks.
- New backups validate metadata and directory digests before restoring and
  verify outputs afterward. Legacy v1/v2 backups remain readable but do not
  provide the new integrity guarantee. Digests detect accidental corruption,
  not deliberate tampering by an actor who controls the entire private store.
- An unchanged apply does not replace the last useful rollback point.
- The project adapter recognizes a single pre-remote root-commit profile after
  adding `origin`; conflicting candidates are not silently combined. Existing
  path-derived memory and recovery keys remain compatible.
- To associate a moved project's records explicitly, run the installed
  `skills/work-governance/scripts/link_identity.py` with `--kind memory`,
  `--kind work-state`, or `--kind adapter`, `--project <new-path>`, and
  `--previous-key <old-key>`. The default operation is a read-only preview.
  The old key is available in the existing index filename, profile, or work
  record; an old directory need not still exist.
  Apply that association using `--apply --expected-key <preview-project-key>`.
  It records one bounded local alias, never moves or copies record bodies, and
  refuses an occupied destination. Stores are separate and linked individually;
  there is no automatic cross-store migration. Normal helper commands resolve
  the association without changing the project's files.

## Preparing a public snapshot

`python scripts/check_public.py` scans tracked and non-ignored untracked source.
`python scripts/check_public.py --revision HEAD` also checks all ancestors of
the selected revision, including commit identities. `--deny-term` adds a private
project-name check; `--allowed-author` explicitly approves one public identity.
The checker reports locations and categories, not matching secret values. It
is a lightweight review aid, not proof that no private material exists.

Keep private history unchanged and prepare an independently reviewed, sanitized
snapshot for a future public repository. A license and the intended public
author identity must be decided before publication. This checkout has no public
license yet; no remote or publication is performed by these commands.
