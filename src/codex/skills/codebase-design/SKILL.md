---
name: codebase-design
description: "Design cohesive interfaces using real callers, complexity placement, locality and test boundaries."
---

# Codebase Design

Read [compatibility](../work-governance/references/matt-compatibility.md), then the
[complete pinned method](../work-governance/references/matt-skills/skills/engineering/codebase-design/METHOD.md)
and only its needed resources. Local rules below take precedence where they differ.

Follow the [design method](../work-governance/references/codebase-design.md)
for relevant design choices within current authority. Trace real callers and
invariants, prefer direct boring changes and place complexity behind useful
interfaces. Compare alternatives only for material uncertainty.

Do not mandate new vocabulary, speculative abstraction or a three-agent exercise.
Preserve shared contracts unless their change is authorized. Read-only design
advice creates no refactoring permission; completion remains the quality owner.
