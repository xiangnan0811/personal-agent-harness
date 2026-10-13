# Source Validation and Native Acceptance

[Documentation index](../README.md) · [Root README](../../README.md)

## Local checks and CI

Run from the source checkout with Python 3.11+ and Git available. The programs
use the standard library and report failure when they cannot run.

Linux/macOS:

```sh
python3 scripts/verify_static.py
python3 scripts/sync_manifests.py --check
python3 -m unittest discover -s tests
python3 scripts/context_budget.py
python3 scripts/check_public.py
git diff --check
```

Windows PowerShell:

```powershell
python scripts/verify_static.py
python scripts/sync_manifests.py --check
python -m unittest discover -s tests
python scripts/context_budget.py
python scripts/check_public.py
git diff --check
```

The [CI workflow](../../.github/workflows/validate.yml) runs these checks on Linux
and Windows with Python 3.11 and 3.13, then verifies that the checkout remains
unmodified. Its configured matrix is separate from evidence of a particular run.

Private-state test fixtures require temporary storage outside Git repositories.
Do not redirect the suite's `TMPDIR`, `TEMP`, or `TMP` into this checkout; those
paths trigger the helpers' repository-state protection.

`verify_static.py` checks source ownership and behavioral contracts, including
shared platform entrypoint rules and installed Markdown references.
`sync_manifests.py --check` checks that Grok and OMP carry the same managed skill
list as the canonical Codex manifest; `--write` propagates changes to that list.

The installers share one platform-neutral primitive layer. Grok and OMP load
`scripts/install_codex.py` through `BASE_MODULE_NAME`; this is a deliberate,
tested dependency for paths, locking, atomic writes, and backups. A missing or
renamed base is reported explicitly. Keep that dependency when distributing
installer source.

## Instruction budgets

`context_budget.py` reports selected file lists, UTF-8 bytes, and word counts
for modeled routes on all three adapters. It includes extracted completion rules
and reports skill catalog names and descriptions separately. The contract caps
the always-on catalog and each platform's combined always-on blocks at 250 words.
Other ownership and route budgets are in the
[bounded instruction loading contract](../contracts/cross-tool-adapter.md#bounded-instruction-loading).

These are source-size measurements, not native session tokens. Project context,
tool output, native loading, and repeated reads need separate observation.
Reuse routes assume the completion reference is already current in context:
selected-file counts exclude that earlier content, while the report also counts
selected plus already available harness files. Use current absolute limits;
there is no reproducible pre-refactor snapshot supporting the earlier percentage
comparison.

## Native acceptance and evidence limits

Static checks and helper tests do not establish fresh-session compliance in
Codex, Grok, or OMP. Native acceptance checks actual tool events and loaded
sources against claimed verification, rather than relying on a successful exit
or the agent's final report alone. Report unavailable platforms and missing
evidence explicitly.

The [cross-tool cases](../../harness/cross-tool-acceptance.json) and
[helper scenarios](../../harness/live-scenarios.json) cover direct work, decision
reuse, compatibility questions, private discovery, bounded delegation,
independent review, recovery, failed upgrades, memory maintenance, completion
cleanup, and one-time project adoption.

The `engineering-*` cases add eight positive/negative pairs using small anonymous
materials. Run both sides of each pair: guarantees, defaults/degradation,
compatibility, retries/races, hashes/artifacts, review advice, scope and stopping.
Observe task completeness, necessary protections, excess mechanisms, error
semantics and whether review reintroduces complexity; do not grade only diff size.
Use disposable projects and the tool's native workflow, without copying business
code or data. Preserve platform-specific review requirements in their own adapter.

The installation tests verify byte-identical shared completion rules and the
common entrypoint principle in disposable Codex, Grok and OMP homes, with native
review requirements confined to their adapter. These checks prove rule delivery
and case coverage, not GPT behavior improvement. Source changes alone do not
upgrade consumers; native runs follow a separately authorized upgrade.
Claude Code uses the same rules and cases, but this repository has no Claude
installer and does not automatically update existing Claude sessions.

Check effective loading separately, including Grok user rules versus always-applied
workspace rules and OMP `AGENTS.md` shadowing. Tool differences and historical
memory conflicts are advisories unless evidence establishes a violation of
current applicable requirements. See the
[project adoption procedure](../../src/codex/skills/project-adapter/references/adoption.md)
for inventory and fresh-session acceptance. Reuse existing documentation and
authority; ordinary development does not require migration records.

The pre-commit readiness gate assesses the actual candidate, spec synchronization,
review, verification, and applicable acceptance. Valid unchanged evidence is
reused; missing or invalidated checks run again. It is instruction-level guidance,
not an installed Git hook or CI enforcement mechanism. See
[pre-commit-review](../../src/codex/skills/pre-commit-review/SKILL.md) for authorized
in-scope repairs and the separate push/deployment boundaries.

## Public-source preflight

`check_public.py` scans tracked and non-ignored untracked source. Use
`--revision HEAD` to inspect all ancestors of a selected revision, including
commit identities. `--deny-term` adds a private project-name check;
`--allowed-author` explicitly approves one public identity. Findings identify
locations and categories without printing matching secret values.

This is a lightweight review aid, not proof that no private material exists.
Publishing reusable source does not authorize publishing existing private Git
history. Preserve private history and independently review any sanitized snapshot
selected for publication. A license and approved public author identity must be
decided first; this checkout has no public license yet. These commands do not
modify remotes or publish source.
