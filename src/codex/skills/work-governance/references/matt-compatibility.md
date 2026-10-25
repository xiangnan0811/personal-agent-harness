# Matt skill compatibility

Read this before using a bundled Matt method, including dependencies reached from
another method. Current user instructions and project authority govern. The local
entrypoint and these adaptations override conflicting upstream steps; retain the
rest of the complete method and its supporting resources.

## Loading and invocation

The [catalog](matt-catalog.md) maps every pinned upstream skill to an installed
entrypoint and a complete offline method. Read only the selected method and needed
resources. Upstream `SKILL.md` files are named `METHOD.md` inside the snapshot so
hosts cannot discover a second, unadapted skill. Markdown links are adjusted;
other prose and scripts are preserved. `UPSTREAM-OPENAI.yaml` records original
metadata, not active host policy. Scripts are templates/resources, never install
hooks. The snapshot has no live fetch/update requirement.

Use the host's supported invocation mechanism, not an assumed literal `Skill`
tool. Resolve upstream `implement` to `matt-implement` and `handoff` to
`matt-handoff`; never claim native command names. When an optional entrypoint is
omitted, its bundled method remains readable through the catalog under these same
adaptations. That is explicit file consumption, not native skill discovery.
Experimental and frozen categories remain available with their upstream status.

## Scope and continuation

Installing or reading a skill grants no task execution permission. An authorized
task proceeds through relevant verification and native review under
[completion](completion.md); existing agreement needs no ceremonial reconfirmation.
Read-only requests stay read-only. No automatic tracker publication, comments,
assignments, closing/deleting issues, commit, push, merge, configuration changes,
consumer installation, schedules or background session launch. Use the actual
request's authorization; prepare a concrete draft before a genuinely needed approval.

Research facts directly or with authorized native delegation. Upstream mandatory
fan-out, all-work-in-children, fixed worker counts, merge agents and throwaway
branch pushes are optional mechanisms, not requirements. Sequential execution is
valid. Scope, native permission, resource limits and review policy govern workers.
Do not clear/compact sessions, impose token-window thresholds or require a new
session per phase. Handoff when useful and requested.

Deep grilling requires an explicit grill/stress-test request, including explicitly
chosen interview modes. Selecting `ask-matt`, `wayfinder`, triage or architecture
does not itself start a deep interview. Ordinary clarification is conversational;
facts are investigated, user-owned choices are asked, settled choices carry forward.
Documentation and implementation authorization remain separate from an interview.

## Authority and destinations

Reuse existing project setup, domain terminology, specs, decision records and
tracker configuration. Setup is not a prerequisite to use a method. Local tracker
support needs no remote account. Translate upstream `.scratch/`, root process
files and OS-temp defaults to [project-local scratch](development-scratch.md).
Explicit handoffs use [dedicated recovery](handoff.md), not scratch or OS temp.
An active multi-session map and its linked artifacts must survive scratch cleanup;
retain it while pending and carry its exact location in a recovery handoff.

Durable teaching workspaces, requested writing outputs and approved workflow specs
are deliverables, not disposable process notes. Honor their selected destination;
reuse existing files and avoid unrelated root-level additions. Domain/glossary,
wiki and ADR writes require the corresponding authorized task; never introduce
competing project authority or store secrets/transcripts as memory.

## Existing engineering adaptations

The local execution, specification, ticket, handoff, diagnosis, testing, design,
prototype and retrospective methods remain authoritative where they differ from
upstream. In particular: no mandatory pipeline, no automatic spec publication,
no default expand-contract shim, no permanent-test mandate for every edit, no
re-running a supplied failure merely to believe it, and no prototype commit or
production adoption by default. Review covers the actual requested candidate,
including relevant uncommitted files, and uses the host's review policy. Read-only
architecture surveys return inline findings; HTML artifacts require requested
materialization. PR drafting follows the project template and preserves upstream
credits; it does not publish the PR.

Missing platform capabilities are reported precisely. A platform-specific method
may produce a reviewable configuration or launch command, but cannot claim the
hook, session, service or dependency ran without observed evidence. Verify current
platform commands and dependencies before applying them.
