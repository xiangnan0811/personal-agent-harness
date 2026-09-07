# Retrieval Policy

The project index lives under
`~/.local/state/personal-agent-harness/project-memory/` by default, or under
`$XDG_STATE_HOME/personal-agent-harness/` when configured. This stable path
avoids Windows Store application virtualization and remains outside project Git
and the versioned harness source. The project path is represented in stored data
only by a one-way key.

Each entry contains only:

- a stable id, kind, topic, keywords, and applicability scope;
- a project-relative path and optional heading or symbol anchor;
- current, superseded, or historical status;
- an optional replacement id and update time.

The helper never copies document bodies, search queries, results, transcripts,
source code, task history, or command logs into the index. Registration fields
are supplied by the caller, so topics, keywords, scopes, and anchors must not
contain secrets, personal data, patient data, prompt text, or document excerpts.
An index accepts at most 128 entries and 128 KiB. The complete private index
store is capped at 4 MiB. Read, search, and audit operations do not write state.

A moved project can explicitly link its new path key to an existing private
index with the sibling `work-governance/scripts/link_identity.py` helper.
Preview first, then apply with the displayed expected key. Existing index
bodies stay in place. An occupied destination is rejected rather than merged.
The optional identity-link file is separately bounded to 200 links and 32 KiB.

## Result meanings

- `matches`: read only the returned current sources, up to the requested limit.
- `no_relevant_records`: a valid index has no applicable match; continue when
  the task is otherwise clear.
- `no_index`: no private index exists yet; use current repository discovery and
  register only verified durable sources that are actually useful.
- command error with exit code 2: retrieval failed. Do not translate this into
  "the project has no decision."

Inactive entries are excluded from ordinary search. Use them only when the user
specifically asks for decision history. Run `audit` to identify missing or
unsafe source pointers without reading source bodies.
