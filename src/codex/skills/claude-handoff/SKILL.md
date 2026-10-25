---
name: claude-handoff
description: "Experimental handoff to a fresh Claude background session when explicitly requested."
disable-model-invocation: true
---

# Claude Handoff

Read [compatibility](../work-governance/references/matt-compatibility.md), then the
[complete pinned method](../work-governance/references/matt-skills/skills/in-progress/claude-handoff/METHOD.md)
and only its needed resources. Local rules below take precedence where they differ.

Upstream status: experimental and Claude-specific. Export with the shared
[handoff method](../work-governance/references/handoff.md), preserving recovery.
If background launch is requested and supported, inspect the installed Claude
CLI's actual flags and pass the summary as data with safe shell quoting.
Otherwise return the exact file and resume command with the launch gap. Do not
clear the source session or claim that an exported file proves a launched agent.
