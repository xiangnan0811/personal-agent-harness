# PAH skill catalog

All five installers share this available catalog. Required skills carry shared
contracts. Optional skills can be excluded. Invocation reflects PAH's source
policy: an explicit-only skill never starts on the model's own initiative—it
runs only when you explicitly invoke it. How explicit invocation works depends
on the host (Claude Code and AGY CLI also run explicit-only skills from plain-language
requests; AGY App directs generic prose requests to `/<skill-name>`; Codex, OMP,
and Pi use their native skill invocation). See the [installation guide](guides/installation.md)
for host behavior and the [workflow index](../src/codex/skills/work-governance/references/workflows.md)
for combining methods. The
[legacy entrypoint map](../src/codex/skills/work-governance/references/matt-catalog.md)
covers older names. Select lightweight methods when they help the task; a method's
presence is not a mandate to run it. Host or project requirements for planning,
delegation and review still apply.

| Skill | Installation | Invocation | Purpose |
| --- | --- | --- | --- |
| `bounded-subagent-orchestration` | Optional | Model eligible | Coordinate bounded read-only investigation when delegation saves main-session context. |
| `codebase-design` | Optional | Model eligible | Improve interfaces and locality using real callers and test boundaries. |
| `diagnosing-bugs` | Optional | Model eligible | Diagnose observed failures with exact symptoms and discriminating probes. |
| `domain-modeling` | Optional | Model eligible | Clarify domain terms, relationships, glossaries and lasting decisions. |
| `grill-with-docs` | Optional | Explicit only | Research facts and batch user-owned decisions in an explicit design interview. |
| `improve-codebase-architecture` | Optional | Explicit only | Survey architecture friction and compare focused improvements read-only. |
| `pah-docs` | Optional | Explicit only | Audit user journeys, examples and links, or write and reorganize requested documentation. |
| `pah-no-prose` | Optional | Explicit only | Audit instruction costs, duplication and evidence for keeping or trimming rules. |
| `pah-handoff` | Optional | Explicit only | Export compact continuation to project-local recovery storage. |
| `pah-cleanup` | Optional | Explicit only | Clean the site after finished work: delete useless branches, worktrees and intermediates by evidence, keep the valuable or unconfirmable. |
| `pah-deliver` | Optional | Explicit only | Deliver finished work through `to-pr`, `to-merge` or `to-release` (default `to-release`); never deploys or cleans up. |
| `pah-implement` | Optional | Explicit only | Complete an approved request, ticket or whole specification. |
| `pah-lead` | Optional | Model eligible | On an explicit lead directive, acceptance of a lead suggestion, or trusted Alma Lead role for one project assignment. Ordinary parallelism and mentions do not qualify. |
| `pah-pr` | Optional | Model eligible | Draft a pull request description grounded in the template and observed evidence. |
| `pah-reframe` | Optional | Explicit only | Reframe a request with up to eight evidence-bound terms and a rewritten brief; read-only. |
| `pah-review` | Required | Model eligible | Review specified candidate evidence against the project standards and specification. |
| `pah-sharpen` | Optional | Explicit only | Deepen a request against real project constraints and rewrite it with evidence-bound methods; read-only. |
| `pre-commit-review` | Required | Model eligible | Assess the actual commit candidate and reuse valid evidence. |
| `project-adapter` | Required | Model eligible | Discover project authority, stack and verification entrypoints. |
| `project-memory` | Required | Model eligible | Retrieve current project contracts and lasting decisions. |
| `prototype` | Optional | Explicit only | Answer one design question with disposable runnable behavior. |
| `research` | Optional | Model eligible | Investigate with primary sources and cite findings. |
| `retro` | Optional | Explicit only | Explain session friction and propose improvements. |
| `setup-project` | Optional | Explicit only | Inspect, propose and apply authorized project setup. |
| `t3-code` | Optional | Model eligible | Apply PAH governance in T3 Code threads using the host's mechanics. |
| `tdd` | Optional | Model eligible | Use public-behavior tests and useful red/green cycles. |
| `teach` | Optional | Explicit only | Teach with concrete exercises, lessons and retrieval practice. |
| `to-spec` | Optional | Explicit only | Turn agreed direction into a buildable behavioral specification. |
| `to-tickets` | Optional | Explicit only | Slice approved work into verifiable end-to-end units and dependencies. |
| `trellis-requirement-routing` | Optional | Model eligible | Route requirements in an existing Trellis-managed repository. |
| `triage` | Optional | Explicit only | Assess issues and external pull requests and prepare triage outcomes. |
| `wizard` | Optional | Model eligible | Generate a Bash procedure for steps requiring human access or decisions. |
| `work-governance` | Required | Model eligible | Route work to the applicable authorization, execution and completion contracts. |
| `writing-for-agents` | Optional | Model eligible | Write agent instructions with precise triggers and progressive disclosure. |
