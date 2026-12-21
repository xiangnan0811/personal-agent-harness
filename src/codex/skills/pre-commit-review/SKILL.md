---
name: pre-commit-review
description: "Use on a commit request or before an authorized commit to check the actual candidate and reuse valid evidence."
---

# Pre-Commit Review

Run on a commit request or before an authorized commit, not merely when
implementation finishes. Follow nearer
project authority. This skill works directly without loading the work router.

## Establish the candidate

Inspect base revision, staged/unstaged changes, and required untracked files.
Identify exact proposed paths and content; protect unrelated edits and secrets.
Do not blanket-stage. A partially staged file can differ from the tested
working copy.

For a read-only assessment with an evidence tree, use
`git diff --cached --quiet --no-relative --no-ext-diff --no-textconv --ignore-submodules=none <evidence-tree>`:
exit `0` means matching content, exit `1` means drift, and any exit code
greater than `1` is a verification error rather than a match or simple drift.
Inspect `git ls-files --stage` and `git ls-tree` for detail.
When the reviewed candidate existed only in the working tree, compare the
complete candidate path set (including additions and deletions) plus each
entry's Git file mode and object identity against `git ls-files --stage` and
the base tree: for ordinary files use read-only blob hashing (check whether Git
clean/smudge filters apply before running `git hash-object`, and never pass
`-w`); for symlinks (`120000`) hash the link target text rather than following
the link; for gitlinks (`160000`) compare the recorded submodule commit OID. If
Git-normalized content cannot be verified safely without invoking untrusted
filters or writes, report an evidence gap and revalidate instead of reusing
prior evidence. Always compare the whole index:
a commit includes every staged entry, so report staged paths outside the
candidate as a scope problem rather than filtering them out.
Never compute the current tree with write-tree, read-tree, add, or temporary
indexes: these write even when used for identity. Check every shell command
against this boundary before execution; read-only intent does not make it safe.

Keep a compact scope identity in conversation or existing private state: base,
selected paths, content/diff identity, and verification conditions. Use Git
object IDs or hashes where available; create no repository receipt or journal.

## Check coverage and reuse evidence

Apply [completion](../work-governance/references/completion.md) unless current
in context. Match the whole index to scope, specifications, tests/builds,
acceptance and native/project review requirements. Separate commit checks from
release and deployment. Explain exclusions.

Reuse review and verification for the exact staged candidate under equivalent
conditions. Required or requested independent review must cover repairs.
Partial staging, later edits, dependency, configuration or environment changes
invalidate only affected evidence. Fill gaps after checking side effects and
isolation. A prior verdict alone proves nothing.

## Repair and continue

Read-only reviewers report findings. A commit request includes necessary
in-scope repairs by main, subject to existing authorization limits. Confirm
findings, repair review, test, formatting, lint and hook failures at source,
revalidate and continue authorized work. Never bypass hooks or weaken assertions.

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
