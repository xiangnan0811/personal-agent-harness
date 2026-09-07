# Private Work State

Use private state only for work that genuinely needs recovery across sessions,
long execution, or stronger coordination. It is not a prerequisite for direct
work and must never be created merely to classify a request.

The standard-library helper is:

```text
$CODEX_HOME/skills/work-governance/scripts/private_work_state.py
```

It stores records under
`~/.local/state/personal-agent-harness/private-work-state/` by default, or under
`$XDG_STATE_HOME/personal-agent-harness/` when configured. This stable path
avoids Windows Store application virtualization and remains outside project Git
and the versioned harness source. The project path is represented only by a
one-way key. Records contain a short
goal, scope, status, durable decision references, next action, compact evidence,
blockers, and lifecycle metadata. Field and list limits reject uncontrolled
growth. Each record is at most 32 KiB, the complete store is at most 2 MiB, and
the store accepts at most 200 records. Do not put prompts,
conversation transcripts, secrets, personal data,
patient data, source bodies, command logs, or routine chronology in a record.

## Lifecycle

1. Run `current --project <path>` before creating state. Reuse a matching active
   record rather than duplicating it. The helper rejects a second active record
   with the same project key, goal, and scope.
2. Run `create` only when recovery state is justified. Creation must not pause
   authorized work or require a process confirmation.
3. Run `update <id>` only at a meaningful change of scope, decision reference,
   next action, evidence, or blocker. List arguments replace their field;
   `--clear-decision-refs`, `--clear-evidence`, and `--clear-blockers` empty it.
4. Run `complete <id>` after the outcome is verified. At least one compact
   evidence item is required. Completed records are immutable and are deleted
   automatically after seven days on a later command.
5. `list` returns compact summaries; `show <id>` returns one complete record.

Every command accepts `--state-root` for isolated verification. A state root
inside a Git repository is rejected.

For a moved project, `scripts/link_identity.py --kind work-state` can explicitly
associate the new path key with existing records. Preview first and apply only
with the expected key. Records are not rewritten, copied, or automatically
merged. The optional identity-link file is separately bounded to 200 links and
32 KiB; ordinary recovery resolves it without writing.
