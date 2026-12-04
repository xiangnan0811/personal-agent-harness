---
name: pah-sharpen
description: "Explicitly deepen a request against the project's real constraints and rewrite it with evidence-bound methods; read-only and stopped before implementation."
disable-model-invocation: true
---

# PAH Sharpen

Run only when the user explicitly asks to deepen a request. Read
[request-framing](../work-governance/references/request-framing.md) first. The
result is a deeper request, not a larger one; it adds no implementation
authority.
Keep the workspace, scratch, recovery state and caches unchanged; this method
is read-only. Depth means sharper acceptance, real verification and named
constraints inside the same boundary; a new file, interface, step, behaviour or
deliverable is scope, not depth.

## Project-reality gate

Before offering expert practice, establish the project facts the advice depends
on. Do not scan the whole repository. Read the nearest authority and the closest
existing implementation, then list three to five checkable facts:

- the governing constraint, with `path:line`;
- the change site, affected module, and closest existing pattern, with
  `path:line`;
- the verification command and the `path:line` that declares it;
- the declared scale, runtime, or environment, or "未声明".

Each fact except a `未声明` note needs `path:line` and states what it makes
necessary or rules out. A user quotation can support a recommendation after
the gate, but does not count as a gate fact. A `未声明` note does not count
toward the minimum. Three to five is the target, two the minimum: if only two
facts are available, state them and continue.
If fewer than two are available, ask one question that would change the
recommendation and stop. Do not execute the verification command; read its
declaration.
Do not substitute generic best practice for missing project reality. If a local
constraint is genuinely absent, prefer the simplest form that fits the facts
present.

## Procedure

1. State the request's goal and boundary in one sentence. Mark an unstated
   inference `[推断]`.
2. Use these four questions internally:
   - In this project's situation, what would a top practitioner do that the
     request does not ask for?
   - What is the rawest material they would start from?
   - Which specific methods and tools would they use, and why?
   - Apart from the agent or the user, what would prove the result right?
3. Turn each answer into a testable method, material, or check. Do not write
   "experts usually think", invent a person, paper, or benchmark, or import a
   practice without a project reason.
4. Every recommendation must name the gate fact or user decision it follows
   from and carry `依据: path:line` or a user quotation, plus the real trigger
   and the user-visible consequence. Delete any recommendation that cannot. Do not add
   a safeguard merely because a risk exists.
5. Keep the change proportional: do not add security, operations,
   configuration, or migration steps without a plausible trigger, a
   user-visible consequence, and a reason existing mechanisms miss it. Do not
   expand scope for the user; an added item that is genuinely optional is
   marked `[可选]` and kept out of the core request.
6. If an experiment would settle a technical choice, mention the `prototype`
   method as an option; do not run it.
7. Rewrite the request so it asks for the deeper work. Preserve the original
   intent and boundary. Do not expand the scope for the user.
8. Stop at the rewritten request. Do not implement, plan implementation, or
   create artifacts.
