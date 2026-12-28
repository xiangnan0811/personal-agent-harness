---
name: pah-handoff
description: "Explicitly export a compact continuation snapshot to project-local scratch."
disable-model-invocation: true
---

# PAH Handoff

Follow the [handoff method](../work-governance/references/handoff.md) for export
and pickup. Each requested handoff is an independent snapshot in the flat
`.tmp/handoffs/*.md` directory. Return its exact path and a concise resume
instruction; do not compact, clear or launch a session automatically.
