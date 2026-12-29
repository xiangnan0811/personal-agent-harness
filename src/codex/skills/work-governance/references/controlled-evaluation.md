# Controlled evaluation

Use when a comparison could change a consequential decision and a focused
check leaves uncertainty about regressions, false triggers or variable results.
Routine deterministic checks need no extra evaluation workflow.

## Before observing results

- Name the decision, baseline, candidate and intended difference. Fix the primary
  observable outcome, pass criteria, unacceptable regressions, meaningful gain
  and how to handle ties, variation and missing evidence. A safety violation
  cannot be averaged away by faster runs or better prose.
- Freeze the cases, variants, repetitions and stopping rule. Reuse representative
  project tasks. Pair each intended trigger with a nearby negative case where the
  behavior must stay absent. Check that the scorer rejects a known bad outcome.
  Keep tuning examples separate from unseen confirmation cases. Once used for
  tuning, a case can still show regression coverage but loses its independence.
- Bound time, calls, cost, data and effects within existing authorization. Include
  repeats and judging. Use disposable isolated fixtures and approved providers.
  Keep secrets and private traces out of prompts and reports. If isolation or
  authority is missing, describe the proposed comparison and the gap.

## Run matched pairs

Give both arms the same task, starting state, relevant history, effective
permissions, tools, host version, model settings and provider except for the
variable under test. Reset fixtures and use fresh sessions. Counterbalance run
order. Prevent shared memory, caches, prior answers and grader feedback from
leaking between arms. Keep expected results, labels and loading hints out of
the task. Record contamination and unmatched conditions.

Inspect actual outputs, state changes and tool events against independent
expectations. For instruction changes identify the effective source and when
its body reached the session. Separate startup imports, native invocation,
manual reads and repeats. A listing, successful exit or self-report cannot
establish consumption. Record native usage only where exposed, with its scope.

## Judge and report

Use executable checks where possible. For subjective outcomes give an authorized
independent judge the task, fixed rubric and anonymized outputs. Hide arm and
source identity. Repeat in a fresh context with presentation order reversed.
Map judgments back to the same arms. Report ties, order-dependent preferences
and failed blinding separately. Do not declare a winner from unstable judgments.

Account for every planned pair and attempt, including retries. Show both pass,
baseline only, candidate only and both fail, with denied, missing, contaminated,
non-comparable and unrun cases visible in the full denominator. Distinguish an
observed failure from unavailable evidence. Report paired differences, variation,
negative-case failures and resource use. Withhold conclusions where gaps or
noise could reverse the decision. Limit claims to observed conditions.
