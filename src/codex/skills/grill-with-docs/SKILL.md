---
name: grill-with-docs
description: "Automatically investigate and resolve material user-owned decisions for non-trivial features, behavior changes, architecture, APIs, data models, migrations, compatibility, failure policy, rollback, or risk. Exit silently when repository evidence and prior decisions already settle the work; do not trigger for factual answers, evidence-only review, fully specified low-risk work, or technical choices the agent can verify. When the user explicitly asks to grill, stress-test, or push on a design, run the explicit deep interview instead of the silent auto check."
---

# Grill With Docs

Resolve facts first, then ask only for decisions that genuinely belong to the
user. Automatic and explicit paths share this decision boundary; they differ
in trigger and exit conditions.

## Respect authority and scope

Follow current instructions and the nearest project contracts. An analysis-only
or read-only request remains read-only. The interview itself never authorizes a
file, task, configuration, Git, database, deployment, deletion, or external
change. Ending either path does not add implementation authorization.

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

## Automatic check

Use this path unless the user explicitly asks to grill, stress-test, or push
on the design before implementation.

1. Restate the intended outcome internally without assuming the proposed
   mechanism is required.
2. Inspect the minimum relevant code, tests, configuration, current contracts,
   and available project memory.
3. Separate repository-answerable facts and technical choices from material
   user-owned decisions.
4. If none remain, return control immediately. Zero questions is a correct result, not a quota to hit.
5. If a material user-owned decision remains, ask only the highest-value
   currently answerable question, with one recommended answer and its
   meaningful consequence.
6. After each answer, investigate newly resolvable facts and recompute.
7. Reopen only when later evidence creates a new material ambiguity.

Do not ask for an additional summary confirmation.

## Explicit deep interview

Use this path when the user asks to grill, stress-test, deepen, or push on the
plan or domain before implementation. Do not end because the work already looks
implementable. Do not invent questions to appear thorough.

Start from the same ownership boundary. Then challenge assumptions, domain
terms, boundary cases, and counterexamples. Give an evidence-based challenge
first; ask the user only when the answer cannot be established from the
repository or a safe check. Read
[references/decision-interview.md](references/decision-interview.md) when
several dependent decisions remain.

## Documentation

Read [references/documentation-routing.md](references/documentation-routing.md)
only when a durable decision may warrant project documentation. This workflow
does not itself authorize documentation.
