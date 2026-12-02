# Resumable Delivery and Public Read-Only Checks

- Status: accepted
- Amends the authority wording of [0006](0006-explicit-delivery-and-cleanup-methods.md), the stop-on-merged-PR rule of [0007](0007-delivery-chain-ends-at-release.md) and the squash evidence rule of [0008](0008-cleanup-judges-value.md); the rest of each stands.

## Context

Three rules in 0.11.12 stopped work the evidence already settled:

- `pah-deliver` stopped on any merged PR, so a session that ended after the merge
  could not continue to the release.
- `pah-cleanup` proved a squash merge only by a tree-equal commit whose parent is
  the fork point, which fails once the base has advanced with unrelated work, and
  it stopped on the first failed deletion.
- The router treated every live service call as unauthorized, so a plain public
  read-only check of an endpoint needed a question.

## Decisions

- **Delivery resumes from the verified stage.** The candidate comes from the
  user-named PR or the work record. A merged PR whose recorded head matches the
  candidate and whose result is on the intended base continues from its
  post-merge checks; completed mutations are skipped and checks are reused for the
  same SHA. A lookup that fails or matches more than one PR is `not-run`; a PR
  closed without merging stops delivery; a merged or closed PR is never reopened,
  replaced or pushed to. A newer commit needs its own delivery.
- **Tags are reused only when they are exactly right.** A manual tag is created
  only when the name is absent locally and on the remote; an existing one is
  reused only if annotated and peeling to the verified release SHA, otherwise it
  is reported and left in place.
- **Cleanup proves a squash by the merged PR or MR.** Its recorded head must equal
  the tip being judged and its merge result must be reachable from the retained
  ref, which may contain other changes. Without a PR or MR the tree-equal,
  fork-point-parent commit remains the fallback; a failed required lookup keeps
  the branch. The explicit invocation covers the read-only lookup.
- **Cleanup continues past a moved or undeletable target.** That target and what
  depends on it are left and reported; independent verified targets proceed.
- **Public read-only checks proceed.** After confirming the endpoint is read-only
  and that the URL, headers and body carry no project data, a task-relevant
  check needs no question. Credentials, project data transfers, charges and
  external changes still need authorization, mocks or local data are preferred
  when sufficient, and an unavailable environment limits evidence instead of
  prompting a question. `pah-implement` repeats these boundaries itself because a
  direct specialist skips the router.
- **The direct-route word cap rises from 1100 to 1150.** Both the Claude startup
  total and the known-implementation route, which are nearly the same file set.
  The router (450) and entrypoint (300) caps are unchanged. The cost is about a
  hundred tokens per implementation session; the risk is losing the pressure that
  keeps instructions short, so the cap rises only with a recorded reason.
- **Still no enforcement.** This is operating guidance, not a hook or a gate.
