---
name: project-memory
description: "Automatically retrieve a few relevant current project contracts or major decision records before asking the user about an issue that may already be decided. Do not use for facts cheaply recoverable from current code and tests or when the relevant authority is already open."
---

# Project Memory

Use durable project knowledge without turning ordinary work into permanent
history. Successful retrieval is silent and must help the work continue. For
non-trivial implementation, diagnosis, or release work, retrieve relevant
current project decisions and contracts before choosing scope or asking the
user. This includes fixed dependency or runtime versions, known compatibility
constraints, and previously accepted behavior. Do not rely on memory only when
a decision can be recovered from the current project authority.

## Authority

Apply current user instructions and nearer project rules first. Project memory
expresses intended behavior; current code and tests provide implementation
evidence. When they disagree, investigate scope and staleness before changing
either. Historical tasks, journals, archived discussions, and old summaries are
leads only.

## Two-stage retrieval

1. Read [references/retrieval-policy.md](references/retrieval-policy.md).
2. Run the installed helper's `search` command with the current project path and
   a compact query made from the goal, affected paths, and domain terms.
3. Read at most the returned sources, starting at a returned anchor when one is
   present. Search within a long source before reading a range. Do not inject an
   entire memory file or scan historical task directories by default.
4. Apply only entries whose `status` is `current` and whose scope covers the
   request. Recheck the cited source before relying on an important decision.
5. Continue silently when the lookup succeeds without conflict. An empty index
   or no relevant match is not a failure and does not justify a user question.
6. When the helper returns an error and a relevant prior decision may exist,
   report a retrieval failure rather than claiming there is no decision or
   asking the user to repeat it.

The helper is:

```text
$CODEX_HOME/skills/project-memory/scripts/project_memory.py
```

## Maintaining the index

The private index is a cache of pointers, not a source of truth. After verifying
an authoritative current contract or major decision record, use `register` to
replace its entry in place. Use `retire` when a record becomes superseded or
historical, `remove` when an entry has no remaining retrieval value, and `audit`
after moving or deleting indexed documents. Do not register code, tests, task
chronology, command output, complete conversations, temporary research, or a
claim that lacks an authoritative repository source.

Creating or updating the private index does not authorize editing the project.
Create a durable project document only under the current project's rules and
only when the contract or major-decision threshold is met.
