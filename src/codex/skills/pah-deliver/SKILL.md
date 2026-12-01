---
name: pah-deliver
description: "Explicitly deliver an authorized candidate to a named endpoint, starting with to-pr; bind repo, base, head, candidate and effects, and stop on drift."
disable-model-invocation: true
---

# PAH Deliver

Run only for an explicit delivery request naming an endpoint. This version
implements `to-pr`. `to-merge` and `to-release` are designed but not available:
if the request names one, say so; never stop at `to-pr` as if the endpoint were
complete, and do not simulate them with manual Git. Direct, expressly authorized
Git actions remain valid outside this method; it is not a mandatory gate.

## Envelope

The project's delivery contract (branches, commit/PR format, required checks,
review) governs; this method adds candidate binding and stop points. `to-pr`
means: commit, push the verified SHA to the PR head branch, create or update the
PR, and monitor the named checks. The user's request authorizes exactly those
effects; invoking the skill adds nothing. Merge, tag, release, deployment,
force-push and publishing the base branch are excluded.

Resolve the repository, PR base, PR head and candidate (selected content plus
base, or an existing commit/PR). The base is the remote PR base tip, not a
possibly diverged local branch. With no named head, use a dedicated branch
distinct from base. Prefer project defaults over questions; ask only for a
missing target or user-owned effect. A head in another repository (fork) is out
of scope: stop.

## Candidate gate

Inspect base, staged/unstaged/untracked content and unrelated edits. Review
everything that will become public: the proposed diff against base plus any
commits already on the head and not on base (`base..candidate` for an existing
commit); check newly exposed history for secrets, large files and unrelated
changes, naming the command and range used or reporting the gap. For a new
commit apply [pre-commit-review](../pre-commit-review/SKILL.md): `BLOCKED` stops
delivery, `READY` is evidence, not extra permission. For an
existing commit, verify the range read-only; unrelated staged work is not a
blocker. Require candidate-bound review evidence; if absent, run
[pah-review](../pah-review/SKILL.md) when available or stop as a readiness gap.

Commit only the selected candidate (skip if already committed) on the local
branch for the PR head, never on the base branch, protecting unrelated edits and
secrets; then record the SHA and verify its tree and parents contain only the
reviewed content. Do not amend or rewrite history unless named.

## Push and pull request

Before any push, resolve an existing PR for the head once, by repository, base,
head and PR ID. Multiple matches, a PR against another base, or a merged or
closed PR stop the run: do not reopen, replace or push over it. If PR state
cannot be resolved (service unreachable or unauthenticated), stop before pushing
and report `not-run`.

Require exactly one push URL (`git remote get-url --push --all`) whose owner and
repository match the resolved repository; stop if it differs or cannot be
parsed. Immediately before pushing, recheck the remote head; if it moved from the observed value,
stop and reconcile. Push only the verified SHA to `refs/heads/<head>` with one
explicit refspec and `--no-follow-tags`: no force, no base branch, tags or other
refs. If rejected or ambiguous, reconcile remote state before any retry.

Recheck the PR's identity (base, ID, state) and the head SHA, then create or
update the PR with repository, base and head (or PR ID) named explicitly, using
the project's mechanism and template (or the `pah-pr` method when installed),
from observed evidence only; verify its base/head and that its diff against base
is the intended candidate. If creation fails or is ambiguous, query by the same
identity before retrying.

## Monitor and return

Accept check evidence only for the verified head SHA; if the head moves, stop.
Monitor the named checks to a terminal state and report `passed`, `failed`,
`canceled`, `not-run`, `pending` or `unknown` exactly. A failing check stops
further writes, not monitoring of the other named checks. A watcher that ends
early or exits on a transport error is not a result: re-query the same SHA, and
report `pending` or `unknown` if monitoring cannot finish; neither is green. Stop
after the PR and check evidence; do not merge, tag, release or deploy.

Stop on drift, conflict, unexpected diff, unreviewed public history,
unavailable enforcement or expired authority, and report the last
verified stage (`committed`, `pushed`, `pr-open` or `checks-terminal`). If the
operation cannot enforce the expected state, recheck just before mutating and
do not claim race-free. Retries reconcile by repository, base, head and PR ID
first and never duplicate a PR.

Record endpoint, authority, base/head SHAs, candidate and result SHA, stage and
stop reason in the existing `work.md` or handoff, or in the reply when none is
authorized; create no ledger. Return the PR URL and ID, SHAs, check statuses and
any authority gap; never report merge, release or deployment as done.
