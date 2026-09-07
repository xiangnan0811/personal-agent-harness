---
name: trellis-requirement-routing
description: "Compatibility adapter for an existing Trellis-managed repository. Apply the generic work-governance route first, then obey only the nearer project's still-active Trellis commands and gates; never initialize Trellis in another project."
---

# Trellis Requirement Routing Compatibility

This is a temporary adapter, not the general workflow authority.

1. Load `$work-governance` and classify the request from current evidence.
2. When the repository has no `.trellis` directory, stop this adapter. Never
   initialize Trellis or create Trellis artifacts.
3. In an existing Trellis repository, read the nearest project instructions and
   only the minimum live task state needed for the current route.
4. Project-specific commands, risk gates, and active-task behavior remain
   authoritative during migration.
5. Do not treat the existence of Trellis, file count, layer count, or test count
   as a reason to create a task.
6. Classification is read-only. Task creation, start, finish, archive, journal,
   commit, or deletion still requires the current project's applicable rules and
   authorization.

Do not duplicate the generic routing rules here. This adapter can be removed
after the last Trellis project has migrated.

Migration-only inventories, decision packets, and compatibility reports stay
outside the project or are discarded; they are not ordinary project knowledge.
Once replacement checks pass, remove this temporary adapter and use the normal
work-governance route.
