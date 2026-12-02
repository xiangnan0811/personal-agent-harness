# Explicit-Only Delivery and Cleanup Methods

- Status: accepted for 0.11.9
- Continues [selective skill ownership](0004-selective-skill-ownership.md) and [workflow boundaries](0005-installer-unification-and-workflow-boundaries.md).

## Context

0.11.9 added `pah-deliver` and `pah-cleanup`. The skills are prose methods for a
model, not enforcement code. This record keeps the boundaries and trade-offs that
the release notes and skill text do not explain.

## Decisions

### Both methods are explicit-only

They carry `disable-model-invocation`, stay out of the model catalog and run only
when the user names them. Delivery and cleanup have external or destructive
effects; the request, not the skill, supplies authority. Invocation adds nothing.

### PAH is operating method, not enforcement

Neither skill adds hooks, permission gates or wrappers. A model that ignores the
text is a host and trust matter, not a defect to fix with mechanisms. Stop points
exist to make drift visible, and the skills say so where a window remains
(a plain push is not compare-and-swap; `update-ref -d` does not enforce Git's
checked-out protection). They never claim race-free or atomic behavior.

### Delivery covers only `to-pr`

Superseded by [0007](0007-delivery-chain-ends-at-release.md): the chain now
extends through `to-merge` and `to-release`. The reasoning below records why
0.11.9 stopped at `to-pr`.

`to-merge` and `to-release` are named as designed but unavailable and are not
simulated with manual Git. Their evidence depends on server and project facts
that have not been exercised yet; more prose would be a guess. The pull request
and its checks are the source of truth for a `to-pr` run, so no ledger is
created. Revisit a minimal durable record only when a longer endpoint needs it.

### Push safety stays non-force

The remote head is rechecked immediately before the push, and the push URL must
resolve to the repository the user named. `--force-with-lease` was rejected: it
contradicts the no-force boundary, and the residual window is reported instead.
Secret and large-file checks on newly exposed history are not made
deterministic; the run names the command and range used or reports the gap.

### Cleanup defaults to inventory

Superseded by [0008](0008-cleanup-judges-value.md): cleanup now judges value and
deletes the useless. The text below records why 0.11.9 started conservatively.

Without a named target and an evidence source the skill inventories and stops.
Artifacts are retired only through a project-owned procedure, so the skill is a
procedure executor and not a general temporary-file cleaner; a general cleaner
is a separate scope. Remote effects are reported and never performed. Squash and
rebase equivalence is deliberately narrow: it retains some deletable branches,
which is the safe direction.

Branch deletion uses an exact-tip `git update-ref --no-deref -d` followed by
removal of the leftover `branch.<name>` section. `git branch -d` removes that
section itself; without it a recreated branch of the same name would inherit the
old upstream and merge settings.

### Behavior is checked by live probes, not fixtures

Fake `git` or `gh` fixtures would test the fixture, since the skills have no
executable logic. Acceptance cases and manual probes cover model behavior; tests
cover installation, wording presence and context budget only.
