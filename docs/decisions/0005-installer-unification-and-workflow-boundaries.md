# Installer Unification Plan and 0.11.5–0.11.6 Boundaries

- Status: accepted for the 0.11.5–0.11.6 source; full sibling-installer unification deferred until after 0.11.x stabilizes
- Continues [selective skill ownership](0004-selective-skill-ownership.md) and [the implementation basis](0003-implementation-basis.md).

## Context

The 0.11.4 source audit uncovered recurring drift across the five installers and
several workflow boundaries where tightening or unifying behavior involves
user-visible tradeoffs. Most fixes shipped in 0.11.5 and 0.11.6; this record
preserves the remaining deferred unification plan and the rationale for
boundaries that were intentionally kept rather than relaxed.

## Decisions

### Defer full OMP/AGY/Pi installer unification until after 0.11.x stabilizes

In 0.11.5, `install_omp.py`, `install_agy.py`, and `install_pi.py` converged on
`scripts/install_codex.py` for manifest loading and validation (honoring
`repo_root`), home ownership detection, platform labels, backup-root/source
validation, and `--show-diff` rendering, while keeping their own transaction,
rollback, and recovery code.

Converting those three sibling installers into thin wrappers over
`install_codex.py` (matching `install_claude.py`) is the accepted architectural
direction, intentionally deferred until after the 0.11.x line stabilizes so
behavioral changes are not mixed with patch fixes.

When that unification runs, it must settle and synchronize these requirements:

- **Interrupted-rollback recovery direction:** sibling installers currently
  complete an interrupted rollback, whereas Codex and Claude Code return to the
  pre-rollback release. The preferred unified direction is completing the
  rollback; whichever direction is finalized, update
  `tests/test_skill_coexistence.py` and the
  [validation guide](../guides/validation.md) together.
- **Preserved platform behavior:** keep `ignored_source_names` (preserving
  user-maintained `agents/` files on OMP, AGY, and Pi while Claude Code still
  shows managed `agents/openai.yaml` removals), legacy schema-1 `metadata.json`
  and `backup_format` 1/2 rollback/recovery compatibility alongside `backup.json`,
  Pi's stderr notices for `AGENTS.override.md` and unmanaged skill adoption,
  historical cross-platform `recover` guards, `BASE_MODULE_NAME = "install_codex.py"`,
  and the existing module entrypoints (`build_plan`, `apply_plan`, `rollback`,
  `recover`, `MANIFEST_PATH`, `_manifest`, `_load_state`,
  `_managed_block_platform`).

### Keep AGY App on slash commands for plain-language explicit workflows

In 0.11.5, Claude Code aligned with AGY CLI by reading an installed
explicit-only skill directly when the user unambiguously requests that workflow
in plain language. AGY App intentionally keeps directing generic prose requests
to `/<skill-name>` instead of reading the global file directly, because an App
session cannot reliably verify global selection or workspace overrides without
risking bypassing user configuration. When the user specifically names PAH as
the provider, AGY App still inspects active workspace customization sources for
higher-priority shadowing or manifest exclusions first and reports shadowing,
unavailability, or unverifiable global selection rather than advising a shadowed
or missing slash command as PAH (see the
[AGY App adapter contract](../contracts/cross-tool-adapter.md#3-native-capabilities-first)).

### Keep linked-worktree handoffs worktree-local

`private_work_state.py` requires the recovery store to stay inside the current
worktree rather than accepting `--state-root` pointing at another checkout of
the same repository. Allowing cross-worktree `--state-root` exports was rejected
because it conflicts with the per-worktree store boundary in the
[cross-tool contract](../contracts/cross-tool-adapter.md#separate-project-local-recovery).
When a host such as T3 Code may remove a linked worktree, pick up the handoff
before cleanup; exporting from the primary checkout applies only when the
primary checkout is the intended context for that export, because the helper
rejects exporting a linked worktree's handoff into another checkout's store
(see [T3 Code host guidance](../guides/t3-code.md)).

### Preserve Windows `local-path` identity separators

Non-Git project keys in `repo_identity.py` retain platform-native separators
instead of normalizing Windows backslashes to forward slashes. The key is
self-consistent on each platform, and changing it would invalidate existing
Windows non-Git caches and recovery records without a migration benefit.

### Retain verified safety and anti-ceremony invariants during refactors

Future installer, recovery, and instruction cleanups must keep:

- `private_work_state.export_handoff` exclusive creation (`O_CREAT | O_EXCL`),
  UTF-8/size checks, and partial-write cleanup;
- `install_codex.py` atomic directory copy/retirement, pre-transaction parked
  directory checks, backup-root/source validation, and `integrity.json` digests;
- `identity_links.py` / `link_identity.py` cycle rejection, preview plus
  `--expected-key` confirmation, and atomic replacement writes;
- anti-ceremony completion clauses (reports are not approval gates; do not
  manufacture specs to satisfy a format; do not rerun reported failures merely
  to reconfirm them; evidence alone creates no automatic hardening obligation).

## Consequences

Patch releases in 0.11.x keep stable rollback semantics while sharing validation
and ownership logic across all five installers. Post-0.11.x unification has an
explicit compatibility checklist instead of relying on temporary audit notes.
