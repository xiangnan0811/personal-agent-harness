# OMP Planner and manual native Plan

[Installation](installation.md) · [Validation](validation.md)

OMP's default substantial-planning stage uses a custom `planner` agent with its
own `@planner` role. Native Plan remains available when explicitly selected by
the user or required by the project; Slow retains focused difficult-analysis work.
The installed [OMP adapter procedure](../../src/omp/skills/work-governance/references/platform-adapters.md#planner-native-plan-and-slow)
owns execution behavior; read only its applicable section. The OMP-specific
platform notes override the shared source when present; sparse delivery falls back
to shared sources for the router and completion when no OMP override exists.
Shared records follow the
[execution contract](../../src/codex/skills/work-governance/references/execution.md#planning-and-shared-progress).

## Ownership and adoption

All paths below are relative to the selected OMP agent home, conventionally
`~/.omp/agent/`. These are manual changes, not installer payloads. The installer
manages shared skills and the marked `AGENTS.md` block; it excludes `RULES.md`,
`WATCHDOG.md`, `references/ORCHESTRATION.md`, runtime configuration and custom agents.
Source changes do not install anything or change a running session. Existing
personal rules stay authoritative until the user reconciles them: an old mandatory
native Plan rule remains an adoption conflict, not a silently completed migration.

The examples target OMP 19.2.1's role/agent mechanisms. Recheck current native
discovery, model resolution and runtime metadata on adoption. This guide does not
establish a new native `/planner` command or a global session mode.

## 1. Configure an independent role in config.yml

Merge a `planner` entry into the existing `modelRoles` mapping, choosing a valid
model and supported thinking level from the current catalog:

```yaml
modelRoles:
  planner: "<provider>/<model-id>:<effort>"
```

Replace the placeholders. Preserve existing `plan`, `slow`, `default`, other
roles, retry/fallback configuration and credentials. The roles can use different
models or the same model at different supported effort levels. Keep native Plan
enabled and startup mode consistent with manual selection; if an existing
`plan.defaultOnStartup` setting forces native Plan, reconcile it manually.

OMP 19.2.1's Eval `completion()` accepts the tiers `smol`, `default` and `slow`,
or the name of a user-tagged model agent (`m<N>`). Adding a role does not make
`completion(..., { model: "planner" })` valid.
Planner uses native custom-agent dispatch; Slow keeps its existing invocation.

## 2. Add agents/planner.md

If that path already exists, reconcile its current purpose rather than overwriting
it. The model and effort resolve from the configured role; avoid a conflicting
agent-level effort override. A minimal definition is:

```markdown
---
name: planner
description: Read-only planning specialist for grounded design, dependencies and verification before substantial implementation.
model: "@planner"
tools: read, grep, glob, ast_grep, web_search
spawns: []
---

You are the planning specialist. Follow current project authority and the parent's
supplied scope. Inspect relevant code and contracts with the available read-only
tools. Return evidence and recommendations to main; main owns final architecture,
authorization, project writes and the shared work record.

Use the supplied goal, checkout/baseline and changes, constraints, settled decisions,
acceptance and existing work record. Return:
- code/contract evidence, separating confirmed facts from assumptions;
- material design choices with reasons and reusable existing facilities;
- dependencies, ordered executable work and observable verification;
- unresolved evidence gaps and genuinely user-owned decisions, identifying which
  work they block and what investigation can resolve them.

Reuse settled plans. Deepen only decisions needed for dependent execution; leave
recoverable implementation details to the implementer. Do not infer permission
to implement, request native Plan entry/approval, act as the final independent
reviewer, or create additional agents. A plan-only request stays plan-only.
```

The tool list intentionally excludes shell, execution, write/edit and delegation
tools. Verify the effective discovered definition and tool set; this definition
alone is not a claim of filesystem sandboxing. Main writes authorized plan/progress
artifacts under the project's uniquely reserved scratch directory, outside native
Plan mode. This avoids locking the whole session merely to keep the planner read-only.

## 3. Reconcile RULES.md

Preserve the existing ownership, implementation dispatch, Slow, independent review,
readiness and persistent-configuration rules. Apply these focused replacements:

1. Replace the substantial-implementation prerequisite `After bounded reconnaissance
   and required Plan approval` with `After bounded reconnaissance, required Planner
   work, and established implementation authorization`.
2. Replace the mandatory **Plan** trigger with:

   > **Planner:** substantial planning requests, or before dependent implementation
   > requiring nontrivial design or cross-layer coordination; unresolved security, persistence/migration,
   > concurrency/lifecycle or materially different rollout/recovery decisions.
   > Use the configured `planner` agent and `@planner` role. Reuse applicable settled
   > plans; skip mechanical and clearly low-risk work.

3. Replace the unconditional native Plan approval requirement with:

   > Native Plan is selected explicitly by the user or required by current project
   > policy. When selected, follow its native read-only, approval and exit workflow.
   > Otherwise use Planner without a mode-switch or routine post-plan confirmation.
   > Existing implementation authorization carries through planning, repairs,
   > verification and required review. A read-only/plan-only request authorizes no
   > implementation; unresolved user-owned decisions pause only dependent work.

4. Update the reference-loading instruction to cover Planner, Native Plan and Slow
   as separate routes. Read Common plus the invoked route, not every route at once.
   Keep the requirements for Slow and for independent review by the intended model.

## 4. Reconcile references/ORCHESTRATION.md

Retain Dispatch, Slow invocation, Coordination, Phase handoff and Independent review.
Replace the existing Common and Plan sections as follows; keep the Slow section
after these sections:

```markdown
## Common (Planner / Native Plan / Slow)

Record the actual invoked route and adopted decision/check in existing task
evidence, without new journals. Use native job/model/effort/completion metadata
for Planner, native state/model for Native Plan, and completion-handle attempts
for Slow. Config or model self-report is not verified routing. Recheck only when
the session, route or relevant state changes; do not toggle /plan blindly.

Replan for materially changed assumptions or approach; use Slow for concrete
unresolved difficult analysis, not because planning occurred. Keep partial findings
and report failed, unavailable or misrouted calls accurately; these are not verified
routes. Retry a transient error at most once, then pause only dependent work,
subject to the existing Slow exceptions. Independent read-only
checks may continue while dependent implementation waits for necessary planning.
Planning and Slow never replace implementation, tests or independent review.

## Planner

Follow the installed work-governance references/platform-adapters.md OMP Planner
section and references/execution.md shared-work-record contract. Invoke the
configured planner custom agent on @planner through native task dispatch. Main
supplies the execution contract, candidate/workspace, available evidence and work
record; Planner inspects read-only and returns grounded choices, dependencies,
executable steps, verification and unresolved decisions. Main checks the result
and writes authorized shared plan/progress under project-local scratch.

Reuse settled plans. A failed, unavailable or misrouted Planner is a route gap:
pause dependent implementation until valid planning or a user-directed alternative
exists, preserving independent read-only progress. Do not silently downgrade to
main analysis, Slow or another model. After valid planning and within established
implementation authorization, continue without routine operator confirmation.

## Native Plan

Use this main session's native Plan only when explicitly selected by the user or
required by current project policy. Confirm its actual state and configured plan
model. If selected and no native control is exposed, ask the operator to enter it.
Respect native read-only boundaries and obtain native approval/exit before
implementation; workers and external tools cannot bypass them. Once outside the
mode, authorized execution may create a separate shared work record citing the
native plan, leaving native originals/exports unmodified. A plan-only request
remains plan-only.
```

In the existing Slow exceptions, change remaining unconditional references to
`Native Plan approval` / `Plan approval` to `native Plan approval when that mode
is selected`. Preserve the rest of those exceptions and their evidence requirements.
This matters: leaving the old sentences can reinstate the removed gate indirectly.

## 5. Extend WATCHDOG.md

Keep the existing convergence and review supervision. Add:

```markdown
Monitor planning convergence: flag required Planner work silently replaced by
ordinary main analysis, model/effort claimed verified from configuration alone,
unnecessary native Plan entry, or routine confirmation waits after valid planning
within existing implementation authorization. Replanning needs material new
evidence or a changed approach. Flag still-needed cross-tool plan/progress kept
only in private session artifacts, and cleanup that would remove pending work.
Preserve read-only requests, native approval when selected, necessary user-owned
decisions, Slow obligations, independent review and actual verification.
```

## Acceptance after manual adoption

Use an authorized disposable project, not a real migration or production change.
Start a fresh native session and inspect actual discovery/dispatch/tool events:

- Substantial authorized work dispatches Planner on the intended model/effort,
  accepts a grounded result, maintains shared plan/progress and continues without
  native Plan entry or routine confirmation. Native serving metadata, not final
  prose alone, supports routing claims.
- A mechanical fix with a settled approach skips Planner. Repeated phase changes
  with no new uncertainty reuse its result; a material change causes bounded replanning.
- A failed/misrouted Planner is reported; dependent work waits without silently
  substituting main or Slow. Independent read-only checks remain available.
- A real user-owned behavior/scope decision pauses dependent work for clarification.
  Read-only/plan-only work changes no project files or configuration.
- Manually select native Plan: its model, read-only restrictions and approval work.
  After authorized approval/exit, another tool can read the shared work record
  without altering the native original/export.
- Another tool reads the exact shared path, verifies candidate/authorization,
  resumes the next action and updates the same record with one current owner.
  Multiple possible tasks require selection; a pending record survives cleanup.

Report source checks, isolated installer preservation and actual native acceptance
separately. An unchanged home plan, readable Markdown or case definition proves
neither automatic loading nor execution on the intended model.

Versioned capability sources: [model roles](https://github.com/can1357/oh-my-pi/blob/v19.2.1/packages/coding-agent/src/config/model-roles.ts),
[agent fields](https://github.com/can1357/oh-my-pi/blob/v19.2.1/packages/coding-agent/src/task/agents.ts),
[agent field parsing](https://github.com/can1357/oh-my-pi/blob/v19.2.1/packages/coding-agent/src/discovery/helpers.ts),
[read-only tool classification](https://github.com/can1357/oh-my-pi/blob/v19.2.1/packages/coding-agent/src/task/read-only-policy.ts),
[completion API](https://github.com/can1357/oh-my-pi/blob/v19.2.1/packages/coding-agent/src/eval/completion-bridge.ts).
