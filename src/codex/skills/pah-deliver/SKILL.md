---
name: pah-deliver
description: "Explicitly deliver finished work through a chain of endpoints (to-pr, to-merge, to-release; default to-release); bind repo, base, head, candidate and effects, and stop on drift."
disable-model-invocation: true
---

# PAH Deliver

Run only for an explicit delivery request, for work that is finished (a
completed fix, feature or stage); if it plainly is not, say so and stop.
Endpoints form a chain: `to-pr`, `to-merge`, `to-release`. A named endpoint
includes the earlier stages and is the ceiling of the request. With none named,
the default is `to-release`: the user chose it by invoking the method, and it
ends at the merge when the project has no release. Deployment and post-merge
cleanup ([pah-cleanup](../pah-cleanup/SKILL.md)) are outside this method: never
perform, simulate or report them as done. Direct, expressly authorized Git
actions remain valid outside it; it is not a mandatory gate.

## Envelope

The project's delivery contract (branches, commit/PR format, required checks,
review, merge and release rules) governs; this method adds candidate binding
and stop points. `to-pr` means: commit, push the verified SHA to the PR head
branch, create or update the PR, and monitor the named checks. For `to-merge`
read [merge](references/merge.md); for `to-release` also read
[release](references/release.md). The request authorizes exactly the stages up
to its endpoint. Anything beyond it, force-push, bypassing a check or review,
and publishing the base branch other than by merge are excluded.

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
blocker. Require candidate-bound review evidence before committing; if absent,
run [pah-review](../pah-review/SKILL.md) when available or stop as a readiness
gap. A very small, low-risk change may rely on labelled self-review.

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
parsed. Immediately before pushing, recheck the remote head; if it moved from
the observed value, stop and reconcile. Push only the verified SHA to `refs/heads/<head>` with one
explicit refspec and `--no-follow-tags`: no force, no base branch, tags or other
refs. If rejected or ambiguous, reconcile remote state before any retry.

Recheck the PR's identity (base, ID, state) and the head SHA, then create or
update the PR with repository, base and head (or PR ID) named explicitly, using
the project's mechanism and template (or the `pah-pr` method when installed),
from observed evidence only; verify its base/head and that its diff against base
is the intended candidate. If creation fails or is ambiguous, query by the same
identity before retrying.

## Monitor and repair

Accept check evidence only for the verified head SHA; if the head moves, the
earlier evidence no longer applies. Wait for the named and project-required
checks to a terminal state at the project's own pace: slow CI is not a reason to
stop early, skip a check or report a result. Report `passed`, `failed`,
`canceled`, `not-run`, `pending` or `unknown` exactly. A watcher that ends early
or exits on a transport error is not a result: re-query the same SHA, and report
`pending` or `unknown` if monitoring cannot finish; neither is green.

A problem at any stage (failed check or hook, review finding, conflict, behind
base, a rejected or timed-out step) is repaired in scope and the new candidate
re-verified, then delivery continues. Investigate before calling a failure
unrelated. Stop when the repair is large or changes the reviewed scope
materially, needs authority the request lacks, or cannot be resolved.

Stop on drift, unexpected diff, unreviewed public history, unavailable
enforcement or expired authority. The stages are `committed`, `pushed`,
`pr-open`, `checks-terminal`, `merged` and `released`; report the last verified
one. If the operation cannot enforce the expected state, recheck just before
mutating and do not claim race-free. Retries reconcile by repository, base, head
and PR ID first and never duplicate a PR.

Record endpoint, authority, base/head SHAs, candidate and result SHA, stage and
stop reason in the existing `work.md` or handoff, or in the reply when none is
authorized; create no ledger. Return the PR URL and ID, SHAs, check statuses and
any authority gap. Never report a stage beyond the last verified one, and report
leftover branches or worktrees for `pah-cleanup` without removing them.
