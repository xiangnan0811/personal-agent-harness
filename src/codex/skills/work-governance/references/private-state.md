# Private Work State

Use private state only for work that genuinely needs recovery across sessions,
long execution, or stronger coordination. It is not a prerequisite for direct
work and must never be created merely to classify a request.

The standard-library helper is `scripts/private_work_state.py` in this skill
directory. Resolve it from the loaded skill root, never from the project cwd.

The dedicated default is `<current-checkout-root>/.agent-state/`. Module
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
   replaces one at a time, so reads check writer markers and consistency before
   applying the legacy compatibility fallback. The writer's `.commit` marker must be absent
   immediately before and after the pair. A matching `core_digest` binds a
   current extension to its core; extensions predating that digest can match by
   timestamp/status. A mismatch without a commit marker is retried. If the same
   mismatched pair is read twice, the helper supports an older schema 1 writer
   by returning the observed core with a derived revision, without rewriting
   the extension. This compatibility fallback also applies when a stale digest
   is present; stability does not prove which writer produced the content.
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

Every command accepts `--project` and `--state-root`. `create`, `current` and
`export-handoff` require `--project`, even when `--state-root` is supplied.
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
boundary and no tracked entries, including deleted-but-indexed files. Linked,
reparse, malformed Git metadata, checkout-root, `.git` descendant and project
ancestor roots are rejected. Git failures are errors, never permission to write.
Configure precise exclusions through authorized setup; the helper never adds
ignore rules, force-writes or chooses a fallback. Existing local stores pass
safety checks before reads; absent reads create no directory, lock or ignore entry.
These checks are ordinary filesystem safety, not a race-proof security boundary
or protection against an owner later force-adding private files.

Explicit `--state-root` can inspect a diagnostic/test/legacy store. It does not
import or migrate it. Never automatically search, copy, move or merge old global
stores, including remote-matching clones. Source installation performs no recovery
migration; report that fact when an old store is needed.

For a moved project, `scripts/link_identity.py --kind work-state` can explicitly
associate the new path key with existing records. Preview first and apply only
with the expected key. Records are not rewritten, copied, or automatically
merged. The optional identity-link file is separately bounded to 200 links and
32 KiB; ordinary recovery resolves it without writing.

If a checkout moves with its `.agent-state`, explicitly associate its identity
using this same-store mechanism. Preview and rejected apply create nothing and
preserve all record/extension bytes; authorized association remains locked.

## Explicit handoff storage

Only on an explicit handoff request, use the installed work-governance
`scripts/private_work_state.py export-handoff --project <project>` helper to
exclusively create `<recovery-root>/handoffs/<unique-work-id>.md`, containing
nonempty UTF-8 Markdown of at most 32 KiB supplied on stdin. The handoff
method gives the invocation and content procedure. Reuse a record
ID or reference only after verifying the same pending work and current workspace
under the lifecycle lookup rules above; pass that verified ID with `--id`.
Without a verified match, omit `--id` so the helper generates a fresh ID, and
omit unrelated record references. The helper applies root safety preflight,
never overwrites a handoff, and does not lock, prune, recover, create or update
JSON task records. A failed or denied lookup is not evidence of no match.

If the helper or lookup is missing or denied, or the target is unsafe or
occupied, stop and report the concrete blocker. Do not fall back to Claude
Write/Edit, shell redirection to the target, replacement rename or another
unsafe primitive.
A native equivalent is eligible only when its final-path no-clobber behavior
and the full handoff contract are verified; ordinary Claude Write is not eligible.

Carry the execution contract, exact current candidate/workspace evidence,
pending action and authoritative source pointers, not transcripts or secrets.
Process reports/tickets stay in scratch and are referenced rather than copied.
Return the exact handoff path and a concise resume instruction; do not clear,
compact or launch a session automatically.

On pickup, validate current facts without reopening settled choices. Missing
references are evidence gaps: rediscover facts or restore the needed artifact,
never invent agreement. Pending handoffs survive scratch cleanup; record pruning
does not sweep arbitrary handoff files. After successful pickup and no further
need, authorized cleanup deletes only that explicitly owned handoff.
