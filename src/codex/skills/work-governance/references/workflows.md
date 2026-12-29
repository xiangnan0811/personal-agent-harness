# Engineering workflow index

On-demand comparison, combination and lookup only. Project authority, settled
decisions and authorization govern. Native substitutes for optional skills
require verified equivalent behavior, permissions and storage.

## Workflow choices

Honor explicit choices. Weigh uncertainty, dependencies and session needs,
never file counts. No automatic grill, spec, tracker or tickets.

- Small or settled work needs no artifact.
- Medium work can stay in-session, use a spec or hand off directly.
- For large dependent work, map outcomes, decisions, unknowns and dependencies
  before choosing actions. Consider agreed spec → end-to-end tickets → whole-graph implementation.

[Execution](execution.md) owns planning, progress and continuation. Use a shared
project-local record when persistence or cross-tool pickup helps. Finish agreed,
authorized work without routine approval pauses. [Completion](completion.md)
owns quality, spec synchronization and stopping.

## Explicit user requests only

Never self-invoke. Follow [platform adapters](platform-adapters.md) and host
policy for providers, invocation (especially Claude Code, AGY CLI and AGY App
prose requests), planning models and OMP Planner. Codex, OMP and Pi invoke
natively unless discovery fails and policy permits installed-path reads.
Manual reads cannot prove discovery. No `Skill` tool required.
Migrate active references via the [legacy map](matt-catalog.md).

- `setup-project` inspects authority, checks, capabilities and storage. Propose changes, apply authorized setup, recheck idempotence. Optional for development.
- `grill-with-docs` stress-tests designs read-only unless separately authorized. Research, illustrate, group eligible decisions, summarize direction, details and acceptance.
- `to-spec` builds a behavior spec from agreement and authority, exposing open decisions without reinterviewing.
- `to-tickets` slices approved requests/specs into independently verifiable end-to-end units with references and acyclic blocker dependencies. Publish separately with authorization.
- `pah-implement` executes approved conversations, specs or tickets through whole-graph integration and applicable review.
- `pah-deliver` binds candidate, refs and effects through `to-pr`, `to-merge` or default `to-release`. Stop there. Never deploy.
- `pah-cleanup` removes proven useless branches (including remote), worktrees and intermediates after completion. Preserve valuable or uncertain items, tags, releases and others’ work.
- `pah-docs` audits, writes or reorganizes [user documentation](documentation.md). Check first success on each supported path.
- `pah-no-prose` recommends [instruction improvements](instruction-audit.md) without automatic edits or experiments.
- `pah-reframe` rewrites the brief with a one-sentence interpretation and up to eight evidence-bound terms. Read-only, no implementation.
- `pah-sharpen` grounds methods and a rewritten brief in project facts with source locations (aim for three to five, require two). Read-only, no implementation.
- `pah-handoff` exports compact continuation, returning exact path and resume instructions without launching or clearing sessions.
- `retro` explains observed project, harness or incidental friction and minimal remedies. No rule/config edit authority.
- `improve-codebase-architecture` surveys named scope or observed hotspots read-only, comparing options against actual friction and consequences.
- `prototype` answers one question with authorized disposable runnable behavior and visible state. Report uncertainty without claiming production readiness.
- `teach` explains through exercises or continues an explicitly requested course in its workspace.
- `triage` prepares an actionable issue or external PR assessment.

## Model-eligible methods

- `pah-lead` coordinates independent sessions through verified single-project delivery only on invocation or clear request. Ordinary parallel work stays separate.
- `diagnosing-bugs` accepts reported observations. Use exact symptoms and falsifiable probes to fix causes.
- `tdd` honors requested test-first with public-behavior red/green cycles. Permanent tests remain situational.
- `codebase-design` grounds deep interfaces in callers, locality and test boundaries. Avoid speculative abstraction.
- `domain-modeling` clarifies terms, relationships and glossaries.
- `research` cites primary sources per claim. Stay conversational unless artifacts requested.
- `pah-pr` drafts without publishing using project templates, minimal change views and observed evidence.
- `wizard` generates interactive Bash for human access or decisions.
- `writing-for-agents` gives skills and instructions precise triggers and progressive disclosure.
- `t3-code` aligns PAH with host mechanics only inside T3 Code threads.

Use [bounded runs](bounded-runs.md) for comparisons, iterative optimization and explicitly unattended runs.
Clarify normally in conversation/native questions. Use `project-adapter` for unknown authority/checks,
`project-memory` for missing decisions and `bounded-subagent-orchestration` for useful bounded read-only investigation.
Retain applicable Trellis routing until authorized retirement. Follow native review policy and `pah-review`.
`pre-commit-review` handles commit requests without granting commit/release authority.

## Reference ownership and destinations

Keep shared methods installed under `work-governance/references/` even when optional wrappers are omitted.
Read only relevant methods, including `specification.md`, `ticket-slicing.md`, `handoff.md`,
`diagnosing-bugs.md`, `testing.md`, `codebase-design.md`, `prototype.md`, `retrospective.md`,
`request-framing.md` and `writing-for-agents.md`.

Reuse approved spec/contract homes. Drafts, tickets and process reports use project-local scratch.
Explicit handoffs and recovery share checkout-local `.tmp/handoffs/` with distinct ownership.
Neither store is mandatory for tasks. Promote lasting decisions only with authorization, excluding process chronology.
