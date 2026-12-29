# End-to-end tickets and dependency graph

Use on an explicit ticketing request for an approved spec or current request with settled behavior. The [specification method](specification.md) describes the behavior contract; do not require a new spec artifact when existing authority is sufficient. [Upstream adaptation](upstream-notices.md).

## Slice outcomes, not layers

Read the authoritative request and relevant implementation. Choose a few independently verifiable vertical slices that deliver observable outcomes across affected layers. A ticket called “database” followed by “API” and “UI” is not independently complete merely because each layer compiles. Include each slice's necessary callers, tests and contract updates.

Keep a wide atomic refactor as one integration unit when intermediate states cannot preserve the agreed behavior. Use a staged migration only for a genuine compatibility/rollout constraint, with explicit transition and removal criteria; do not add expand–contract shims by default. Unresolved material behavior is an explicit blocker, not a worker's design assignment.

## Ticket format

Each ticket carries:

- stable local ID and short outcome-oriented title;
- goal and observable delivered behavior;
- acceptance criteria and discriminating verification;
- a direct pointer to the governing spec and relevant sections or acceptance criteria, plus relevant code references. With no spec, identify the settled request and applicable commitments so the ticket works without the index;
- dependencies/blockers by ID, including external evidence or authorization;
- execution constraints: write scope/shared interfaces, exclusions, agent-owned choices and separately restricted operations.

Keep the integration-wide acceptance visible in the index. Ticket completion is not whole-spec completion.

## Validate before execution

1. Every dependency resolves to a known ticket or an explicitly named external blocker; IDs are unique.
2. No self-edge or dependency cycle exists. Walk dependencies/topologically order the graph; report the offending chain rather than launching dependent work.
3. Each slice's prerequisites include required contract/data/interface work. Identify overlapping write scopes; sequence them or give shared changes one owner.
4. Acceptance collectively covers the whole approved scope. Every slice has a verifiable outcome and no necessary integration work is orphaned.

The ready frontier contains uncompleted tickets whose prerequisites are satisfied, not merely dispatched. With `A → B` and independent `C`, A and C may proceed independently; B waits for A's accepted result. Follow the [execution contract](execution.md): only separable authorized writers may run concurrently; main owns integration and final evidence. When parallelism is unavailable, use a permitted serial route. Report missing mandatory routes and pause only dependent work. Do not require branch/worktree permissions merely to execute the graph.

## Destinations and handoff

When writing is authorized, default to `<selected-scratch>/agent/<unique-work-id>/tickets/NN-<safe-slug>.md` and `index.md`, following [development scratch](development-scratch.md). Reserve the work directory exclusively; ticket names are safe components, never unchecked paths. The index points to the spec, ticket files, dependency edges, ready frontier and whole-result acceptance. Update the existing index rather than creating competing task stores; during graph execution the index is the work record that [execution](execution.md) reuses, so do not add a separate `work.md`.

Tickets are process artifacts, not durable authority. Use an existing tracker only when the user requested publication to that tracker; generating tickets grants no `gh`/`glab`, labels, closure or remote write permission. Necessary scratch survives while referenced by pending continuation. Promote lasting behavior commitments, not ticket chronology, under [completion](completion.md).
