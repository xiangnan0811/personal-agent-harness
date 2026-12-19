# Explicit continuation handoff

Export only when requested. A handoff carries the execution contract in the compact form below, not a transcript or an authorization expansion; this file is self-contained for export and pickup. [Upstream adaptation](upstream-notices.md).

## Destination

The normal destination is `<current-checkout-root>/.agent-state/handoffs/<unique-work-id>.md`, not disposable scratch or a global tool home. A configured custom recovery root stays project-local. The helper below checks that the root is project-local, untracked and ignored, accepts nonempty UTF-8 Markdown of at most 32 KiB, and creates the file exclusively. An occupied, linked, tracked, unignored or otherwise unsafe location is a storage blocker: do not overwrite it, auto-ignore it or fall back elsewhere.

Each checkout and worktree has its own store. A linked worktree that its host may delete (for example a T3 Code thread worktree) takes its handoffs with it—whether stored in default `.agent-state` or another safe custom `--state-root` inside that checkout: say so when returning the path, so the worktree is kept until the work finishes or continuation is durably preserved outside it (session-only pickup is not durable).

## Record ID

Pass `--id` only when an existing recovery record represents this same pending work in this workspace. Check with `private_work_state.py current --project <path>` (passing the same `--state-root <root>` when using a configured custom recovery root) under the [recovery lookup rules](private-state.md#lifecycle): `workspace_match: true` establishes the workspace, but still compare the record's goal, scope and next action with the handoff work; knowing an ID or finding a record in the same checkout is not enough. Otherwise—an unrelated active or completed record, an ambiguous lookup, a different workspace, or no record—omit `--id` and unrelated record references; the helper generates a fresh collision-resistant ID. A denied or unavailable lookup is a blocker, not a result of `none`. Do not create or update a JSON task record merely to export a handoff.

If `handoffs/<record-id>.md` already exists from an earlier handoff of the same record, it is owned by this work: when you know it was already picked up and the recovery record now carries its content, delete it and export again; otherwise—including when you are unsure—omit `--id` and cite the record ID in the new handoff body, which changes nothing existing.

The PAH method requires the installed work-governance `scripts/private_work_state.py` helper and its `export-handoff` command. Resolve the helper from the selected installed skill root, not from the project cwd. Supply nonempty UTF-8 Markdown on standard input, at most 32 KiB. For example, set `WORK_GOVERNANCE_SKILL_ROOT` to the absolute directory containing the selected installed work-governance `SKILL.md`, and `PROJECT` to the current project path; replace the example body with the actual compact continuation:

```bash
python3 "$WORK_GOVERNANCE_SKILL_ROOT/scripts/private_work_state.py" export-handoff --project "$PROJECT" <<'HANDOFF'
# Continuation
Goal: Complete the authorized change described in the project specification.
Authority: The current request authorizes implementation and targeted verification.
Workspace: Record the actual checkout and candidate identity here.
Evidence: Record the observed checks and outstanding gaps here.
Next action: Continue the authorized work after validating the current candidate.
References: Record the exact authoritative paths here.
HANDOFF
```

Add `--id <verified-record-id>` only as described above; optionally pass `--state-root <root>` for an explicitly selected safe project-local root. On success the command returns JSON with `result.id`, `result.path`, and an empty `pruned` array. It derives and exclusively creates the final file, performs the root safety preflight, and does not lock, prune, recover or mutate JSON records. Generic file-tool parent creation is not a safety or exclusive-creation check.

If the helper or recovery lookup is missing or denied, or the target is unsafe or occupied by something other than this work's own consumed handoff, stop and report the concrete blocker. Preserve existing handoffs and records. Do not use Claude Write/Edit, arbitrary shell redirection to the target, replacement rename, or any other fallback lacking proven final-path no-clobber behavior.

A verified native handoff may substitute for the PAH method only if its actual placement, continuation content, authorization, lifecycle and final-path no-clobber behavior satisfy this contract. A same-name command or a user-reported native feature alone does not establish equivalence; ordinary Claude Write is not eligible. If native output cannot meet the contract, explain the mismatch and use the available authorized PAH method; do not install or reconfigure a provider implicitly.

## Compact content

Use pointers to existing authority and include only what the next implementer needs:

- **Goal / agreement:** settled major choices with reasons, scope/exclusions, acceptance and source paths; distinguish proposals and genuinely unresolved decisions.
- **Authority:** permitted edits/checks and restricted data/dependency/Git/external actions, plus agent-owned technical choices.
- **Workspace / candidate:** exact project/worktree/module and relevant branch/base/HEAD where available; identify staged, unstaged and necessary untracked content or its reliable identity. HEAD equality alone never proves candidate equality.
- **Evidence:** observed or supplied candidate-bound checks, conditions, findings and repairs; identify unrun checks, remaining findings and evidence gaps. Do not copy bulky logs.
- **Next action:** exact pending work, jobs and approvals, with owner/status where applicable, dependency frontier/blockers and minimum useful resume steps.
- **Referenced artifacts:** authoritative spec/code pointers, any non-default recovery `--state-root` holding a referenced recovery record, and necessary scratch tickets/reports with exact paths. Note retention needs.

Distinguish durable continuation from live jobs and pending approvals: recording
them neither completes nor cancels jobs, and does not grant approval. Validate their
actual state on pickup rather than assuming they survived the session.

No secrets, private datasets, full source bodies, hidden reasoning, transcripts or routine process chronology. Redact sensitive evidence while retaining enough to act.

## Return and pickup

Return the exact path and a concise instruction such as “Read this handoff and its authority pointers; validate the current candidate, then continue the authorized next action.” Do not automatically compact, clear or launch a session.

On pickup validate current workspace/candidate and authorization without reopening settled choices; reuse evidence still valid for that candidate and conditions. If the handoff names a recovery record, check it with `private_work_state.py current --project <path> --id <id>` (plus the recorded `--state-root <root>` when non-default), then keep it current and complete it when the work finishes. Missing references are evidence gaps: report them and rediscover facts or restore the needed artifact, never invent agreement. Pending handoffs survive scratch cleanup; retain still-needed referenced scratch. JSON record pruning never sweeps arbitrary handoffs. A handoff is owned by the work it continues: delete it once that work is finished, or earlier once its referenced recovery record carries the content, never while only a session holds it; a read-only pickup deletes nothing. Continuing implementation follows [execution](execution.md) and [completion](completion.md).
