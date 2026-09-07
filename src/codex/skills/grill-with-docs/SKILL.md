---
name: grill-with-docs
description: "Automatically investigate and resolve material user-owned decisions for non-trivial features, behavior changes, architecture, APIs, data models, migrations, compatibility, failure policy, rollback, or risk. Exit silently when repository evidence and prior decisions already settle the work; do not trigger for factual answers, evidence-only review, fully specified low-risk work, or technical choices the agent can verify."
---

# Grill With Docs

Resolve facts first, then ask only for decisions that genuinely belong to the
user. The workflow is automatic, brief when no decision exists, and has no
ceremonial question or final-confirmation requirement.

## Respect authority and scope

Follow current instructions and the nearest project contracts. An analysis-only
or read-only request remains read-only. The interview itself never authorizes a
file, task, configuration, Git, database, deployment, deletion, or external
change.

## Decision check

1. Restate the intended outcome internally without assuming the proposed
   mechanism is required.
2. Inspect the minimum relevant code, tests, configuration, current contracts,
   and available project memory.
3. Separate repository-answerable facts and technical choices from material
   user-owned decisions.
4. Build the dependency order of remaining decisions. Ask only the highest-value
   currently answerable question, with one recommended answer and its meaningful
   consequence.
5. After each answer, investigate any newly resolvable facts and recompute the
   remaining decisions.
6. When none remain, return control immediately so authorized work can continue.
   Do not ask for an additional summary confirmation.
7. Reopen the check only when later evidence creates a new material ambiguity.

There is no fixed question count. Zero questions is the correct result when the
goal and boundaries are already clear.

Read [references/decision-interview.md](references/decision-interview.md) when a
request has several dependent decisions. Read
[references/documentation-routing.md](references/documentation-routing.md) only
when a durable decision may warrant project documentation.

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

