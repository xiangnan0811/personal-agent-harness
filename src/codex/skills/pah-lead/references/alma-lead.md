# Alma Lead

## Enter native Lead in this conversation

1. Require a trusted local Alma conversation and a user-selected coordinator.
   Exclude workers, shells outside Alma and remote targets. Without host context
   skip Alma commands. Read self status (step 2) before other probes, then
   match the CLI's implicit self to the live conversation:
   `alma:` plus `ALMA_THREAD_ID` takes precedence, otherwise `herdr:` plus
   `HERDR_PANE_ID` or the `HC_TERMINAL_ID` with one `hc:` prefix. Reject
   conflicting or inherited identities. Check `alma lead help` and, for Herdr,
   match the local checkout, workspace and coding pane via `alma herdr workspaces`
   and `alma herdr chats "$workspace"`. Require equivalent verified local project
   binding for an Alma chat. A binary, environment variable or title alone is
   insufficient. Never target a different conversation to activate Lead.
2. Read `alma lead status --json` for self. Reuse a matching active native role,
   including a fresh menu activation. Check conflicting goals and ownership before
   dispatch. `not a lead` can also describe a worker. Distinguish no registration
   from transport errors. For an exit request or off event skip entry and
   follow Exit below. Native skill matches or reports alone never initiate work.
3. On explicit entry with confirmed inactive or absent registration, and for a
   takeover only after exclusive coordination is established, use the
   supported current-session control automatically, once, without a second prompt
   or menu step. For Alma CLI use `alma lead start` without `--lead` or a goal.
   **Before starting**, run the host check below. Herdr activation can add or
   repair the Lead entries in Claude and Codex profiles even for an OMP pane.
   Never edit settings or use `spawn` to activate.
4. Recheck self status. Require the same live ref, `lead.active` true and native
   mode semantics. On builds where CLI self-start suppresses the menu reminder,
   immediately apply its dedicated role yourself: coordinate through Alma only,
   no direct execution. Do not wait for a duplicate message. A `Leading` receipt
   or thread registration alone proves neither activation nor tool enforcement.
   Honor actual restrictions even if activation was partial. Reconcile uncertain
   results before any dispatch or retry and report unresolved state.

Judge entry unavailable only from failed status, start or host check, or absent
Alma context, never from a partial probe. On unavailable entry explain the gap.
In an Alma conversation, a Lead request whose native entry is unavailable means
asking before doing the assignment's work directly. Outside Alma or in
confirmed ordinary mode continue permitted ordinary work unless it requires
independent sessions or native Lead. Never simulate Lead or install services.
After an uncertain transition keep native restrictions, withhold dispatch and
reconcile status before resuming affected actions. Continue unaffected
coordination.

### Host check

Alma owns its gate script (`~/.config/alma/leads/`), inert outside lead-mode
panes; its refresh needs no authority. Protect the user's profile entries.
Herdr activation syncs the gate; an Alma chat (`alma:` self) start has not, so
it and a host with hook management disabled are eligible unless the running
build says otherwise. Otherwise check read-only, for each existing `.claude` and
`.codex` directory in the hook home, only `hooks.PreToolUse` in `settings.json`
and `hooks.json` respectively. A missing file has no entry.

```sh
q='[.hooks.PreToolUse[]? | [.hooks[]?.command // ""
  | select(test("^sh \u0027[^\u0027]*/\\.config/alma/leads/lead-gate\\.sh\u0027 (claude|codex)$"))]
  | select(length > 0)]'
jq -c "$q" ~/.claude/settings.json; jq -c "$q" ~/.codex/hooks.json
```

- Exactly one group containing one command that runs
  `~/.config/alma/leads/lead-gate.sh` with that platform (`claude`, `codex`):
  start leaves the profiles unchanged, so proceed. Print only these commands.
- Missing, duplicate or differing entries need authority for that change or the
  ordinary path. Never reverse-engineer Alma's bundled code; help output, prior
  use or another pane cannot replace this check.
- The gate binds only hosts whose hooks Alma manages. Elsewhere, such as OMP,
  enforce the dedicated role yourself.

### Exit

Stop new dispatch and preserve existing writers and pending effects. For a user
request to return to ordinary work, if this verified self is still active and
side effects are permitted, run `alma lead stop` once without a target override.
For a menu deactivation do not stop again. Confirm the same ref is inactive and
restrictions released before direct work. Reconcile pending reports and writes.
Never infer cancellation, restart on a late report or toggle on task completion.

## Bind the run

Use only this assignment's verified members. Exclude earlier threads even when
titles match. Use `--lead "$lead_ref"` only for authorized status lookups.

Check native capacity before spawning, counting all unarchived children across
assignments (60 on Alma 0.4.3177, check the installed version). At capacity use
a suitable existing worker or serialize. Never archive unrelated threads to
make room. Launch one at a time to establish membership, then run independent
work concurrently.

For Herdr coding agents only, set `workspace` to the authorized existing local
workspace ID, `project` to the verified absolute checkout and `agent` to an
available permitted coding agent such as `omp` or `codex`. Omit remote placement,
automatic computer selection and workspace creation. `--agent alma` can inherit
another project and ignore these placement flags. Do not use an Alma chat
without separate verification of project binding before giving it any material.
Start with a read-only brief that cannot make changes before registration.
When write work follows, keep that brief to placement and baseline so the
worker is idle when its grant arrives.

```sh
alma lead spawn --workspace "$workspace" --cwd "$project" --agent "$agent" \
  "Check parser" --file - <<'EOF'
Inspect the local parser read-only. No network or delegation.
Report checkout path, revision, checks, findings and gaps.
EOF
alma lead status --json
```

Match each spawn receipt to the lead's JSON by number, ref and agent.
Confirm placement, workspace, scope and revision before sending write authority
to a registered worker. Herdr can deliver a brief before registration fails.
On a failed or ambiguous launch, reserve the scope and reconcile both Lead status
and `alma herdr chats "$workspace"` against the launch, including unregistered
chats. Confirm actual state before retrying. Never guess from a title alone.

## Wait and communicate

From current status select only this run's `working` or `starting` refs.
Keep `needs_you` on the board and address its blocker separately. Including
it in `--any` can return immediately while another worker is running. With
no runnable refs, handle results and blockers without calling wait. Prefer
interruptible waits. For two running workers set `first` and `second` to their
refs. For one pass just that ref.

```sh
alma lead wait "$first" "$second" --any --timeout 9m
```

Timeout (exit 2) or interruption can leave workers running. Reconcile
status on return or native wakeup. Rebuild the running set before waiting
again. Avoid polling. Check each report or last reply against the
assignment, actual results and unresolved requests such as `needs_you`.
Use a targeted read for missing evidence. Cite the lead and child refs,
observed state and relevant reply when reporting progress.

```sh
alma lead send "$first" "Include the failing input in your report."
alma lead read "$first" --limit 10
```

Check warnings and steering feedback. If a mid-turn send is rejected or
delivery is uncertain, reserve the writer's scope. A revoked permission ends
immediately. Use available safe interruption controls for affected work and
report any inability to stop it. Hold dependent work, check for receipt at
the next safe pause, deliver any missing update
and verify acknowledgment and affected results. A busy worker is not a reason
for a replacement: wait for it, or interrupt it safely. Relay through the lead
when direct communication is unavailable or unverified.

End this assignment without changing native mode or worker histories. Stopping
Lead mode does not establish that workers have stopped writing.

## Manual transfer

Follow [transfer.md](transfer.md) only on user request. `attach` can remove a
thread from its previous lead. Check user designation, project, capacity and
release by any prior coordinator before attaching. Verify membership afterward.
`handoff` can start another chat with a summary. Neither command proves control
transfer or replaces the verified PAH snapshot. A late report or wakeup must
never restart dispatch by the former lead.
