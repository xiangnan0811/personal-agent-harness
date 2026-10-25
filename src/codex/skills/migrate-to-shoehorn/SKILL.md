---
name: migrate-to-shoehorn
description: "Frozen upstream method for replacing test type assertions with shoehorn helpers."
---

# Migrate To Shoehorn

Read [compatibility](../work-governance/references/matt-compatibility.md), then the
[complete pinned method](../work-governance/references/matt-skills/skills/misc/migrate-to-shoehorn/METHOD.md)
and only its needed resources. Local rules below take precedence where they differ.

Upstream status: frozen. Inspect actual tests and package versions, then replace
only relevant fixture assertions. Preserve negative type tests and production
types; verify the affected TypeScript checks and test behavior.
