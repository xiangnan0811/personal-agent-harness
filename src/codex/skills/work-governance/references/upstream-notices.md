# Upstream notices and adaptation record

PAH selectively adapts methods from [Matt Pocock Skills at d65391149](https://github.com/mattpocock/skills/tree/d65391149dbb5fe76478e76fa8d5122b2aa5a70e)
and [Poteto pstack 0.15.48](https://github.com/cursor/plugins/tree/9e278fe4d4ecd8bfe98b1b79bf4be662efb338cc/pstack),
cross-checked against [the portable packaging at 2a562168](https://github.com/backnotprop/pstack/tree/2a5621683e2bbb274efea8b52dd69f5beef6c25f).
PAH owns installed behavior. Each future absorption is an explicit selection
and may skip upstream versions. Installers need no upstream access.

## Additions in PAH 0.15.0

The [Matt snapshot at 558baad3](https://github.com/mattpocock/skills/tree/558baad362af1352fb24c7998d758ba15ed8d581)
supplies the retained Wizard and Teach resources in `matt-skills/catalog.json`.
It distinguishes unreadable quoted settings from missing keys, tolerates
missing terminal styles and limits external teaching citations to opened URLs.
The retired teaching glossary format is no longer shipped.
PAH adapts `skills/engineering/wizard/template.sh` to decline ambiguous quoted
prefixes and cancel incomplete input at EOF. Its catalog `upstream_blob` records
the original Git object. `blob` verifies the shipped adaptation offline.

From the same revision, `skills/in-progress/perfect-docs/` informs `pah-docs`.
The engineering methods `tdd`, `implement`, `implement-spec`, `wayfinder` and
`domain-modeling` inform mock fidelity, linked specifications, final PR accuracy,
remaining commitments and contextual terms. Productivity `handoff` and `grilling`
inform dated snapshots and questions waiting on evidence. PAH retains its own
execution, approval, storage and publication rules.

[Cursor pstack 0.15.51](https://github.com/cursor/plugins/tree/aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb/pstack)
`skills/no-prose/SKILL.md` and `skills/poteto-mode/playbooks/eval.md` inform
instruction audits and controlled comparisons. The [portable distribution](https://github.com/backnotprop/pstack/tree/d15665c4fc8429eb8d2a365e9f669aad5217ec65)
adapts the paths for other hosts. PAH uses scoped evidence, optional trials
and explicit authorization for edits. Earlier adaptations retain the source
references above.

## Matt methods

Paths below identify upstream sources. PAH's local procedures are the installed
methods. Only the multi-session teaching method and formats and the optional
Bash wizard template retain upstream files. The teaching method uses `METHOD.md`
to avoid discovery as a second skill. `matt-catalog.md` maps legacy entrypoints.

| Local method / destination | Upstream paths read | Recorded adaptation |
| --- | --- | --- |
| Workflow index | `skills/engineering/ask-matt/SKILL.md` | On-demand recipes under the existing router. |
| Explicit grill and terminology routing | `skills/engineering/grill-with-docs/SKILL.md`; `skills/productivity/grilling/SKILL.md`; `skills/engineering/domain-modeling/SKILL.md` | The retired PAH `grilling` entrypoint is covered by `grill-with-docs`. Research facts, group unblocked decisions and explain concrete examples. Existing authority and authorization govern when to interview, update durable terms or record major decisions. |
| Specification | `skills/engineering/to-spec/SKILL.md` | Synthesize agreed behavior and open decisions; no repeated seam approval or automatic tracker publication. |
| Ticket slicing | `skills/engineering/to-tickets/SKILL.md` | End-to-end slices and dependency frontier; project-local process artifacts, no default expand–contract shims or remote writes. |
| `pah-implement` | `skills/engineering/implement/SKILL.md`; `skills/engineering/implement-spec/SKILL.md` | Validate the graph, own integration in the main session and fall back to serial execution. Completion alone governs quality, specification synchronization and stopping. Git and publication retain their separate authorization. |
| `pah-handoff` | `skills/productivity/handoff/SKILL.md` | Compact source pointers in checkout-local recovery; no OS-temp destination, automatic session clearing or launch. |
| Retrospective | `skills/engineering/retro/SKILL.md` | Bounded supplied session evidence, project/harness/incidental classification and minimum proposals; no automatic rule changes or report file. |
| Diagnosis | `skills/engineering/diagnosing-bugs/SKILL.md` | Exact symptom, discriminating hypotheses and original-scenario verification; accept supplied failures, no rigid hypothesis count or reconfirmation run. |
| Testing | `skills/engineering/tdd/SKILL.md` | Public behavior, independent expectations and useful vertical red/green cycles; agent-owned test selection and warranted refactoring, no universal permanent-test mandate. |
| Design and architecture survey | `skills/engineering/codebase-design/SKILL.md`; `skills/engineering/codebase-design/DESIGN-IT-TWICE.md`; `skills/engineering/codebase-design/DEEPENING.md`; `skills/engineering/improve-codebase-architecture/SKILL.md` | Real callers, deep interfaces, locality and observable seams; proportionate alternatives without mandatory three-agent fan-out or vocabulary replacement. Survey stays read-only, with text/inline diagrams rather than CDN HTML or glossary edits. |
| Prototype | `skills/engineering/prototype/SKILL.md` | One runnable disposable question in authorized local storage; no default prototype commit or silent production adoption. |
| `triage` | `skills/engineering/triage/SKILL.md` | Issue/PR category, state and actionable brief using the project's own conventions; read-only by default, labels, comments or closure only when requested, keeping the upstream AI-authorship line on authorized posts. |
| Bounded research | `skills/engineering/research/SKILL.md` | Primary sources and claim-level citations; no mandatory background worker, report file or child write permission. |
| `pah-review` | `skills/engineering/code-review/SKILL.md` | Review project standards and specification under host review policy, including relevant staged, unstaged and untracked changes. |
| Pull-request presentation | `skills/engineering/pr/SKILL.md`; `skills/engineering/pr/CREDITS.md` | Project template first, smallest useful change view, observed evidence and reversibility; drafting does not authorize publication. See attribution below. |
| Project setup | `skills/engineering/setup-matt-pocock-skills/SKILL.md` | Existing project-adapter inspection, concrete draft, authorized application and idempotence; one authority, no mandatory tracker configuration or new global installers. |
| Large-work discovery | `skills/engineering/wayfinder/SKILL.md` | Only decision dependencies and genuinely unknown in-scope areas, not a separate issue-map lifecycle. |
| Harness authoring | `skills/productivity/writing-for-agents/SKILL.md`; `skills/productivity/writing-for-agents/SKILL-MECHANICS.md` | Progressive disclosure, single ownership and checkable completion; explicit/model metadata differences remain host-specific, not a zero-context-cost guarantee. |

## Selected pstack methods

The table describes the procedures adapted into PAH. Installers ship these
through the named owners. Other pstack material, including Poteto Mode and its
implementation, generators, other communication skills, model routing and PR
automation, is outside the PAH catalog. Updates are selected explicitly
against the pins above.

| Upstream method | PAH destination |
| --- | --- |
| Verify, real behavior, formal verification and Eval | `testing.md`, `completion.md` and the existing acceptance matrix. Project runners provide observable, reproducible checks. |
| Blast Radius and Interrogate | `codebase-design.md`, `diagnosing-bugs.md` and `pah-review`. Trace reachable effects and challenge decision-changing assumptions. |
| Arena and Hillclimb | `prototype.md` and `bounded-runs.md`. Compare on common conditions and keep verified improvements. |
| Swarm and Autonomous Run | `execution.md` and `bounded-runs.md`. Use native bounded dispatch or serial execution with a shared work record. Confirm each unattended task before launch. |
| Runtime Forensics | `diagnosing-bugs.md`. Correlate evidence from the observed run and keep proposed causal explanations distinct. |
| TDD, Teach and Prototype | PAH's existing methods. Reuse the same behavioral feedback, bounded learning and runnable experiment routes. |
| PR delivery and decision records | `pull-request.md`, `execution.md` and existing project authority. Reuse candidate evidence and record decision reasons where they govern future work. |
| Correct and Reflect | `execution.md`, `retrospective.md` and existing project memory. Apply corrections in-session, then promote warranted long-lived improvements with authorization. |
| Reframe and Sharpen | `pah-reframe` and `pah-sharpen`, backed by `request-framing.md`. Read-only request clarification: one-sentence working interpretation, at most eight ranked terms, project-reality evidence before expert advice, and a rewritten request only when the gate permits it. |

These adaptations use the project's verification tools, the host's native
dispatch and the existing work record. The table records adopted behavior
from Arena, Swarm and other methods at that scope.

## Pull-request attribution

The pinned `skills/engineering/pr/CREDITS.md` credits **Dex Horthy / Humanlayer** for its Summary visual menu and placement guidance, described there as reproduced almost word for word. Preserve that attribution for the adapted presentation ideas here. No third-party original was fetched or copied separately, and its independent license was not established; this is not a claim of separate permission from that original.

## MIT notices

Matt Pocock Skills and pstack use the following MIT terms. The notices come from
[Matt's LICENSE](https://github.com/mattpocock/skills/blob/558baad362af1352fb24c7998d758ba15ed8d581/LICENSE)
and [pstack's LICENSE](https://github.com/backnotprop/pstack/blob/2a5621683e2bbb274efea8b52dd69f5beef6c25f/LICENSE).

```text
MIT License

Copyright (c) 2026 Matt Pocock
Copyright (c) 2026 Lauren Tan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
