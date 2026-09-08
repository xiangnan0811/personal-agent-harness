---
name: pre-commit-review
description: "Check the actual proposed commit for scope, specification consistency, review, tests, and required acceptance before committing. Reuse still-valid review and repair evidence instead of repeating it. Does not authorize commits, pushes, fixes, installations, or deployments."
---

# Pre-Commit Review

Run when the user requests a commit or before an otherwise authorized commit.
Do not trigger merely because implementation has finished. This is a readiness
gate, not a replacement for review and verification during development.

## Establish the candidate

Read the nearest project authority and verification contract. Inspect the base
revision, staged and unstaged changes, and relevant untracked files. Identify
the exact proposed paths and content, including required files not yet staged.
Do not include unrelated edits or use blanket staging. A partially staged file
may differ from the tested working copy: evidence for that working copy alone
does not verify the proposed commit.

Record a compact scope identity in the conversation or existing private state:
base revision, selected paths, content/diff identity, and relevant verification
conditions. Prefer native Git object IDs or content hashes when available.
Do not create a repository receipt, task directory, or journal. If prior evidence
cannot be tied to this candidate, treat the affected checks as unverified.

## Check coverage and reuse evidence

For each applicable check, decide whether it is verified for the candidate,
missing/invalid, or not applicable with a reason:

- Scope: unrelated changes, omitted required files, temporary artifacts,
  credentials, and sensitive data.
- Specification: external behavior, defaults, combinations, precedence,
  affected consumers, and failure semantics agree with the existing spec and
  regression evidence; behavior-preserving work may give a no-change reason.
- Review: correctness, compatibility, security, error handling, cross-module
  effects, and maintainability proportional to the change. Use an allowed
  independent reviewer when required by the project; an unavailable reviewer
  is not silently replaced by a self-review.
- Verification: required tests, syntax/build checks, and behavior acceptance
  were performed with known scope and conditions. Inspect side effects first;
  isolate external calls and host configuration where appropriate.
- Acceptance: distinguish requirements for a local commit from deployment or
  release requirements. Do not impose production acceptance on every commit.

If the immediately preceding turn completed review, repair, and post-repair
verification, reuse those results when they cover this exact candidate, have no
unresolved blockers, and remain valid under current project requirements and
verification conditions. Do not repeat full review or tests in that case: only
check scope identity, evidence coverage, and remaining blockers. The wording of
the previous instruction, or an unsupported claim that tests passed, is not
enough. The same evidence-validity rule applies to other available prior results.

Later content, dependency, configuration, or relevant environment changes
invalidate only affected evidence. Fill missing coverage and rerun invalidated
checks; retain unaffected valid results. A fix after review needs post-fix
verification, not just the earlier passing run. Name-inventory tests do not
prove combination semantics; static instruction checks do not prove native
agent acceptance.

## Decision and handoff

Report briefly one of:

- READY: applicable checks passed or have valid reusable evidence, with no
  blockers; identify reused and newly run checks.
- BLOCKED: a required check failed, is missing, cannot run safely with current
  authorization, or a material scope/authority question remains. State the
  missing evidence or decision. Do not commit.

Not-applicable checks need a reason; missing evidence is not not-applicable.
Do not silently weaken project requirements to get READY. Honor a current
explicit user override only where higher-priority rules permit it, and report
the waived check as an exception, never as a passed check.

This skill performs no commit, push, staging, automatic repair, dependency
installation, service startup, or deployment. A commit-only request does not
authorize fixes or unrelated mutations. Read-only reviews remain read-only.
READY is not authorization to commit or push. Return to the authorized caller;
immediately before committing, recheck the actual index against the approved
candidate. Hooks or staging that change content require affected revalidation.
Do not claim a technical Git/CI enforcement mechanism exists unless verified.
