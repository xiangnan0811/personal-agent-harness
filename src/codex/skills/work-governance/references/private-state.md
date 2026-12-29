# Private Work State

Use private state only for work that genuinely needs recovery across sessions,
long execution, or stronger coordination. It is not a prerequisite for direct
work and must never be created merely to classify a request.

The standard-library helper is `scripts/private_work_state.py` in this skill
directory. Resolve it from the loaded skill root, never from the project cwd.

The dedicated default is `<current-checkout-root>/.tmp/handoffs/`. Module
invocations share their checkout's store; each worktree has its own store.
Non-Git projects use the explicit project directory. Private means untracked
and nonpublic, not global. Recovery ignores XDG and harness-home overrides;
project-memory/profile caches retain their global defaults.
Records identify a repository and workspace through one-way keys, never
absolute paths. Existing workspace-relative identity is preserved, not rekeyed.
A task identity is independent of the chat session and can be resumed from
another session or tool. Records contain a short goal, scope, status, revision,
durable decision references, next action, compact evidence (including optional
`baseline:head=` / `baseline:branch=`), blockers and lifecycle metadata.
Field and list limits reject uncontrolled growth. Each record's core and extension
together are at most 32 KiB, checked before staging or extension-only replacement;
the complete store is at most 2 MiB, and the store accepts at most 200 records.
Do not put prompts, conversation transcripts, secrets, personal data, patient
data, source bodies, command logs, or routine chronology in a record.

Schema 1 record files remain the compatibility view for older helpers: they
contain only the original fields. Revision, workspace identity, and cancelled
status live in a sibling `extensions/` file that older helpers ignore; a current
extension also carries `core_digest`, the digest of the core it was written with.
Cancelled records appear as `blocked` in the schema 1 file. If an older helper
updates the schema 1 file after a newer helper wrote the extension, the next
read derives a revision bound to that observed core so a stale observation
cannot overwrite a later one. Identity changes never silently merge two stores;
use `scripts/link_identity.py` to associate keys. Rolling the helper back can
list and complete schema 1 files; it will not see revision or cancelled
metadata. The installer does not migrate this private store.

## Lifecycle

1. Before lookup when authorized access to legacy default state is needed, the
   agent runs `prepare --project <path>` to migrate eligible state; this is
   internal, not a new user step. Run `current --project <path>` before creating
   state. Pass `--id` when known.
   Otherwise run it without `--goal` and judge the returned candidates' goals,
   scope and next action yourself: `--goal` is an exact-text filter, so a
   reworded goal returns `none` and can lead to a duplicate record. The helper
   returns `current`, `none`, or `ambiguous` with named candidates; it does not
   pick the newest active record when more than one still matches, and it does
   not select a record from another worktree or module path of the same
   repository when the current workspace has none. After an explicit identity
   link, records from the linked earlier locations at the same module path are
   candidates. `--id`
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
   cancelled is not completed. Terminal records are immutable. Delete only a
   known terminal record with `prune --project <path> --id <id> --expected-revision <n>`;
   this is immediate and targeted. Bare `prune` reconciles pending writes only;
   there is no age-based sweep.
5. Read-only commands (`show`, `current`, `list`) never create the store, never
   take its lock, never finish a pending write, and never reconcile an extension
   file. The core record and its extension are separate files that a writer
   replaces one at a time, so reads check writer markers and consistency before
   applying the legacy compatibility fallback. The writer's `.commit` marker must be absent
   immediately before and after the pair. A matching `core_digest` binds a
   current extension to its core; extensions predating that digest can match by
   timestamp/status. A mismatch without a commit marker is retried. If the same
   mismatched pair is read twice, the helper supports an older schema 1 writer
   by returning the observed core with a derived revision, without rewriting
   the extension. This compatibility fallback also applies when a stale digest
   is present. A conflicting cancelled extension cannot reactivate work unless
   the core has a valid update time later than cancellation.
   A changing pair or pending commit marker is reported with a non-zero exit.
   Retry, or run a mutating command (`create`, `update`, `complete`, `cancel`,
   `prune`) to finish pending recovery. Malformed record field types and non-object
   core or extension JSON return a controlled error with exit code 2 without
   rewriting either file; a damaged extension is not treated as absent. A read on a
   store that does not exist returns no records and creates nothing.
6. `current` reports `head_matches`, which is true when the recorded
   `baseline:head=` still equals the current HEAD. That is all it proves: the
   branch, module, staged content, unstaged edits, and untracked files are not
   compared, so a true result is not evidence that an earlier verification still
   holds. Compare the tree and the relevant change set before executing the
   recorded next action.
7. `list` returns compact summaries; `show <id>` returns one complete record.

Recovery commands accept `--project` and `--state-root`. `create` and `current`
require `--project`, even when `--state-root` is supplied. `prepare` and
`export-handoff` accept `--project` only; export creates an independent handoff.
Other commands require either an explicit project or an explicit state root;
there is no implicit cwd selection. For those other commands, omitting both
returns exit 2, `Default recovery storage requires --project`. When both are
supplied, both are validated. Use project-aware normal commands:

```text
private_work_state.py current --project <project>
private_work_state.py show <id> --project <project>
private_work_state.py update <id> --project <project> --expected-revision <n> --next-action <action>
```

Dedicated project-local roots must have a positively verified ignored directory
boundary and no tracked entries, including deleted-but-indexed files. Git must
also ignore each file written or published, including migration destinations. Linked,
reparse, malformed Git metadata, checkout-root, `.git` descendant and project
ancestor roots are rejected. Git failures are errors, never permission to write.
Configure precise exclusions through authorized setup; the helper never adds
ignore rules, force-writes or chooses a fallback. Existing local stores pass
safety checks before reads; absent reads create no directory, lock or ignore entry.
These checks are ordinary filesystem safety, not a race-proof security boundary
or protection against an owner later force-adding private files.

Read-only access to legacy-only checkout-local `.agent-state/` reads the old
store with a warning and changes nothing. Mixed nonempty JSON stores require
`prepare` on authorized access; do not guess a combined result. On authorized
default access, `prepare --project <path>` migrates eligible state to
`.tmp/handoffs/` without overwriting; preserve unknown content, conflicts and busy
locks and report blockers. Migration uses hardlinks and may leave the old lock
sentinel; never unlink it manually. Explicit `--state-root` remains isolated for
inspection of diagnostic/test/legacy stores and does not import or migrate them.
Never search, copy, move or merge old global stores or remote-matching clones;
installation does not scan or migrate recovery state.

For a moved project, `scripts/link_identity.py --kind work-state` can explicitly
associate the new path key with existing records. Preview first and apply only
with the expected key. Records are not rewritten, copied, or automatically
merged. The optional identity-link file is separately bounded to 200 links and
32 KiB; ordinary recovery resolves it without writing.

If a checkout moves with its `.tmp/handoffs` recovery state, explicitly associate its identity
using this same-store mechanism. Preview and rejected apply create nothing and
preserve all record/extension bytes; authorized association remains locked.

## Closeout

On completion or confirmed abandonment, remove this task's spent Markdown and
retire its terminal records once no pending dependency, recovery or retention
need remains. Verify ownership, consumers, Git status and link safety immediately
before deletion. Keep uncertain items and report why. Read-only work deletes nothing.
Use the targeted prune above with the inspected `--state-root` for a custom or
legacy store. If the same ID remains in the legacy store during default-store
cleanup, finish the migration with authorized `prepare` and recheck the revision.
Never migrate unrelated work for scoped cleanup. An interrupted
retirement leaves a `.retire` marker for locked recovery. Explicit `pah-cleanup`
handles leftovers within its requested scope.

For the default store use `tidy --project <path>` to remove empty directories
under lock. Never remove the shared root by hand or unlink `.store.lock`.
Only remove `.tmp/` itself if empty, PAH-owned and no longer in use.

## Explicit handoff storage

Explicit handoffs live in checkout-local `.tmp/handoffs/`, independent of a
custom JSON recovery root. Export never overwrites a handoff or creates or
updates JSON task records; record pruning never sweeps handoff files.
