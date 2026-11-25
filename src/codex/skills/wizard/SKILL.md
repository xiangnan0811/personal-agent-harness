---
name: wizard
description: "Generate an interactive Bash procedure for steps requiring human access or decisions."
---

# Wizard

Generate and syntax-check the script; do not run an interactive credential or
migration procedure merely to validate it. Inspect example configuration and
secret variable names before private values. Never echo secrets into logs or chat.
Scope each destination and irreversible stage, preserve unrelated configuration,
and hand the complete script to the user. The optional [Bash template](../work-governance/references/matt-skills/skills/engineering/wizard/template.sh)
is a drafting resource. Include only helpers needed for the requested operation
and verify target tools and current service instructions before use.
