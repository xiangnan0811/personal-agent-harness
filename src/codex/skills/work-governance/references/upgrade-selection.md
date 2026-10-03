# Harness upgrade selection

Load this only when the user requests a harness upgrade.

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
Inspect the installation plan, preserve local edits and rollback, apply the
selected source, then verify installed content. Adapt project-owned shared
contracts only when separately authorized for that project. Source changes
explicitly authorized in this request may be applied
as a local overlay, clearly distinguished from the released baseline. This is
an agent workflow, not an automatic updater or a new installer CLI option.

Source edits alone do not authorize installing upgrades or changing consumer
projects. The user chooses the target projects, platforms and upgrade timing.
