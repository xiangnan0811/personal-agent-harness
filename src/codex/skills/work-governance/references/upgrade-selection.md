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

Inspect project impact and the installation plan before writes. Preserve local
edits and rollback, apply the selected source to the authorized tool home, then
reconcile project guidance against the successfully delivered source and verify
both scopes. If delivery fails, do not make project guidance depend on the failed
candidate. Report partial results if project reconciliation fails after delivery.
Installer rollback restores only managed home content; project edits have their
own pre-edit baseline and must be reconciled with any restored version.

Codex/Grok/OMP/AGY retain their existing plan/apply interfaces. Claude Code, DSH and
other hosts use observed supported delivery routes or explicitly labeled manual
consumption; see [tool coverage](../../project-adapter/references/tool-coverage.md).
No new installer, guessed configuration key or native-loading claim is implied.
These are agent procedures; the installers do not analyze or rewrite project files.

Source edits alone do not authorize installing upgrades or changing consumer
projects. The user chooses the target projects, platforms and upgrade timing;
finding other consumers never authorizes a cross-project sweep.
