---
name: git-guardrails-claude-code
description: "Frozen upstream method for configuring Claude Code Git command hooks."
---

# Git Guardrails Claude Code

Read [compatibility](../work-governance/references/matt-compatibility.md), then the
[complete pinned method](../work-governance/references/matt-skills/skills/misc/git-guardrails-claude-code/METHOD.md)
and only its needed resources. Local rules below take precedence where they differ.

Upstream status: frozen; this method targets Claude hooks. Select the explicitly
requested project or global scope, merge with existing hook configuration, and
verify the native hook is actually invoked. The bundled Bash/jq regex filter is
a convenience guard, not a security boundary or complete shell parser. Test
representative blocked and allowed input without executing those Git commands.
