# Decision Interview

Use this method only when more than one material user-owned decision remains.

## Build the decision tree

Represent each unresolved decision as a node. A node is eligible only after its
prerequisite decisions and repository facts are settled. Typical roots are
product intent, business meaning, scope, external behavior, and risk tolerance.
Typical dependent nodes cover compatibility, failure behavior, migration,
rollback, and acceptance.

Do not create nodes for technical preferences, reversible implementation
choices, facts available in the repository, or questions answerable by a safe
experiment.

## Ask one useful question

For the highest-value eligible node:

1. state the exact outcome it controls;
2. include only context the user needs;
3. recommend one answer based on current evidence;
4. state the material consequence of choosing differently;
5. wait before asking a dependent question.

After the answer, inspect newly relevant evidence and recompute the tree.

## End the interview

Stop immediately when no material user-owned node remains. Continue the
authorized work without requesting a ceremonial summary or final confirmation.
A later material ambiguity can reopen the interview.

