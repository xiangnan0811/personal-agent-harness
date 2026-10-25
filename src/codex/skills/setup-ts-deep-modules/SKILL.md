---
name: setup-ts-deep-modules
description: "Experimental TypeScript package boundary enforcement using dependency-cruiser."
disable-model-invocation: true
---

# Setup Ts Deep Modules

Read [compatibility](../work-governance/references/matt-compatibility.md), then the
[complete pinned method](../work-governance/references/matt-skills/skills/in-progress/setup-ts-deep-modules/METHOD.md)
and only its needed resources. Local rules below take precedence where they differ.

Upstream status: experimental. Inspect actual package topology, exports and
existing checks before changing dependency rules. Adapt the supplied configuration
to real entrypoints; verify both an allowed import and a forbidden boundary
crossing. Dependency/configuration changes follow the requested scope.
