---
name: project-memory
description: "Retrieve relevant current project contracts or major decision records before asking about an issue that may already be decided. Skip facts recoverable from code and tests, or when the relevant authority is open."
---

# Project Memory

Retrieve when a relevant current contract or prior decision may affect the task
and is not already available. Skip facts recoverable from code and tests, and
reuse current authority already in context. Current user and nearer project
instructions prevail; code and tests establish implementation evidence. Check
scope and staleness when they disagree. Historical material is a lead, not
authority.

Run `scripts/project_memory.py` from the loaded skill root, not the project cwd.
Search with the current project path and compact goal, path and domain terms.
Read returned current, in-scope sources, starting at anchors; recheck sources for
important decisions. Do not load entire memory files or scan task history by
default. Successful retrieval is silent.

An empty or unmatched index does not establish that no convention exists: search
current project authority. Report a retrieval error or degraded result when a
relevant decision may exist; do not ask the user to repeat it. Read the
[retrieval policy](references/retrieval-policy.md) for result meanings, identity,
storage or index maintenance when needed.

The index caches pointers, not authority. After verifying a current contract or
major decision record, register its pointer; retire superseded records, remove
useless entries and audit moved or deleted sources. When empty, preview `seed`;
apply only with `--apply`. Do not register code, tests, task history, output,
conversations, temporary research or unsupported claims. Index updates do not
authorize project edits or creation of durable project documents.
