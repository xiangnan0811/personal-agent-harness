---
name: grill-with-docs
description: "Explicit batch interview for a user-requested grill or design stress-test. Research facts, explain concrete consequences, and resolve genuinely user-owned decisions together without authorizing implementation or documents."
disable-model-invocation: true
---

# Grill With Docs

Read [compatibility](../work-governance/references/matt-compatibility.md), then the
[complete pinned method](../work-governance/references/matt-skills/skills/engineering/grill-with-docs/METHOD.md)
and only its needed resources. Local rules below take precedence where they differ.

Run only for an explicit invocation of this skill (such as its slash command)
or an unambiguous natural-language request to grill, stress-test, or deeply
challenge a design. An unresolved decision alone is not a trigger; ordinary
necessary clarification stays in the conversation.

## Respect authority and scope

Follow current instructions and the nearest project contracts. An analysis-only
or read-only request remains read-only. The interview itself never authorizes a
file, task, configuration, Git, database, deployment, deletion, or external
change. Ending the interview does not add implementation authorization.

## Ownership boundary

The agent owns repository research, technical implementation choices,
reversible choices, naming, local structure, verification selection, and
questions answerable through safe experiments. Multiple technically viable
solutions do not by themselves create a user decision.

The user owns unresolved product or business behavior, material external
behavior differences, risk acceptance, destructive or external authorization,
and compatibility or scope changes that cannot be derived from current
authority.

Unavailable evidence is a gap to report, not a preference question. A failed
memory lookup must be distinguished from a successful lookup with no matching
decision.

## Explicit batch interview

1. Establish the intended outcome, existing authority and already agreed choices.
   Inspect relevant code, tests, configuration, contracts and available project
   memory before asking the user for facts.
2. Challenge assumptions, ambiguous domain terms, boundary cases and
   counterexamples. An implementable design can still deserve a requested
   stress-test; do not manufacture decisions to appear thorough.
3. Use [decision-interview](references/decision-interview.md) to group all useful,
   currently answerable related decisions into a coherent round. Respect
   dependencies; there is no fixed question count or required native question UI.
4. Explain examples and consequences before jargon or a recommendation. The user
   may request a demonstration instead of accepting a recommendation. Use a safe
   read-only illustration; a runnable prototype or other mutation needs its own
   authorization.
5. After each round, research newly relevant facts and ask only what remains
   genuinely user-owned. Do not reopen choices solely because a new session,
   tool or worker picked up the work.
6. Finish with a concise summary of direction, major details and acceptance,
   visibly distinguishing any unresolved decision. Existing explicit agreement
   is sufficient; do not demand a ceremonial second approval. Continue only
   work already authorized.

## Documentation

Read [references/documentation-routing.md](references/documentation-routing.md)
only when a durable decision may warrant project documentation. This workflow
does not itself authorize documentation.
