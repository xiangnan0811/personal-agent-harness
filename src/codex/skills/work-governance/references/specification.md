# Behavioral specification

Use on an explicit specification request. Synthesize the known discussion, current project authority and settled decisions; do not restart the interview. Carry the [execution contract](execution.md) rather than a transcript. [Upstream adaptation](upstream-notices.md).

## Establish the behavior

1. Identify the requested feature, affected consumers and existing contract home. Read the relevant implementation and authority to distinguish current facts from proposals. Research recoverable facts instead of asking the user to reconstruct them.
2. Preserve agreed direction and major details with their essential reasons. Prior explicit agreement is enough; do not request approval for every implementation seam or test choice.
3. Identify genuinely missing material decisions and dependencies. Describe concrete alternatives and consequences only when current authority cannot settle them. An unresolved behavior is visibly open, not a guessed requirement or a reason to manufacture an exhaustive interview.

Check for promises mentioned in passing. Preserve each agreed outcome even when
its details were left open. For example, if empty exports were promised but the
format was never settled, keep empty export support in scope and flag the missing
output rule where it affects acceptance. Resolve details from current authority
first. Leave technical choices to the implementer.

## Buildable format

Use the project's format when one exists. Otherwise include:

- **Goal:** whose problem changes, and the observable desired outcome.
- **Current → desired examples:** representative input/state/action and exact output or consequence; include important empty, failure, permission or compatibility cases where relevant.
- **Scope and exclusions:** affected consumers and deliberate non-goals.
- **Major decisions and reasons:** agreed behavior, constraints and authoritative pointers; distinguish proposals from commitments.
- **Acceptance and verification:** observable pass/fail criteria, relevant project checks and any target-environment evidence still needed. Expected outcomes must be independent of the proposed implementation.
- **Execution boundaries:** edit/check authorization and separately restricted data, dependency, Git or external operations; agent-owned technical choices.
- **Open decisions:** unresolved user-owned behavior, prerequisites and missing evidence. State whether it prevents dependent implementation.

For example, an accepted CSV export contract can specify ordered header `name,count`, preserved UTF-8 names, retained zero counts and header-only empty input. These are behavior commitments; helper names and mock arrangements are usually implementer-owned.

Do not mark implementation ready when a material decision remains unresolved. Conversely, do not introduce a second approval ceremony when direction and behavior are already agreed. A spec request alone does not authorize implementing it.

## Select output deliberately

Read-only synthesis stays in conversation. An explicit writing command may update an explicitly identified existing spec or exclusively create a safe new filename; never overwrite unrelated content. Reuse the established spec/contract home or explicit authorized destination. With no established home, use `docs/specs/<safe-feature-slug>.md` for agreed durable behavior. Derive a single safe filename component, not a path from untrusted text; resolve collisions without overwriting.

Draft/unapproved specs use [development scratch](development-scratch.md) and remain labeled drafts. A spec becomes a durable current contract only when direction/behavior is agreed. No automatic issue creation, tracker publication or competing specification. Report the output location, agreement status and only genuine remaining decisions; retain pointers rather than duplicating authority. Quality/spec synchronization and final stopping remain with [completion](completion.md).
