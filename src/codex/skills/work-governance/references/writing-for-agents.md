# Writing instructions for agents

Use when authoring harness methods or project instructions, not as an ordinary-task prerequisite. [Upstream adaptation and license](upstream-notices.md).

For an explicitly requested [instruction audit](instruction-audit.md), assess
each obligation before proposing reductions. Ordinary authoring skips the audit.

## Give each obligation one owner

Name the authority and the concrete trigger. Separate authorization/routing, implementation method and completion ownership; do not repeat full procedures in every entrypoint. A concise wrapper points to one shared method. Local authority outranks a generic recipe. Explain what the instruction does not authorize, especially Git, data, external operations and persistent configuration.

Use progressive disclosure: always-on text carries only routing and essential boundaries; descriptions help selection; method references load on demand. A pointer says when to read it, where it resolves after installation and what decision it supports. Keep referenced shared procedures with required owners so omitting an optional wrapper cannot break installed paths. Keep the Markdown dependency graph acyclic; do not link shared methods back to their wrappers or the router.

Avoid caching environment facts, command catalogs or project structure that can be discovered from an authoritative manifest. Co-locate lasting behavior with its existing owner rather than making a competing specification. Delete obsolete instructions after a cutover; examples should not become duplicate policy.

## Write actionable contracts

Use concrete scenarios, consequences and observable completion instead of ceremonial reports, arbitrary counts or slogans. Distinguish requirements from suggestions, facts from assumptions, and agreed decisions from open choices. Include a sequential/direct fallback when optional dispatch is unavailable; never silently reduce the promised outcome. Use ordinary language before jargon and offer a demonstration when it resolves misunderstanding.

Make write boundaries and artifact destinations explicit. A process command is not automatic permission to publish, install or commit. Read-only methods can return useful results in conversation; do not require filesystem receipts to prove compliance.

## Invocation metadata is host-specific

In this source catalog, user-command skills declare `disable-model-invocation: true` and Codex `policy.allow_implicit_invocation: false`. Model-eligible methods omit the disable flag and declare implicit invocation true. Keep descriptions concise and meaningful; do not claim explicit-only descriptions cost zero context or that every host interprets both controls equivalently.

Use the supported host invocation mechanism or read an installed method reference by path. No method requires a tool literally named `Skill`. Manual file consumption proves neither native discovery nor provider equivalence; record those observations separately. Native substitutes must match behavior, authorization and storage, not merely names.

Validate instruction changes against representative behavior and installed reference closure using the project's authorized checks. Phrase-copy tests do not establish semantic compliance. Report only exercised checks and actual host observations; do not present source metadata as runtime enforcement.
