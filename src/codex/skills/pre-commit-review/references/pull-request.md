# Pull-request presentation

Read only when asked to draft or improve a PR body. Follow the project's current template and contribution rules first. This method presents an actual candidate; it does not grant commit, push, PR creation/publication, tracker mutation or other remote permission. A draft can remain in conversation.

## Establish what changed

Use the actual proposed scope, including relevant staged, unstaged and untracked changes rather than assuming HEAD is the whole candidate. Distinguish local uncommitted work from what is actually on a published branch. Reuse candidate-bound review and check evidence; do not invent results or rerun checks merely to fill a PR section. Quality and stopping remain with [completion](../../work-governance/references/completion.md).

Summarize the user problem and resulting behavior, not a file-by-file diary. Select the smallest useful change view: a short before/after example, compact table, inline flow diagram or observed screenshot when it genuinely explains the change. Use no visual when prose is clearer. Label illustrative examples as illustrations, not observed output. Keep the explanation near the evidence it explains rather than burying the main consequence in a large appendix.

For a final draft or revision, reconcile the title and body with the latest
intended diff and its evidence. Remove obsolete claims about superseded work.
Preserve human edits, issue-closing references and template requirements. Flag
conflicts instead of overwriting them. Leave an accurate PR unchanged.

## Useful content

Within the project template, cover only applicable information:

- **Why / what:** goal, changed behavior and intentional non-goals.
- **Before / after:** concrete observable difference with its source or captured evidence; disclose unavailable target evidence.
- **Verification:** actual commands/scenarios and results, including meaningful unrun checks. Distinguish local checks, integrated candidate behavior, observed deployment and target acceptance.
- **Risk / blast radius:** affected consumers, permissions, compatibility, persistent data, rollout or failure paths.
- **Reversibility:** how the change can be reverted, and any data or external effects that code rollback alone cannot undo. Do not claim reversibility without evidence.

Do not paste secrets, large logs, hidden reasoning or process chronology. Mention a necessary migration or operational action accurately without executing it as part of drafting. A requested local report uses the authorized destination or [development scratch](../../work-governance/references/development-scratch.md). Return the draft and any factual gaps; publication remains separately authorized.

## Attribution

Selectively adapted from pinned `mattpocock/skills` PR guidance. Its `skills/engineering/pr/CREDITS.md` credits **Dex Horthy / Humanlayer** for Summary visual-menu and placement ideas. No third-party original was fetched or separately copied. See [upstream notices and MIT permission](../../work-governance/references/upstream-notices.md) for the pinned source, adaptations and licensing boundary.
