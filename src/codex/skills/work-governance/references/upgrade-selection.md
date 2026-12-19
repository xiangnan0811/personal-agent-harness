# Harness installation and upgrade

Load for a requested harness installation or upgrade. Read this procedure from
the selected source as well as any already loaded guidance: an old installed
copy may lack migrations. Capture the invoking consumer project before changing
cwd to the harness source. Source checkout and consumer project are distinct.

## Select the source

When the request has no version, resolve the latest stable release from the
configured upstream tags using Semantic Version order (optional `v` prefix;
exclude prereleases). An explicit user version takes precedence. Verify the
selected tag and commit against the source before planning installation; never
equate a stale checkout or untagged main with the latest release. If upstream
cannot be verified or no stable tag exists, report the unresolved selection
rather than guessing. Do not downgrade implicitly.

Project instructions track this selection policy, not a fixed release number.
Keep the resolved tag, commit, and manifest version in execution evidence;
report mismatches rather than silently rewriting the upstream manifest.
Source changes explicitly authorized in this request may be applied as a local
overlay, clearly distinguished from the released baseline.

## Reconcile both installation and project

Follow [project reconciliation](project-upgrade.md) before declaring installation
or upgrade complete, including when the installer plan is entirely unchanged.
An installation/upgrade requested in an identified consumer project includes
updating that project's proven PAH-derived guidance unless the user limits scope
to the tool home. Preserve independent project decisions; ask only about unresolved
material conflicts. Do not require a second setup/adoption request for this work.

Inspect project impact and the installation plan before writes. Even for a
home-only install or upgrade, apply [completion](completion.md#engineering-judgment)
before applying the plan: compare the proposed default with current use. If it
adds an operator step, explain the change and consequence for the user's decision
and pause only the affected work. Unchanged requirements need no new approval.

Preserve local edits and rollback, apply the selected source to the authorized tool home, then
reconcile project guidance against the successfully delivered source and verify
both scopes. If delivery fails, do not make project guidance depend on the failed
candidate. Report partial results if project reconciliation fails after delivery.
Installer rollback restores only managed home content; project edits have their
own pre-edit baseline and must be reconciled with any restored version.

Codex, OMP, Claude Code, AGY and Pi use their explicit home installer interfaces.
Verify effective loading using [tool coverage](../../project-adapter/references/tool-coverage.md).
Label manual consumption separately from native loading.
These are agent procedures; the installers do not analyze or rewrite project files.

For changed skill names, inspect the plan and use the legacy entrypoint map for
project references. Shared project instructions such as `AGENTS.md` are read by
every tool the project uses. Before renaming skill or command references there,
check the PAH version in each other tool home the project relies on (its
`.personal-agent-harness-state.json`); if any still has the old names, recommend
upgrading those homes together and keep the shared references unchanged until
the user decides, reporting the mismatch as unresolved. Required review moves from `independent-review` or PAH
`code-review` to `pah-review`. An old optional review exclusion expires.
A saved `pr` exclusion carries over to `pah-pr`. A saved exclusion of both old implementation
entrypoints keeps `pah-implement` excluded. Explicit selections override saved
choices. Confirm planned removals with the existing `--allow-removals` option
and verify the actual provider after delivery.

Source edits alone do not authorize installing upgrades or changing consumer
projects. The user chooses the target projects, platforms and upgrade timing;
finding other consumers never authorizes a cross-project sweep.
