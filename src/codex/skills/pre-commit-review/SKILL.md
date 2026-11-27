---
name: pre-commit-review
description: "Use on a commit request or before an authorized commit to check the actual candidate and reuse valid evidence."
---

# Pre-Commit Review

Run on a commit request, not merely when implementation finishes. Follow nearer
project authority. This skill works directly without loading the work router.

## Establish the candidate

Inspect base revision, staged/unstaged changes, and required untracked files.
Identify exact proposed paths and content; protect unrelated edits and secrets.
Do not blanket-stage. A partially staged file can differ from the tested
working copy.

For a read-only assessment with an evidence tree, use
`git diff --cached --exit-code <evidence-tree>`: zero means matching content,
one means drift. Inspect `git ls-files --stage` and `git ls-tree` for detail.
When the reviewed candidate existed only in the working tree, compare the
recorded per-path blob IDs from `git hash-object -- <path>` (never `-w`) with
the staged entries in `git ls-files --stage`. Always compare the whole index:
a commit includes every staged entry, so report staged paths outside the
candidate as a scope problem rather than filtering them out.
Never compute the current tree with write-tree, read-tree, add, or temporary
indexes: these write even when used for identity. Check every shell command
against this boundary before execution; read-only intent does not make it safe.

Keep a compact scope identity in conversation or existing private state: base,
selected paths, content/diff identity, and verification conditions. Use Git
object IDs or hashes where available; create no repository receipt or journal.

## Check coverage and reuse evidence

Check each requirement as verified, missing/invalid, or not applicable with a
reason:

- Scope: required files included; unrelated edits, artifacts and secrets excluded.
- Specification and verification: apply
  [completion](../work-governance/references/completion.md) unless its current
  reference text is already in context. Project specs alone do not replace it.
  Check spec consistency, tests/builds and applicable acceptance;
  distinguish local commit requirements from release/deployment requirements.
- Review: follow the current tool's native review workflow and project
  requirements. Use an independent reviewer when explicitly requested or
  required; do not claim independence without one.

Reuse immediately preceding review, repairs and post-repair verification when
they cover this unchanged candidate and conditions without blockers; when
independent review is required, its evidence must cover the repaired candidate. Check
identity and coverage only; do not repeat full review/tests. Partial staging,
later content, dependencies, configuration or environment changes invalidate
only affected evidence. Fill gaps and revalidate affected checks; retain valid
results. A previous completion claim alone is not evidence. Inspect command
side effects and safe isolation before checks; altered conditions need
equivalence evidence.

## Repair and continue

A commit request includes necessary in-scope repairs by the main agent.
Preserve earlier repair authorization. The main agent confirms reported problems
before choosing repairs; review suggestions are not execution orders. Prefer
fixing the responsible source or reducing mechanisms, following completion's
engineering judgment. Fix confirmed review, test, formatting, lint and
hook failures, then revalidate and continue without routine approval questions.
Never ignore failures, bypass hooks, or weaken assertions.

Read-only reviewers return findings without writing; the authorized main agent
repairs them. Explicit no-modification requests and independently restricted
dependency, destructive, database/schema, permission, deployment or remote
operations remain controlling. Resolve other actionable findings before
reporting a remaining blocker.

## Decision and handoff

- READY: candidate requirements have valid evidence and no blockers. Identify
  reused and new checks.
- BLOCKED: after authorized repairs, a required check or genuine external/user
  decision remains unresolved. Name evidence and the next requirement; do not
  commit.

Missing evidence is not not-applicable. Report permitted explicit user waivers
as exceptions, never passes. READY is not authorization to commit or push.
Return to the authorized caller. Immediately before committing, recheck the
actual index against the candidate; staging or hooks that change it require
affected revalidation. The gate is guidance, not verified Git/CI enforcement.

## Requested PR presentation

When asked to draft or improve a PR body, read
[pull-request presentation](references/pull-request.md). Drafting does not
authorize publication and does not replace this candidate gate.
