# Complete Matt skill catalog

Pinned source: [mattpocock/skills at d653911](https://github.com/mattpocock/skills/tree/d65391149dbb5fe76478e76fa8d5122b2aa5a70e).
All **39 upstream skills** are covered: 20 engineering, 7 productivity,
8 in-progress and 4 frozen miscellaneous methods. The harness has **48 entrypoints**
including its own governance and adapters. This supersedes the earlier selective
engineering-only import; a method folded into a reference is now independently callable.

Names are unchanged except `implement` → `matt-implement` and
`handoff` → `matt-handoff` to preserve native providers. `setup-project`,
`independent-review` and `pre-commit-review` remain the shared harness owners;
Matt's setup, review and PR entrypoints compose them. All four installers include
all entrypoints by default, honoring saved or explicit exclusions. Installing a
catalog is separate from invoking a method or enabling its external integrations.

Read matt-compatibility.md before a method, including nested method use.
The complete source methods and resources are offline under `matt-skills/`;
`catalog.json` records every upstream path and blob hash. Only entrypoint filenames,
links to those filenames, and archival metadata filenames are mechanically changed.
No nested native SKILL.md files, background updater or auto-executed install scripts.

| Upstream skill | Local entrypoint | Upstream status | Complete method |
| --- | --- | --- | --- |
| `ask-matt` | `ask-matt` | engineering | [Method](matt-skills/skills/engineering/ask-matt/METHOD.md) |
| `code-review` | `code-review` | engineering | [Method](matt-skills/skills/engineering/code-review/METHOD.md) |
| `codebase-design` | `codebase-design` | engineering | [Method](matt-skills/skills/engineering/codebase-design/METHOD.md) |
| `diagnosing-bugs` | `diagnosing-bugs` | engineering | [Method](matt-skills/skills/engineering/diagnosing-bugs/METHOD.md) |
| `domain-modeling` | `domain-modeling` | engineering | [Method](matt-skills/skills/engineering/domain-modeling/METHOD.md) |
| `grill-with-docs` | `grill-with-docs` | engineering | [Method](matt-skills/skills/engineering/grill-with-docs/METHOD.md) |
| `implement-spec` | `implement-spec` | engineering | [Method](matt-skills/skills/engineering/implement-spec/METHOD.md) |
| `implement` | `matt-implement` | engineering | [Method](matt-skills/skills/engineering/implement/METHOD.md) |
| `improve-codebase-architecture` | `improve-codebase-architecture` | engineering | [Method](matt-skills/skills/engineering/improve-codebase-architecture/METHOD.md) |
| `pr` | `pr` | engineering | [Method](matt-skills/skills/engineering/pr/METHOD.md) |
| `prototype` | `prototype` | engineering | [Method](matt-skills/skills/engineering/prototype/METHOD.md) |
| `research` | `research` | engineering | [Method](matt-skills/skills/engineering/research/METHOD.md) |
| `retro` | `retro` | engineering | [Method](matt-skills/skills/engineering/retro/METHOD.md) |
| `setup-matt-pocock-skills` | `setup-matt-pocock-skills` | engineering | [Method](matt-skills/skills/engineering/setup-matt-pocock-skills/METHOD.md) |
| `tdd` | `tdd` | engineering | [Method](matt-skills/skills/engineering/tdd/METHOD.md) |
| `to-spec` | `to-spec` | engineering | [Method](matt-skills/skills/engineering/to-spec/METHOD.md) |
| `to-tickets` | `to-tickets` | engineering | [Method](matt-skills/skills/engineering/to-tickets/METHOD.md) |
| `triage` | `triage` | engineering | [Method](matt-skills/skills/engineering/triage/METHOD.md) |
| `wayfinder` | `wayfinder` | engineering | [Method](matt-skills/skills/engineering/wayfinder/METHOD.md) |
| `wizard` | `wizard` | engineering | [Method](matt-skills/skills/engineering/wizard/METHOD.md) |
| `chief-of-staff` | `chief-of-staff` | experimental | [Method](matt-skills/skills/in-progress/chief-of-staff/METHOD.md) |
| `claude-handoff` | `claude-handoff` | experimental | [Method](matt-skills/skills/in-progress/claude-handoff/METHOD.md) |
| `loop-me` | `loop-me` | experimental | [Method](matt-skills/skills/in-progress/loop-me/METHOD.md) |
| `setup-ts-deep-modules` | `setup-ts-deep-modules` | experimental | [Method](matt-skills/skills/in-progress/setup-ts-deep-modules/METHOD.md) |
| `software-factory` | `software-factory` | experimental | [Method](matt-skills/skills/in-progress/software-factory/METHOD.md) |
| `writing-beats` | `writing-beats` | experimental | [Method](matt-skills/skills/in-progress/writing-beats/METHOD.md) |
| `writing-fragments` | `writing-fragments` | experimental | [Method](matt-skills/skills/in-progress/writing-fragments/METHOD.md) |
| `writing-shape` | `writing-shape` | experimental | [Method](matt-skills/skills/in-progress/writing-shape/METHOD.md) |
| `git-guardrails-claude-code` | `git-guardrails-claude-code` | frozen | [Method](matt-skills/skills/misc/git-guardrails-claude-code/METHOD.md) |
| `migrate-to-shoehorn` | `migrate-to-shoehorn` | frozen | [Method](matt-skills/skills/misc/migrate-to-shoehorn/METHOD.md) |
| `scaffold-exercises` | `scaffold-exercises` | frozen | [Method](matt-skills/skills/misc/scaffold-exercises/METHOD.md) |
| `setup-pre-commit` | `setup-pre-commit` | frozen | [Method](matt-skills/skills/misc/setup-pre-commit/METHOD.md) |
| `grill-me` | `grill-me` | productivity | [Method](matt-skills/skills/productivity/grill-me/METHOD.md) |
| `grilling` | `grilling` | productivity | [Method](matt-skills/skills/productivity/grilling/METHOD.md) |
| `handoff` | `matt-handoff` | productivity | [Method](matt-skills/skills/productivity/handoff/METHOD.md) |
| `teach` | `teach` | productivity | [Method](matt-skills/skills/productivity/teach/METHOD.md) |
| `to-questionnaire` | `to-questionnaire` | productivity | [Method](matt-skills/skills/productivity/to-questionnaire/METHOD.md) |
| `wait-what` | `wait-what` | productivity | [Method](matt-skills/skills/productivity/wait-what/METHOD.md) |
| `writing-for-agents` | `writing-for-agents` | productivity | [Method](matt-skills/skills/productivity/writing-for-agents/METHOD.md) |

Experimental/frozen status describes upstream maintenance, not omitted coverage.
Platform-specific commands still need that platform and actual capability checks.
