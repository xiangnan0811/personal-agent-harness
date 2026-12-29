# Engineering workflow index

Read when the user asks how to choose or combine workflows, or to identify an
explicitly requested workflow by its purpose. This is a human/method
index, not a second router or an ordinary-task prerequisite. Current project
authority, settled decisions and authorization outrank these recipes. Select
only useful methods; native equivalents may replace optional skills after their
behavior and storage constraints are verified.

## Proportionate routes

- **Small / settled:** execute in the current conversation, with no required artifact.
- **Medium:** stay in-session, write a useful spec, or hand off directly, depending
  on uncertainty, dependencies and session needs.
- **Large / dependent:** discover unresolved areas first; an agreed spec can become
  a few end-to-end tickets and then a whole-graph implementation.

These are options, not size classes determined by file counts. The user may
explicitly choose a route. Do not insert a grill, spec, tracker or ticket merely
because implementation spans several files. Once direction is agreed and work
is authorized, use the [execution contract](execution.md) and finish under the
[completion contract](completion.md) without routine approval pauses.

Planning and progress follow [execution](execution.md):
use a shared project-local work record when persistence or cross-tool pickup is
useful. Host-specific planning models and invocation remain in that host's policy;
OMP's dedicated Planner procedure is in [platform adapters](platform-adapters.md).

## User-requested methods

Use the [legacy entrypoint map](matt-catalog.md) to migrate active references.
For uncertain large work, map the desired result, decisions, unknowns and
dependencies before choosing the next ready action under execution.

Explicit-only methods never start on the model's own initiative; they require
explicit user invocation. How that invocation runs is host-specific: Claude
Code reads the installed skill from the selected config directory's
`skills/<name>/SKILL.md` for plain-language explicit requests; AGY CLI resolves
the active provider's `path` via `agy -p "/skills" --output-format json` (and
discloses a non-PAH provider if the user specifically asked for PAH); AGY App
directs generic prose requests to `/<skill-name>` and checks workspace
shadowing or exclusions first when PAH is specifically requested; Codex, OMP,
and Pi use their native skill invocation (reading an installed skill by path
only when native discovery is absent and host policy permits it).
Manual file consumption is not evidence of native discovery. No method assumes
a tool literally named `Skill`.

| Method | Useful when / concrete result |
| --- | --- |
| `setup-project` | Inspect authority, checks, tool capabilities and local storage; propose concrete changes, apply only authorized setup and reinspect for idempotence. Not a development prerequisite. |
| `grill-with-docs` | Explicitly requested design stress-test: research first, explain examples, group eligible related decisions, summarize direction/major details/acceptance. Read-only unless separately authorized. |
| `to-spec` | Synthesize agreed discussion and authority into a buildable behavior spec; expose genuinely open decisions rather than repeat the interview. |
| `to-tickets` | Slice an approved request/spec into independently verifiable end-to-end units with references, blockers and an acyclic dependency graph. Process artifacts are scratch; tracker publication is separate. |
| `pah-implement` | Execute the approved conversation, spec or tickets, including whole-graph integration and applicable review. |
| `pah-deliver` | Deliver finished work through `to-pr`, `to-merge` or `to-release` (default `to-release`); bind candidate/refs/effects, never go past the endpoint, never deploy. |
| `pah-cleanup` | Clean the site after finished work: judge branches, worktrees, remote branches and intermediates by evidence, delete the useless, keep the valuable or unconfirmable, and never touch tags, releases or other people's work. |
| `pah-docs` | [Documentation](documentation.md) for an explicit user-docs audit, writing task or reorganization. Check each supported path to first success. |
| `pah-no-prose` | [Instruction audit](instruction-audit.md) for an explicit assessment of agent guidance. Recommend changes without automatically editing or starting experiments. |
| `pah-reframe` | Explicitly reframe a request: one-sentence interpretation, at most eight evidence-bound terms, rewritten brief; read-only and stops before implementation. |
| `pah-sharpen` | Explicitly deepen a request: establish three to five path-backed project facts, then give evidence-bound methods and a rewritten brief; read-only and stops before implementation. |
| `pah-handoff` | Explicitly export compact continuation to the checkout's `.tmp/handoffs/`; return its exact path/resume instruction without launching or clearing sessions. |
| `retro` | Explain evidence-backed project/harness/incidental friction and minimum improvements; recommendations do not authorize rule/config edits. |
| `improve-codebase-architecture` | Read-only survey of named scope or observed hotspots; compare focused design options with actual friction and consequences. |
| `prototype` | Answer one design question with authorized disposable runnable behavior and visible state; report the answer and uncertainty, not a production feature claim. |
| `teach` | Explain a concept with a concrete exercise, or continue an explicitly requested course in its existing workspace. |
| `triage` | Assess an incoming issue or external pull request and prepare an actionable triage brief. |

## Model-eligible methods, when relevant

| Method | Useful when / concrete result |
| --- | --- |
| `pah-lead` | On invocation or a clear request to coordinate independent sessions, own one project assignment through verified delivery. Ordinary parallel work stays on its existing route. |
| `diagnosing-bugs` | Use supplied failure evidence, an exact-symptom feedback signal and falsifiable probes to fix the responsible cause; do not reconfirm user observations merely to establish them. |
| `tdd` | Select public-behavior tests and useful red/green vertical cycles; honor requested test-first without imposing permanent tests on every change. |
| `codebase-design` | Place complexity behind deep interfaces using real callers, locality and test boundaries; avoid speculative abstraction. |
| `domain-modeling` | Clarify domain terms, relationships and glossaries; record lasting design decisions only through authorized documentation. |
| `research` | Answer a question from primary sources with claim-level citations; findings stay in conversation unless an artifact is requested. |
| `pah-pr` | Draft a pull request description from the project template, the smallest useful change view and observed evidence; drafting never publishes. |
| `wizard` | Generate an interactive Bash procedure for steps that need a human's access or decisions. |
| `writing-for-agents` | Write or revise agent instructions and skills with precise triggers and progressive disclosure. |
| `t3-code` | Inside T3 Code threads only: align PAH routing with T3 host mechanics. |

Comparative experiments, iterative optimization and expressly unattended runs
follow [bounded runs](bounded-runs.md).

Ordinary necessary clarification uses conversation/native questions, not an
implicit deep interview. Unknown project authority/checks use `project-adapter`;
missing relevant prior decisions use `project-memory`; useful bounded read-only
investigation uses `bounded-subagent-orchestration`. Existing Trellis projects
retain their applicable routing until retirement is authorized. Review uses the
host's native policy and `pah-review`; commit requests use
`pre-commit-review`, which never grants commit/release authority.

## Reference ownership and destinations

Implementation continuation belongs to execution; quality/spec synchronization
and stopping belong to completion. Shared installed methods live under
`work-governance/references/`: `specification.md`, `ticket-slicing.md`, `handoff.md`,
`diagnosing-bugs.md`, `testing.md`, `codebase-design.md`, `prototype.md`,
`retrospective.md`, `request-framing.md` and
`writing-for-agents.md`. Read only the relevant method;
optional wrapper omission must not remove its shared reference owner.

Use the existing approved spec/contract home, not a competing authority. Drafts,
tickets and process reports use project-local scratch; explicit handoffs and
recovery use checkout-local `.tmp/handoffs/` with distinct ownership. Neither is a mandatory task
database. Lasting decisions are promoted only with authorization; process
chronology is not durable project knowledge.
