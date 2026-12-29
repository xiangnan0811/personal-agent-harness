# Explicit continuation handoff

Export only when requested. A handoff carries a compact execution contract, not a transcript or an authorization expansion. [Upstream adaptation](upstream-notices.md).

## Destination and association

Export to `<current-checkout-root>/.tmp/handoffs/<uuid>.md`. The helper checks the destination is project-local, untracked and ignored, rejects unsafe or occupied paths and creates the final file exclusively. It accepts nonblank UTF-8 Markdown with no NUL and at most 32 KiB. Do not overwrite, auto-ignore or fall back elsewhere if safety checks fail. Each checkout has its own destination; a removable worktree takes the handoff with it. Return that limitation and retain the worktree until work finishes or continuation is durably preserved outside it; session-only pickup is not durable.

A handoff UUID is independent of any JSON recovery record. Do not create or update a record just to export. Follow [private state](private-state.md) for association. Before authorized migration of checkout-local legacy data run `prepare --project <path>` separately. Pass any configured `--state-root <root>` on both the initial lookup and every ID recheck. Use `current --project <path>` without `--goal`, or `current --project <path> --id <id>` if the ID is known. For an ambiguous result compare candidate summaries, then recheck the unique matching candidate with `--id`. Associate only when the rechecked record is active, `workspace_match` is true and goal, scope and next action match. Otherwise include no association. A denied or unavailable lookup is a blocker, not `none`. Put a verified record ID and any custom recovery `--state-root` in the body, never in export arguments.

Resolve `scripts/private_work_state.py` from the selected installed work-governance skill root, not the project cwd. Supply the actual content on standard input:

```bash
python3 "$WORK_GOVERNANCE_SKILL_ROOT/scripts/private_work_state.py" export-handoff --project "$PROJECT" <<'HANDOFF'
# Continuation
Snapshot: Insert the observed date and time with UTC offset or Z (ISO 8601).
Pickup: Read the receiving installation's work-governance/references/handoff.md and check current authority before continuing.
Goal and agreement: Record the actual goal, settled choices, reasons and scope.
Authority: Record permissions and restrictions.
Workspace: Record the exact checkout and candidate identity.
Evidence: Record checks, remaining findings and gaps.
Next action: Record pending work, jobs, approvals and their status.
References: Record exact authoritative and necessary artifact paths.
HANDOFF
```

Use only `--project` for export, never `--id` or `--state-root`. The helper returns the created path and independent ID; it does not create or update JSON records. Generic file-tool parent creation is not exclusive creation. If the helper, authorized lookup or safe destination is unavailable, report the blocker and preserve existing state; do not substitute an unproven write. A native method may substitute only when its actual placement, content, authorization, lifecycle and final-path no-clobber behavior satisfy this contract.

## Content and pickup

Write the snapshot time in the Markdown before export. If the clock is unavailable, say so. Accept older handoffs without a timestamp. Never select a task or trust evidence by recency alone.

Include exact project/worktree and candidate identity (including relevant staged, unstaged and untracked changes), goal, acceptance, settled decisions and reasons, exclusions, permissions, observed candidate-bound evidence, remaining findings, and exact next action. Include authoritative source paths and necessary scratch artifacts with their retention needs. Reference only artifacts actually needed and verify their paths; do not copy bulky logs, secrets, private data, source bodies, hidden reasoning or transcripts.

Record pending jobs and approvals with owner and known status. Recording does not complete or cancel jobs or grant approval; pickup checks their actual state rather than assuming they survived. Include the pickup instruction, installed method path, verified record ID if any and custom recovery root. Before export check that a fresh session can identify the next authorized action without conversation history. Return the exact absolute path with instructions to read the receiving installation's handoff method, the snapshot and authority pointers, validate the candidate and authorization, then continue. Do not automatically compact, clear or launch a session.

On pickup, validate workspace, candidate, authorization, referenced artifacts, jobs and approvals; reuse evidence still valid for the candidate and conditions without reopening settled decisions. Check any named record with `current --project <path> --id <id>` and its recorded custom `--state-root` if applicable. A missing reference is an evidence gap: report it and rediscover facts or restore necessary material, never invent agreement. If a referenced old `.agent-state/handoffs/<name>.md` is missing after authorized migration, check `.tmp/handoffs/legacy-<name>.md` for a migrated collision and `.tmp/handoffs/<name>.md` otherwise. Verify task and workspace before use. Preserve and report ambiguous candidates.

After successful export, retire a prior handoff only when it is known consumed and superseded. The caller removes spent Markdown once the work finishes and no recovery or other consumer needs it; retain referenced scratch while needed. Use scoped `pah-cleanup` as a fallback when explicitly authorized. Use `tidy --project <path>` for empty recovery directories. Never remove the shared root directly or unlink `.store.lock`. Read-only pickup deletes nothing, and JSON pruning never sweeps handoffs.
