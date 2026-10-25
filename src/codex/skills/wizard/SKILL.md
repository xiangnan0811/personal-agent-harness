---
name: wizard
description: "Generate an interactive Bash procedure for steps requiring human access or decisions."
---

# Wizard

Read [compatibility](../work-governance/references/matt-compatibility.md), then the
[complete pinned method](../work-governance/references/matt-skills/skills/engineering/wizard/METHOD.md)
and only its needed resources. Local rules below take precedence where they differ.

Generate and syntax-check the script; do not run an interactive credential or
migration procedure merely to validate it. Inspect example configuration and
secret variable names before private values. Never echo secrets into logs or chat.
Scope each destination and irreversible stage, preserve unrelated configuration,
and hand the complete script to the user. The bundled template requires Bash;
verify target tools and current service instructions before use.
