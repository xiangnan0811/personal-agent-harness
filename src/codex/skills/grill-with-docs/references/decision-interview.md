# Decision Interview

Use within an explicitly requested grill/stress-test interview. Ordinary
clarification does not invoke this method.

## Build the decision tree

Represent each unresolved decision as a node. A node is eligible only after its
prerequisite decisions and repository facts are settled. Typical roots are
product intent, business meaning, scope, external behavior, and risk tolerance.
Typical dependent nodes cover compatibility, failure behavior, migration,
rollback, and acceptance.

Do not create nodes for technical preferences, reversible implementation
choices, facts available in the repository, or questions answerable by a safe
experiment.

While a relevant lookup or investigation is pending, hold only questions that
depend on its result. Ask independent questions when ready. Inspect the result
before asking anything it could settle. Drop resolved questions and report
inaccessible facts as gaps.

## Ask a coherent round

Group all useful, currently answerable related nodes into one understandable
round. Independent decisions can be asked together: for an export command,
whether an existing file may be replaced and whether zero rows produce a
header-only file may both be eligible now. A migration strategy depending on
the chosen replacement behavior waits for that answer.

For each decision, explain the concrete example and user-visible consequence
before specialized terminology. Include only necessary context, credible
alternatives and an evidence-based recommendation when useful. A recommendation
is not a decision: the user may ask to see a demonstration or counterexample.
Use a read-only example unless experimentation is separately authorized.

There is no fixed number of questions per round and no required question UI.
Do not fragment independent useful decisions into a mandatory one-at-a-time
interrogation, overwhelm the user with unrelated nodes, or ask dependent
questions before their prerequisites.

After the round, inspect newly relevant evidence and recompute eligibility.
Unavailable evidence remains a research/access gap, not a preference question.

## End the interview

When useful challenges and material user-owned decisions are exhausted, give a
concise direction, major-details and acceptance summary. Identify unresolved
items honestly; do not invent work or documents to certify the interview.
Prior explicit agreement suffices: no ceremonial second approval. A read-only
interview ends read-only; otherwise continue only already authorized work.
New facts do not reopen settled choices unless they invalidate a material
assumption that existing authority cannot settle and change user-owned
behavior, scope, compatibility, risk or external authorization.

