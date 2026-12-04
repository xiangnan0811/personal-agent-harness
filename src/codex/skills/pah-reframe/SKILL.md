---
name: pah-reframe
description: "Explicitly reframe a request with a small ranked vocabulary and a rewritten brief; read-only, evidence-bound, and stopped before implementation."
disable-model-invocation: true
---

# PAH Reframe

Run only when the user explicitly asks to reframe or rename the problem. Read
[request-framing](../work-governance/references/request-framing.md) first. This
method changes the words used to ask, not the work's authority or scope.
Keep the workspace, scratch, recovery state and caches unchanged; this method
is read-only.

## Procedure

1. Start from the user's files, code, logs, or description. Do not work from a
   summary when the material is available.
2. State the working interpretation in one sentence: "I am treating this as
   <problem>." Mark an unstated inference `[推断]`. Do not expand this into a
   separate playback or four-part recap.
3. If the material supports more than one reading that would change the target
   or scope, list at most three candidates. Give each a naming term and one
   distinguishing signal. A candidate label is a new term: count it in step 4
   and apply step 5's anchor rule. Readings that point to different change
   sites, layers or owners change scope even when both are supported and both
   could be pursued: evidence of a cause shows where the problem is, not which
   one the user means. A reading the material only mentions, with no code path,
   log or reproduction behind it, is not supported: leave it out or mark it
   `[可选]` in the rewrite. If the material does not itself settle which reading the
   user means, ask one question that would change the work and stop; do not
   merge them into one rewrite or rank one as the working choice. Do not choose
   scope for the user.
4. Name only terms that change the next action, up to eight, strongest first.
   Count every new term, including candidate labels and terms introduced by
   neighboring fields; existing project terms are free. There is no minimum;
   stop when another term would not change the next action.
5. For each term give:
   - the plain meaning;
   - where it appears in the material;
   - a real anchor: a verified public link, `未验证示例` when the source is only
     illustrative (omit its URL), or `无已验证来源` when no source is claimed;
   - what the user can ask for by using it.
6. Add at most two neighboring fields, only when they expose a hidden
   constraint. Say what carries over, where the analogy breaks, and which terms
   remain useful.
7. Name only constraints the material leaves open; examples include failure
   modes, interfaces, data ownership, compatibility and verification.
8. Rewrite the request in the new terms. Preserve the original intent and scope.
   Mark any added scope `[可选]`.
9. Stop at the rewritten request. Do not implement, plan the implementation, or
   create artifacts.
