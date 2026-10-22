# Explicit continuation handoff

Export only when requested. A handoff carries the [execution contract](execution.md), not a transcript or an authorization expansion. [Upstream adaptation](upstream-notices.md).

## Select and safely create the destination

Follow [private state](private-state.md) for the recovery root, safety preflight, size bound and lifecycle. The normal destination is `<current-checkout-root>/.agent-state/handoffs/<unique-work-id>.md`, not disposable scratch or a global tool home. A configured custom normal recovery root stays project-local. An occupied, linked, tracked, unignored or otherwise unsafe location is a storage blocker: do not overwrite it, auto-ignore it or fall back elsewhere.

Reuse an existing recovery record ID when available; otherwise choose a collision-resistant safe ID. Exclusively create the file, never replace an existing handoff, and keep the complete UTF-8 content at most 32 KiB. Do not create a JSON task record merely to export a handoff. Use the existing root safety helper when available before creating directories/files; generic file-tool parent creation is not a safety or exclusive-creation check.

A verified native handoff may substitute only if its actual placement, continuation content, authorization and lifecycle satisfy this contract. A same-name command or a user-reported native feature alone does not establish equivalence. If native output cannot meet the contract, explain the mismatch and use an available authorized method; do not install or reconfigure a provider implicitly.

## Compact content

Use pointers to existing authority and include only what the next implementer needs:

- **Goal / agreement:** settled major choices with reasons, scope/exclusions, acceptance and source paths; distinguish proposals and genuinely unresolved decisions.
- **Authority:** permitted edits/checks and restricted data/dependency/Git/external actions, plus agent-owned technical choices.
- **Workspace / candidate:** exact project/worktree/module and relevant branch/base/HEAD where available; identify staged, unstaged and necessary untracked content or its reliable identity. HEAD equality alone never proves candidate equality.
- **Evidence:** observed or supplied candidate-bound checks, conditions, findings and repairs; identify unrun checks and evidence gaps. Do not copy bulky logs.
- **Next action:** exact pending work, dependency frontier/blockers, and minimum useful resume steps.
- **Referenced artifacts:** authoritative spec/code pointers and necessary scratch tickets/reports with exact paths. Note retention needs.

No secrets, private datasets, full source bodies, hidden reasoning, transcripts or routine process chronology. Redact sensitive evidence while retaining enough to act.

## Return and pickup

Return the exact path and a concise instruction such as “Read this handoff and its authority pointers; validate the current candidate, then continue the authorized next action.” Do not automatically compact, clear or launch a session.

On pickup validate current workspace/candidate and authorization without reopening settled choices. Missing references are evidence gaps: report them and rediscover facts or restore the needed artifact, never invent agreement. Pending handoffs survive scratch cleanup; retain still-needed referenced scratch. JSON record pruning never sweeps arbitrary handoffs. After successful pickup and no further need, delete only the explicitly owned handoff through authorized cleanup. Quality and final stopping stay with [completion](completion.md).
