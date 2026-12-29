# Alma Lead

Use this from the designated lead for one user-requested run in one local
project. Workers report back to that lead and never start another Lead.

## Bind the run

```sh
alma lead help
alma herdr workspaces
alma lead status --json
```

Match the current conversation to the native lead ref. A worker's default
status can say `not a lead`. Use `--lead "$lead_ref"` for an authorized lookup.
Use thread controls without toggling native Lead mode. `alma lead start` can
install persistent Claude and Codex hooks. Never activate it for this method or
disable an existing gate. Respect its restrictions, including on Python handoff
helpers. Report blocked operations without bypassing them. If no lead exists,
`spawn` can register one on supported hosts. Verify the caller and capability
first. Resolve conflicting goals before sharing any material. Exclude earlier
threads even when titles match.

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
and verify acknowledgment and affected results. Relay through the lead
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
