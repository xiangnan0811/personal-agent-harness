# Installation and Recovery

[Documentation index](../README.md) · [Quick install](../../README.md#quick-install)

Run installer commands from the selected harness source checkout. Python 3.11+
is required; all installers use the standard library. Installing guidance into
a tool home is separate from editing this source and requires explicit
authorization for that target.

## Select a release

For an upgrade without a specified version, select the latest stable upstream
tag by Semantic Version order, excluding prereleases. An explicit version
overrides that default. Verify the upstream tag and commit before using that
source; local tags and the current checkout alone do not establish the latest
release. The installer does not fetch or select releases.

Report any tag/manifest version mismatch without rewriting the release.
Authorized local source changes are an overlay, not a released version.

The complete manifest and Semantic Version are validated before managed sources
are inspected. Applying an older candidate over a newer installed release is
refused. Use the recorded rollback command to restore the preceding installation.

## Inspect and apply

Every installation starts with `plan`. Review its actions and replace `PLAN_ID`
with the returned id before running `apply`. All installers require an explicit
home argument; the examples below use conventional locations.

The chosen home must already exist as a normal directory without symlink or
junction components. Initialize the intended tool/profile home, or explicitly
create that directory before planning. The harness does not install the coding
tool or create its home; `plan` reports a platform-specific error for a missing
directory and makes no changes.

- First adoption of an existing managed target also requires `--adopt-existing`.
- Later local changes to managed content are conflicts and are not overwritten.
- Removing retired directories or marked blocks requires `--allow-removals` and
  the matching `--expected-plan`. Modified retired content is never removed
  automatically.
- Overlapping, excluded, reserved, and non-canonical manifest targets are rejected
  before installation. Text outside managed blocks is preserved.

### Codex

The installer copies the shared skills and manages two marked blocks in the
Codex user `AGENTS.md`. It does not manage `config.toml`, system skills, agent
definitions, project files, secrets, caches, or task history.

Linux/macOS:

```sh
python3 scripts/install_codex.py plan --codex-home "$HOME/.codex" --show-diff
python3 scripts/install_codex.py apply --codex-home "$HOME/.codex" --expected-plan PLAN_ID
```

Windows PowerShell:

```powershell
python scripts/install_codex.py plan --codex-home "$HOME\.codex" --show-diff
python scripts/install_codex.py apply --codex-home "$HOME\.codex" --expected-plan PLAN_ID
```

### Grok

Grok loads user skills from `$GROK_HOME/skills` (conventionally `~/.grok/skills`)
and user rules from `$GROK_HOME/rules/*.md`. The installer copies shared skills
and writes `rules/personal-agent-harness.md`. It does not edit `config.toml` or
disable Claude/Cursor compatibility scans. Pass the actual runtime home through
`--grok-home` when it differs from the examples.

Linux/macOS:

```sh
python3 scripts/install_grok.py plan --grok-home "$HOME/.grok"
python3 scripts/install_grok.py apply --grok-home "$HOME/.grok" --expected-plan PLAN_ID
```

Windows PowerShell:

```powershell
python scripts/install_grok.py plan --grok-home "$HOME\.grok"
python scripts/install_grok.py apply --grok-home "$HOME\.grok" --expected-plan PLAN_ID
```

After apply, `grok inspect` can list loaded rule and skill sources. A platform
`--worktree` session does not establish compliance with the repository-local
[worktree procedure](../../src/codex/skills/work-governance/references/repository-worktrees.md).

### OMP

OMP native user context is `$PI_CODING_AGENT_DIR/AGENTS.md`, conventionally
`~/.omp/agent/AGENTS.md`. Skills are discovered one level under
`~/.omp/agent/skills/<name>/SKILL.md`. The installer copies skills and inserts
one marked block into the agent-home `AGENTS.md`. It does not edit `config.yml`,
disable the Codex discovery provider, or delete `~/.codex`.

A named profile uses `--omp-home` pointing at that profile's `agent` directory.

Linux/macOS:

```sh
python3 scripts/install_omp.py plan --omp-home "$HOME/.omp/agent"
python3 scripts/install_omp.py apply --omp-home "$HOME/.omp/agent" --expected-plan PLAN_ID
```

Windows PowerShell:

```powershell
python scripts/install_omp.py plan --omp-home "$HOME\.omp\agent"
python scripts/install_omp.py apply --omp-home "$HOME\.omp\agent" --expected-plan PLAN_ID
```

`/review`, `omp commit`, and `task` with `isolated: true` are candidates only
when they preserve the required candidate scope, authorization, and evidence.
Otherwise use `independent-review`, `pre-commit-review`, and Git. Isolated task
worktrees under `~/.omp/wt` do not meet the repository-local `.worktrees/<safe-name>`
location policy. Tool-specific review orchestration stays in the OMP adapter.

## Rollback and interrupted installation

Mutating installer commands hold an OS lock. An interrupted operation leaves a
persistent transaction record that blocks another apply or rollback. Use
`recover` with the same installer and target home to restore pre-operation
managed content, then inspect a fresh plan. Recovery refuses unexpected managed
edits and does not modify text outside managed blocks.

For Codex on Linux/macOS:

```sh
python3 scripts/install_codex.py recover --codex-home "$HOME/.codex"
python3 scripts/install_codex.py plan --codex-home "$HOME/.codex" --show-diff
```

For a completed installation, `rollback` restores the recorded preceding
installation. An unchanged apply does not replace the last useful rollback point.

```sh
python3 scripts/install_codex.py rollback --codex-home "$HOME/.codex"
```

For Grok or OMP, use `install_grok.py` with `--grok-home` or `install_omp.py`
with `--omp-home`. On Windows use `python` and the matching PowerShell home path.

### Backup protection and compatibility

Installer protection differs across platforms:

- Codex validates exact state fields and records a schema 3 backup with an
  `integrity.json` sidecar binding metadata, actions, and content digests.
- Grok and OMP accept schema 1 state with defaulted collections. Their backups
  carry a format marker and an `integrity.json` sidecar binding metadata and
  content digests.
- Standalone rollback and recovery require the sidecar for current-format
  backups. A missing or damaged sidecar fails closed. Only backups written
  before the format marker keep the legacy compatibility path; legacy v1/v2
  backups do not provide the current integrity guarantee.

Backups validate metadata and directory digests before restoring and verify
outputs afterward. Digests detect accidental corruption, not deliberate
tampering by someone who controls the entire private store. Shared helpers do
not imply identical state validation across installers.

## Private state and moved projects

Private helper stores are separate from installer backups and remain outside
project repositories. Their canonical formats, limits, and read behavior are in
[private work state](../../src/codex/skills/work-governance/references/private-state.md),
[project profiles](../../src/codex/skills/project-adapter/references/private-profile.md),
and [memory retrieval](../../src/codex/skills/project-memory/references/retrieval-policy.md).
An empty or unmatched memory index is not proof that a project has no convention.

An empty index can be seeded from current authority files without scanning task
history. For an installed OMP helper on Linux/macOS:

```sh
python3 "$HOME/.omp/agent/skills/project-memory/scripts/project_memory.py" seed --project REPO
python3 "$HOME/.omp/agent/skills/project-memory/scripts/project_memory.py" seed --project REPO --apply
```

Windows PowerShell:

```powershell
python "$HOME\.omp\agent\skills\project-memory\scripts\project_memory.py" seed --project REPO
python "$HOME\.omp\agent\skills\project-memory\scripts\project_memory.py" seed --project REPO --apply
```

Replace `REPO` with the project path and inspect the seed preview before applying.
For another platform, resolve the helper from its installed skill directory.

To associate a moved project's records, use the installed
`skills/work-governance/scripts/link_identity.py` with `--kind memory`,
`--kind work-state`, or `--kind adapter`, `--project NEW_PATH`, and
`--previous-key OLD_KEY`. The default is a read-only preview. The old key is in
the existing index filename, profile, or work record; the old directory need not
still exist. Apply with `--apply --expected-key PREVIEW_PROJECT_KEY`.

The association records one bounded local alias without moving or copying record
bodies and refuses an occupied destination. Stores are linked individually;
there is no automatic cross-store migration. Memory linking may normalize legacy
source pointers as specified by the retrieval policy. Normal helper commands
resolve the association without modifying project files.

The project adapter recognizes a single pre-remote root-commit profile after
adding `origin`; conflicting candidates are not silently combined. Existing
path-derived memory and recovery keys remain compatible.
