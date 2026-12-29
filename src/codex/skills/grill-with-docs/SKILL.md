---
name: grill-with-docs
description: "Explicit batch interview for a user-requested grill or design stress-test. Research facts, explain concrete consequences, and resolve genuinely user-owned decisions together without authorizing implementation or documents."
disable-model-invocation: true
---

# Grill With Docs

Run only for an explicit invocation of this skill (such as its slash command)
or an unambiguous natural-language request to grill, stress-test, or deeply
challenge a design. An unresolved decision alone is not a trigger; ordinary
necessary clarification stays in the conversation.

## Respect authority and scope

Follow current instructions and the nearest project contracts. An analysis-only
or read-only request remains read-only. The interview itself never authorizes a
file, task, configuration, Git, database, deployment, deletion, or external
change. Ending the interview does not add implementation authorization.

## Explicit batch interview

Establish the outcome, authority and agreed choices. Before asking, check
relevant code, tests, configuration, contracts and available project memory.
Distinguish failed lookups from successful searches with no matching decision.

Own research, technical and reversible choices, naming, local structure,
verification and questions safe experiments can settle. Multiple viable
solutions alone warrant no user decision. Reserve unresolved product or business
behavior, material external differences, risk acceptance, destructive or external
authorization and compatibility or scope changes for the user where current
authority cannot settle them.

Challenge assumptions, ambiguous domain terms, boundary cases and counterexamples
even for implementable designs. Never manufacture decisions.

Follow [decision-interview](references/decision-interview.md) for eligibility,
coherent rounds, demonstrations, reassessment and the closing summary. Make each
round self-contained. Explain examples and consequences before recommending.
Ground advice in user priorities and show what would change it. Revisit the
premise if no option fits. A runnable prototype requires separate authorization.
Never reopen choices just because the session, tool or worker changed.

## Documentation

Read [references/documentation-routing.md](references/documentation-routing.md)
only when a durable decision may warrant project documentation. This workflow
does not itself authorize documentation.
