# Retrieval Policy

The project index lives under
`~/.local/state/personal-agent-harness/project-memory/` by default, or under
`$XDG_STATE_HOME/personal-agent-harness/` when configured; a set
`PERSONAL_AGENT_HARNESS_HOME` takes precedence over both. Recovery state
(`private_work_state.py`) deliberately ignores both overrides. A symlinked or
reparse-point `--project` path is refused. This stable path
avoids Windows Store application virtualization. The cache must remain outside
the protected target checkout (or supplied non-Git directory), not merely
outside the invoking module. Explicit caches may live in an unrelated checkout's
proven ignored/untracked subtree, including source-local verification scratch.
Require that containing worktree's directory-boundary ignore rule and empty
index selection; reject links, malformed metadata and Git command errors.
This path-based exception applies equally to CLI/environment-selected roots;
global defaults remain unchanged. Missing-cache reads create nothing.
Indexes are keyed by local Git identity (common git directory or path).
Worktrees of the same checkout share an index. Independent clones of the same
remote do not share an index unless explicitly linked. Search and audit read
every local index that belongs to the checkout, so a later repository-level
index does not hide a still-present path-keyed module index. Duplicate ids
keep the first still-valid pointer; retire and remove locate the owning
index. Sources are stored
relative to the repository root and resolved only against that root. A remote
is a repository clue, not a merge key. Legacy path-keyed and root-commit
indexes remain readable for the same checkout; they are never silently merged
across clones. The project path is represented in stored data only by one-way
keys.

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
Persisted `keywords` must be a JSON array of strings; an empty array is valid.
Other containers, scalars, null, and non-string elements are rejected with a
controlled JSON error without rewriting the index.

A moved project can explicitly link its new path key to an existing private
index with the sibling `work-governance/scripts/link_identity.py` helper.
Preview first, then apply with the displayed expected key. Existing index
bodies stay in place except that linking rewrites legacy pointers to
repository-relative paths and records `source_base=repo`. Origin comes from
the index key, an explicit `--source-base`, or a unique recorded heading, not
from a missing anchor, a same-named file, or the process cwd. Ambiguous
legacy pointers are refused. The converted index is accepted before the
identity alias is written; a size or validation failure leaves no alias.
An occupied destination is rejected rather than merged. The optional
identity-link file is separately bounded to 200 links and 32 KiB.

## Matching

Search is lexical, not semantic. Case-folded terms are matched against topic,
keywords, anchor, scope, and source, with conservative English suffix folding so
that `tests`, `testing`, and `tested` still reach `test`. Non-ASCII terms match
by substring. A paraphrase that shares no term does not match, so an empty
result is not evidence that no convention exists.

## Result meanings

- `matches`: read only the returned current sources, up to the requested limit.
  `degraded` plus `stale_pointers` means some matching files were missing;
  remaining results are still usable but not a complete success.
- `degraded`: matching entries existed but every matching source was missing.
  Do not treat this as "no decision."
- `no_relevant_records`: a valid index has no applicable match. Continue with a
  bounded search of current project authority; the index is an accelerator, not
  the only channel.
- `no_index`: no private index exists yet; use current repository discovery and
  register only verified durable sources that are actually useful. The helper
  `seed` command previews pointers from `AGENTS.md`, `docs/architecture.md`,
  `docs/contracts/`, and `docs/decisions/` without scanning task history.
  Each source's first non-blank heading supplies its topic and keywords
  (duplicates and over-long tokens dropped); a heading too long for an exact
  anchor is registered without one. `seed --apply` validates every candidate
  first and writes all of them or none.
- `needs_link`: an unscoped remote or root-commit index exists. Do not treat it
  as this checkout's memory; associate it explicitly with `link_identity.py`.
- Non-success outcomes also carry a `hint` field naming the next step: seed
  pointers (`no_index`), search current authority directly rather than re-seeding
  (`no_relevant_records`), repair the listed sources (any `degraded` result with
  stale pointers, and audit `issues`), or link the identity (`needs_link`).
  Report that hint instead of concluding that the project has no convention.
- command error with exit code 2: the index structure is unreadable. Do not
  translate this into "the project has no decision."
  Invalid cached field types also produce a controlled JSON error; read/search
  commands do not rewrite the damaged index.

Inactive entries are excluded from ordinary search. Use them only when the user
specifically asks for decision history. Run `audit` to identify missing or
unsafe source pointers without reading source bodies.
