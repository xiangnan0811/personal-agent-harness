---
name: project-memory
description: "Automatically retrieve a few relevant current project contracts or major decision records before asking the user about an issue that may already be decided. Do not use for facts cheaply recoverable from current code and tests or when the relevant authority is already open."
---

# Project Memory

Use durable project knowledge without permanent task history. When relevant
current authority is already available, apply it without repeating retrieval.
Otherwise retrieve before non-trivial implementation, diagnosis, or release
decisions, including fixed versions and compatibility. Successful retrieval is
silent and helps work continue.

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

Run `scripts/project_memory.py` from this skill directory (the folder that
contains `SKILL.md`). Resolve that helper from the loaded skill root, never
from the project cwd. Shared identity code lives in the sibling
`work-governance/scripts/` directory delivered with this harness.

## Maintaining the index

The private index is a cache of pointers, not a source of truth. After verifying
an authoritative current contract or major decision record, use `register` to
replace its entry in place. Use `retire` when a record becomes superseded or
historical, `remove` when an entry has no remaining retrieval value, and `audit`
after moving or deleting indexed documents. Do not register code, tests, task
chronology, command output, complete conversations, temporary research, or a
claim that lacks an authoritative repository source.

When the index is empty, run the helper `seed` command for a preview of
current `AGENTS.md`, `docs/architecture.md`, `docs/contracts/`, and
`docs/decisions/` pointers. Apply only with `--apply`. Seeding does not scan
task history, framework task directories, or README files, and does not write project
documents. The index remains an accelerator: still search the current
authority files.

Creating or updating the private index does not authorize editing the project.
Create a durable project document only under the current project's rules and
only when the contract or major-decision threshold is met.
