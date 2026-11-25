# Codebase design and focused architecture surveys

Use real callers, observable contracts and demonstrated friction to place complexity. A deep interface hides meaningful implementation complexity behind a small useful contract; fewer methods or files alone do not prove better design. [Upstream adaptation](upstream-notices.md).

## Understand the current shape

Trace representative callers, data/control flow, validation, state ownership and failure responsibilities in the named scope. Note where changes repeatedly spread, callers reproduce the same policy, or tests must know private wiring. Cite actual locations and consequences, not abstract code smells alone. Preserve valid internal guarantees and external compatibility; an unfamiliar safeguard is not dead weight.

For a material change, follow shared paths to affected consumers, data readers
and writers, config and permissions, migrations and recovery. Identify plausible
collateral effects and specific checks for at-risk behavior. Challenge assumptions
that could reverse the design with evidence or a concrete counterexample; bring
only unresolved user-owned choices back to the user.

Prefer locality and clear ownership. Put cohesive policy where its invariants can be maintained once, rather than forcing every caller to coordinate a protocol. Distinguish true external dependencies from internal details that can be hidden behind a useful boundary. Keep genuinely different policies separate; similarity of syntax is not sufficient reason to abstract.

## Compare only useful alternatives

Try the boring direct change, deletion or simplification first. For a materially uncertain interface, sketch contrasting candidates with realistic call sites and error/state behavior. Compare caller burden, invariants, compatibility, testability, runtime cost and future change locality. A short interface that pushes coordination onto every caller may be shallower than a slightly larger cohesive one.

If source reasoning leaves a decision-changing uncertainty, use the comparison
procedure in [bounded runs](bounded-runs.md) with authorized prototypes.

Use concrete variation already required by the project. Do not add hooks, generic frameworks, dependency wrappers or vocabulary replacements for imagined consumers. No fixed alternative count or mandatory three-agent design exercise. Use bounded read-only help only when evidence compression warrants it; decisions remain with the authorized owner.

For an authorized refactor, migrate all affected callers and remove obsolete paths/tests rather than leaving a second convention. Choose stable public-behavior feedback with [testing](testing.md). Respect separately authorized migrations and rollout constraints; do not silently change a shared API contract.

## Read-only architecture survey mode

On an explicit improvement survey, inspect the user-named scope or evidence-backed recent change hotspots. Keep the survey read-only until selected implementation work is authorized. Current source and targeted history can establish friction; do not browse unrelated histories or private material.

Return a readable report containing:

- scope and evidence limits;
- each candidate's concrete triggering change/scenario, actual location and user/maintainer consequence;
- current shape and a focused proposed shape, using text or inline diagrams where useful;
- trade-offs, affected callers/contracts, migration or reversibility constraints and useful acceptance;
- a minimum recommendation, plus clearly labeled optional alternatives or hypotheses.

For example, show `caller → repeated validation → storage` versus `caller → cohesive operation → storage` and explain which invariant moves and why. Do not present a diagram as proof without inspecting real callers. Do not generate CDN HTML, launch a browser, write a glossary, start a deep interview or refactor as a side effect of the survey. Recommendations are not implementation authorization.

Quality, synchronization and stopping remain with [completion](completion.md); this method is design guidance, not another gate.
