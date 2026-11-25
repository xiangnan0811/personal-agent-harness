# Diagnosing bugs

Use when an observed failure needs causal investigation. Scale to difficulty: a clear local defect needs no elaborate incident ritual. Use supplied failures as evidence; never rerun a user-reported failure merely to confirm it. [Upstream adaptation](upstream-notices.md).

## Define the exact signal

Capture expected versus observed behavior, triggering input/state, affected candidate/environment and consequence. Identify an observable signal that distinguishes the symptom from healthy behavior: exact response bytes, an error/state transition, permission outcome or a bounded timing/resource condition. A generic passing build is not the symptom signal.

Reuse supplied candidate-bound traces, failing cases and observations. If reproduction is needed to discriminate causes or verify a repair, state that purpose; do not disguise reconfirmation as research. Minimize input or setup only while preserving the responsible behavior. Retain relevant concurrency, permissions, persistence and cross-service conditions instead of minimizing the bug away.

## Run discriminating probes

Rank plausible falsifiable hypotheses using current code, contracts and evidence. For each useful next probe, predict what result separates competing causes before running it. There is no required hypothesis count. Trace the responsible data/control path and actual callers rather than guessing from the error's surface location.

Prefer the smallest decisive read, debugger inspection, test or controlled experiment. Add narrowly scoped temporary instrumentation only within authorization; redact secrets and private data. Use [development scratch](development-scratch.md) for controllable fixtures, logs and probe outputs. Avoid broad unrelated suites, repeated identical probes or production data mutations. When evidence contradicts a hypothesis, revise it rather than layering a workaround.

For runtime forensics, start with effective versions/configuration and existing
logs, traces, metrics or state for the failing run. Correlate by time and relevant
request/process identifiers; account for sampling, missing events and environment
differences. Follow the event chain to a discriminating observation. Keep sourced
observations and causal conclusions distinct. Scope new captures to what the
investigation needs and preserve the original evidence.

Missing reproduction, environment or access stops only dependent work. Name the precise unavailable signal and what evidence would unlock it; continue safe independent inspection. Do not invent output, suppress the error, silently coerce input or add retries/validation unrelated to the proven cause.

## Repair and demonstrate the cause

Fix the responsible contract or implementation across affected callers. Choose proportionate regression coverage using [testing](testing.md), with independent expected behavior; preserve the conditions that exposed the defect. Honor requested test-first work. Exercise the original failing scenario against the changed candidate and discriminating neighboring cases. Distinguish a verified repair from a hypothesis when required target evidence is unavailable.

Remove owned temporary instrumentation and no-longer-needed probe artifacts under scratch cleanup rules; preserve necessary recovery evidence. Report the triggering scenario, causal evidence, repair, observed verification and remaining limits. Use [completion](completion.md) for review, specification synchronization and the sole quality/stopping decision; this method introduces no extra approval gate.
