# Private Work State

Use private state only for work that genuinely needs recovery across sessions,
long execution, or stronger coordination. It is not a prerequisite for direct
work and must never be created merely to classify a request.

The standard-library helper is `scripts/private_work_state.py` in this skill
directory. Resolve it from the loaded skill root, never from the project cwd.

It stores records under
`~/.local/state/personal-agent-harness/private-work-state/` by default, or under
`$XDG_STATE_HOME/personal-agent-harness/` when configured. This stable path
avoids Windows Store application virtualization and remains outside project Git
and the versioned harness source. Records identify a repository with a one-way
repo key and a workspace key; they never store absolute paths. A task identity
is independent of the chat session: the same record can be resumed from another
session or tool. Records contain a short goal, scope, status, revision, durable
decision references, next action, compact evidence (including optional
`baseline:head=` / `baseline:branch=` items), blockers, and lifecycle metadata.
Field and list limits reject uncontrolled growth. Each record is at most 32 KiB,
the complete store is at most 2 MiB, and the store accepts at most 200 records.
Do not put prompts, conversation transcripts, secrets, personal data, patient
data, source bodies, command logs, or routine chronology in a record.

Schema 1 record files remain the compatibility view for older helpers: they
contain only the original fields. Revision, workspace identity, and cancelled
status live in a sibling `extensions/` file that older helpers ignore; a current
extension also carries `core_digest`, the digest of the core it was written with.
Cancelled records appear as `blocked` in the schema 1 file. If an older helper
updates the schema 1 file after a newer helper wrote the extension, the next
read records a new revision bound to that observed core so a stale observation
cannot overwrite a later one. Identity changes never silently merge two stores;
use `scripts/link_identity.py` to associate keys. Rolling the helper back can
list and complete schema 1 files; it will not see revision or cancelled
metadata. The installer does not migrate this private store.

## Lifecycle

1. Run `current --project <path>` before creating state. Pass `--id` when known,
   otherwise `--goal` plus the current workspace. The helper returns `current`,
   `none`, or `ambiguous` with named candidates; it does not pick the newest
   active record when more than one still matches, and it does not select a
   record from another workspace when the current workspace has none. `--id`
   narrows the candidates and never bypasses those checks: a completed or
   cancelled id returns `inactive`, and an id recorded in another repository
   returns `other_project` with no record to resume. Read such a record with
   `show` instead of continuing it here. A `current` result also carries
   `workspace_match`; false means the same repository recorded the work in a
   different workspace — another worktree, another module path, or a checkout
   associated with this repository after it moved — so treat it as a
   continuation and re-check that tree rather than assuming this workspace's
   paths. Only the recorded workspace key, or an identity link that maps it,
   proves a match: a repository-level association does not identify the source
   checkout. Reuse a
   matching active record rather than duplicating it. The helper rejects a
   second active record with the same project key, goal, and scope.
2. Run `create` only when recovery state is justified. Creation must not pause
   authorized work or require a process confirmation.
3. Run `update <id>` only at a meaningful change of scope, decision reference,
   next action, evidence, or blocker. Pass `--expected-revision` from the last
   read; omitting it is a conflict. List arguments replace their field;
   `--clear-decision-refs`, `--clear-evidence`, and `--clear-blockers` empty it.
   A revision mismatch is a conflict: re-read and reconcile, do not overwrite
   with a stale snapshot.
4. Run `complete <id> --expected-revision <n>` after the outcome is verified.
   At least one compact evidence item is required. A revision mismatch is a
   conflict. Run `cancel <id> --expected-revision <n>` for explicit abandonment;
   cancelled is not completed. Terminal records are immutable and are deleted
   automatically after seven days by the next mutating command.
5. Read-only commands (`show`, `current`, `list`) never create the store, never
   take its lock, never finish a pending write, and never reconcile an extension
   file. The core record and its extension are separate files that a writer
   replaces one at a time, so a read proves the pair belongs together rather than
   trusting two identical reads: the writer's `.commit` marker must be absent
   immediately before and after the pair, and a newer extension's `core_digest`
   must match the core. A pair that fails either witness is retried, and a store
   that keeps changing, or an interrupted write that is still pending, is
   reported with a non-zero exit instead of returning a hybrid record or a
   fabricated revision: retry, or run any mutating command (`create`, `update`,
   `complete`, `cancel`, `prune`) to complete recovery. A read on a store that
   does not exist returns no records and creates nothing.
6. `current` reports `head_matches`, which is true when the recorded
   `baseline:head=` still equals the current HEAD. That is all it proves: the
   branch, module, staged content, unstaged edits, and untracked files are not
   compared, so a true result is not evidence that an earlier verification still
   holds. Compare the tree and the relevant change set before executing the
   recorded next action.
7. `list` returns compact summaries; `show <id>` returns one complete record.

Every command accepts `--state-root` for isolated verification. A state root
inside a Git repository is rejected.

For a moved project, `scripts/link_identity.py --kind work-state` can explicitly
associate the new path key with existing records. Preview first and apply only
with the expected key. Records are not rewritten, copied, or automatically
merged. The optional identity-link file is separately bounded to 200 links and
32 KiB; ordinary recovery resolves it without writing.
