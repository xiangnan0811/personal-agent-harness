---
name: bounded-subagent-orchestration
description: "Coordinate bounded, read-only subagent delegation for separable investigations that would otherwise consume substantial main-thread context. Use only when compression exceeds dispatch cost; keep requirements, decisions, writes, and verification in the main thread."
---

# Bounded Subagent Orchestration

Use only for separable, read-only evidence gathering whose concise result saves
substantial main-thread context, without introducing a task framework. Apply
host and project requirements. If optional dispatch is disabled or unavailable,
work directly where permitted. If required dispatch is unavailable, report the
gap and continue independent authorized work without replacing the required role.
Assigned children do their own work. Never recursively delegate.

Use the host's native dispatch; do not assume tools, models or concurrency.
The work is read-only. Separately authorized implementation workers follow
[execution](../work-governance/references/execution.md).
Only the main thread may write, choose the final solution, or claim completion.
Keep foundational requirements, tightly coupled decisions and code being edited
in the main thread; do not change task state merely to delegate.

## Dispatch a minimal contract

Specify one objective, allowed roots, files, commands, and explicit exclusions;
applicable instructions; evidence format and quotation limit; and no writes, recursion, Git mutation,
installation, service startup, task-state changes, remote access or final
solution choice. Require exact source locations or reproducible evidence, labeled
inferences and explicit gaps or failures.

For research, identify primary sources for material claims. Require claim-level
citations with paths/lines or URLs and versions; distinguish observations,
source assertions and inferences. Report conflicts and missing access. Search
summaries are leads, not source evidence. Return a compact synthesis without a
mandatory report file; use [development scratch](../work-governance/references/development-scratch.md)
if an authorized disposable report is needed.

## Integrate deliberately

Continue independent main-thread work while children run. When blocked, use
host-native waits and handle interruptions first. Re-wait after an unchanged
healthy wait timeout; inspect status only for anomalies or missing waitable
work. Never poll or launch duplicate work after a timeout.

Do not repeat the delegated search. Validate citations carrying the conclusion,
resolve conflicts against current source, and keep responsibility for
requirements, decisions, every write, final verification, and the response.
