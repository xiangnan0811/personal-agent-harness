---
name: codebase-design
description: "Resolve material interface or architecture uncertainty using real callers and invariants."
---

# Codebase Design

Use for a material interface or architecture choice with unresolved caller,
ownership or invariant tradeoffs, or when explicitly requested. Routine local
changes do not need a design survey.

Trace real callers and invariants, favor direct changes and preserve shared
contracts unless changes are authorized. For material uncertainty or explicit
use of this method, read the [design method](../work-governance/references/codebase-design.md)
for comparing options and survey boundaries. Avoid speculative abstraction and
new vocabulary. Read-only advice does not authorize refactoring.
