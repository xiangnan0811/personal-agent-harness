# Delivery Chain Ends at Release

- Status: accepted
- Supersedes the "Delivery covers only `to-pr`" section of [0006](0006-explicit-delivery-and-cleanup-methods.md); the rest of 0006 stands.

## Context

0.11.9–0.11.10 shipped `pah-deliver` with only `to-pr`. A real release of PAH
itself, and the delivery practice of two larger projects (squash merges bound to
the verified head, a release tool's second PR, slow post-merge CI, user-ordered
deployment), showed that stopping at the PR left the common work undone and made
the name misleading.

## Decisions

- **The chain is `to-pr`, `to-merge`, `to-release`.** A named endpoint includes
  the earlier stages and caps the request's authority. A bare invocation selects
  `to-release`; the user chose that by invoking the method, since someone with a
  narrower goal can name a narrower endpoint. A project with no release ends at
  `merged`.
- **Deployment is never part of it, and there is no `to-deploy`.** Deployment is
  project-private and user-ordered in every observed case. Post-merge cleanup
  stays in `pah-cleanup`; delivery only reports leftovers.
- **Squash by default, project first.** The project's delivery contract and
  repository settings override the default.
- **Release follows the project.** A release tool's release PR is a second
  merge and is not tagged by hand; a manual-tag project tags only after the exact
  SHA's checks pass. An unrelated release PR is reported, not merged.
- **Problems are repaired, not escalated by default.** A failure at any stage is
  fixed in scope and re-verified on the new SHA; the method stops only when the
  fix is large, authority is missing or the problem cannot be resolved. It waits
  for slow project CI instead of stopping early.
- **The project's artifact and deploy-adjacent checks stay the project's.** The
  method requires them run or reported `not-run`, and encodes no project names.
- **Still no enforcement, hooks, ledger or force-push.** As in 0006, the method
  is operating guidance, not a gate.
