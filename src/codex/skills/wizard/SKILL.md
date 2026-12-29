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

When reusing `.env` values, distinguish missing or empty entries from values you
cannot decode safely. For the latter, prompt again on blank input and stop on EOF
before overwriting or sending the value. If a line-based wizard cannot identify
entry boundaries (such as multiline quotes), stop before reuse or replacement.
Keep secret input hidden. Preserve
existing file permissions and create private files with mode `0600`. Keep prompts
usable without terminal styling, including when `tput dim` fails.
