# Project reconciliation during installation and upgrade

Use for the consumer project covered by a harness installation/upgrade request.
The selected source is the comparison baseline, not unverified main or an old
session snapshot. This procedure covers all PAH-derived guidance, not a keyword
list or a single historical policy. Keep findings in conversation; no new project
registry, migration journal or permanent upgrade report is required.

## Establish scope and the pre-edit baseline

Use explicitly named consumer projects first; otherwise retain the invoking
project and resolve its checkout/worktree root even when invoked from a module.
Do not mistake the later installer cwd for the target. Source-only work grants
no consumer changes. If there is no identified consumer, report project scope
as not applicable or unresolved, as appropriate; never guess a sibling project.
A home-only or read-only request forbids project writes: report outstanding
project work separately rather than claiming a complete project upgrade.

Within an identified target upgrade, necessary updates to proven PAH-derived
project instructions are included. This does not authorize replacing independent
project policy, editing other repositories or ancestor/user-owned configuration,
moving recovery data, changing permissions/secrets, committing or publishing.
Record existing dirty files and the exact pre-edit contents of files to change;
preserve user edits and use a scoped patch/backup when needed for recovery.
Recheck for concurrent changes before writing. Temporary backups follow
[development scratch](development-scratch.md), not the tool-home installer backup.

## Follow the effective instruction sources

1. Start from the project's canonical authority and selected hosts' actual loading
   sources: root/inherited instructions, tool entrypoints, scoped overrides,
   project rules, local skills/commands and configuration that selects them.
   Names such as `AGENTS.md`, `CLAUDE.md` and `RULES.md` are candidates, not a
   universal loading specification. Use [tool coverage](../../project-adapter/references/tool-coverage.md)
   and available native diagnostics. Distinguish discovered, selected, shadowed
   and actually loaded sources. Inspect relevant nested scopes across the target
   checkout, not just the module where the upgrade began; do not scan unrelated
   business source, dependencies, generated trees, secrets or full session history.
2. Follow instruction-bearing Markdown links, imports, includes, plain path
   references, and rule-directory/glob selectors under their actual resolution
   rules. A short entrypoint can delegate policy several levels deep. Read the
   referenced sections and their further normative dependencies. Include
   conditional instructions for future applicable operations (review, commit,
   setup, recovery, etc.), even when this upgrade does not trigger that operation.
   Treat unknown activation conditions as unresolved, not inactive.
3. Keep a small worklist of source, referring section, scope/condition and status.
   Resolve identities to avoid rereading aliases/cycles; a visited cycle does not
   prove complete coverage of its other edges. Stop at covered instruction sources,
   not every ordinary documentation hyperlink. Historical examples and archives
   are not current policy unless an active instruction makes them normative.
4. For missing, unreadable, dynamic or out-of-scope references, name the affected
   path/condition and coverage gap. Read relevant permitted external authority
   without treating its reference as write permission. An inherited rule outside
   the target may remain an unresolved conflict. Never claim a clean project from
   a root-only read, a term search, or inaccessible linked content. Do not execute
   referenced commands/hooks merely to discover what an instruction says.

## Compare meaning and repair the owning source

For each relevant rule, compare its intended behavior with the selected PAH
contract and applicable native policy. Cover routing, approval gates, review,
command/skill names and providers, authority pointers, storage/recovery, scratch,
verification and installation conventions as encountered. A newer default does
not automatically invalidate a deliberate project requirement.

For retired PAH entrypoints, consult `matt-catalog.md` before updating active
references. Verify the replacement's invocation and authority in the target host.

- **Proven inherited PAH rule:** markers, an explicit attribution, previous
  payload comparison or focused history can establish provenance. Update an
  obsolete copy or adaptation to the selected behavior, retaining unrelated
  project content. Markers alone do not authorize overwriting mixed local edits.
- **Independent project decision:** preserve it, including a deliberately stricter
  requirement. A rule need not mention PAH to be inherited, and matching words
  alone do not prove ownership. Do not infer provenance from age or filename.
- **Ambiguous or materially conflicting:** investigate the relevant authority and
  available prior decision, then present the concrete conflict and proposed edit
  for the unresolved user choice. Continue independent authorized work. Do not
  silently loosen policy or declare the conflict fixed.

Edit the owning section and affected references together. Remove superseded PAH
copies only after preserving applicable local decisions; do not append a new rule
that leaves the contradictory old one active. Keep root/tool entrypoints concise
and retain on-demand loading. Put detail in the existing referenced authority,
not a pasted current harness manual or a new parallel documentation tree. An
already compatible project needs no new file, marker or version pin. Guidance
path changes do not authorize relocating existing artifacts or recovery stores.

## Verify and report both scopes

Re-follow the affected entrypoints, references, conditions and nested overrides
after edits; verify repaired links and the project's applicable documentation
checks. Inspect the diff against the pre-edit baseline for preserved custom rules.
A repeat reconciliation should propose no further changes or duplicate content.
Reuse [completion](completion.md) for applicable candidate review and checks.

Verify installed payloads and an unchanged repeat installer plan separately.
When available, use a fresh native session or loading diagnostics to establish
effective sources; exercise affected conditional loading where possible. A file
edit does not refresh an existing session, and explicit-path consumption does not
prove ordinary native discovery. Report native checks not performed as unverified.

Report selected source/version, tool-home result, project paths inspected/changed,
preserved independent decisions, unresolved conflicts/references and verification
limits. Distinguish project reconciled, unchanged after inspection, excluded by
request, and incomplete. Installer success or an unchanged plan alone cannot
establish project completion. On partial failure retain the scoped recovery
baseline; never use a blanket checkout/reset to undo unrelated project changes.
