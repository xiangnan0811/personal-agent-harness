# Release

Discover how the project releases from its release docs, configuration, tags and
history, without asking; ask only when they conflict or are absent. A project
with no release concept ends at `merged`: say so.

Gate: the project's post-merge checks for the exact merged SHA are terminal
success before any tag, release or release-PR merge. Pending or absent is not
green; a check that appears late (such as on a release PR) is waited for.

Release-tool projects (release-please or similar): the tool's release PR is a
delivery of its own. Resolve it by identity, verify it carries only the version
and changelog change for the delivered work, then run [merge](merge.md) for it.
Do not tag by hand. A release PR the request does not cover (for example a
docs-only one the user chose not to release) is not merged; report it.

Manual-tag projects: follow the project's version rule and route. Release
preparation goes through a PR unless the project contract allows a direct push to
the base and the request names it. After the checks pass on that exact SHA, make
an annotated tag at it, push only that tag, and create the release from the
project's notes with the tag verified.

Verify the release exists with its notes and that the tag resolves to the
verified SHA. Run the project's own artifact checks (archives, image digests,
signatures, install) or report them `not-run`; local checks, CI, artifacts and
installs are separate layers. Wait for release-triggered workflows the project
names. A wait that times out is `not-run`: rerun the same run once its
prerequisite finishes; never bypass it. Stop at `released`.
