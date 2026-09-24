---
name: bounded-subagent-orchestration
description: "Coordinate bounded, read-only subagent delegation for separable investigations that would otherwise consume substantial main-thread context. Use only when compression exceeds dispatch cost; keep requirements, decisions, writes, and verification in the main thread."
---

# Bounded Subagent Orchestration

Offload independent evidence gathering without introducing a task framework or
transferring ownership of the requested result.

## Resolve authority first

1. Apply system, developer, user, and nearest project instructions.
2. Check the active collaboration mode and available tools. If delegation is
   disabled or unavailable, do the work directly.
3. Prefer a project-required role or workflow over this user-level fallback.
4. Preserve existing task context when present, but do not initialize, migrate,
   or change task state merely to delegate.
5. If already running as a subagent, perform the assigned work directly.

Never recursively delegate.

Do not assume a fixed collaboration namespace, concurrency limit, wait timeout,
model override, or tool inventory. The current host is authoritative. Use the
host's native dispatch when it is available. Investigation remains read-only
unless an independent implementation role is authorized with an explicit write
scope. Native isolation is not a substitute for that authorization.

## Delegate only when useful

All of these conditions must hold:

- The question is independent and does not own the final product, architecture,
  implementation decision, or user decision.
- The work is read-only and bounded by explicit paths, artifacts, commands, or
  questions.
- The input is large or noisy enough that a concise evidence report materially
  reduces main-thread context.
- The current collaboration mode and project instructions allow delegation.

Known small files, foundational requirements, tightly coupled decisions, and
the exact code about to be edited remain in the main thread.

Only the main thread may write, choose the final solution, or claim completion.

## Dispatch a minimal contract

Each child prompt includes:

- one precise objective and concrete questions;
- allowed roots, files, commands, and explicit exclusions;
- applicable project rules or task references the child must read;
- required evidence format and quotation limit;
- no writes, recursion, Git mutation, dependency installation, service startup,
  task-state changes, remote access, or final solution choice.

Require verified facts with exact file and line, symbol, configuration key, or
reproducible command evidence. Inferences must be labeled, and uncovered scope
or failures must be explicit. Do not inject a large parent transcript when this
self-contained contract is sufficient.

## Integrate deliberately

Continue independent main-thread work while children run. When blocked, use
host-native waits and handle interruptions first. Re-wait after an unchanged
healthy wait timeout; inspect status only for anomalies or missing waitable
work. Never poll or launch duplicate work after a timeout.

Do not repeat the delegated search. Validate the citations that carry the
conclusion, resolve conflicts against current source, and keep responsibility
for requirements, decisions, every write, final verification, and the response.
