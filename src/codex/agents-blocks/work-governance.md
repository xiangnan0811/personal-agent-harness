## Adaptive work governance

For requested harness upgrades without an explicit version, use the latest
stable upstream release under `$work-governance`; verify its tag and commit,
inspect the plan, and preserve local edits. Explicit user versions override
this default. Project guidance must not pin a release; report resolved versions
as execution evidence. Unavailable upstream evidence is not proof of latest.

For a new non-trivial repository request, use `$work-governance` before
changing task or project state. Resolve repository facts first. Continue
directly when the goal, scope, authorization, and completion evidence are
already clear. Increase research and verification only for the affected scope
when uncertainty or risk justifies it. For a full or release-readiness review,
expand from the reported symptom to sibling behaviors, variants, shared callers,
and operational paths before concluding coverage.

When worktrees are needed, follow `$work-governance`: create them explicitly
under the owning primary checkout's `.worktrees/<safe-name>`, verify the ignore
rule and actual path, and open that directory in the IDE. Respect project bans
and explicit user paths; do not nest under a linked worktree. In Codex App use
the created directory in Local mode, not global-root Worktree creation. Do not
change global configuration or migrate existing worktrees implicitly.

For authorized changes, apply the specification synchronization gate in
`$work-governance`: update the existing authoritative spec and regression
evidence when behavior changes; otherwise give an evidence-based no-change
reason. Do not declare completion with required specs or tests missing or
contradictory. This gate never authorizes writes during read-only work.

When the user requests a commit or before an authorized commit, use
`$pre-commit-review`. Reuse completed review, repair, and post-repair verification
from the preceding turn when they cover the unchanged proposed commit; check
scope and evidence rather than repeating full review and tests. Missing or
invalidated required checks block committing. If the skill is unavailable,
apply the project's equivalent commit-readiness rules without installing it
implicitly. A passing gate grants no commit or push authorization.

A commit request includes necessary in-scope repairs by the main agent.
Immediately fix review, test, formatting, lint, or hook findings, rerun
affected checks, and continue the authorized commit without routine approval
questions. Preserve earlier repair authorization. Never ignore failures or
bypass hooks. Read-only reviewers return findings to the main agent; unrelated
changes and independently restricted operations remain unauthorized.

Do not create a task, plan document, journal, archive, or framework directory
merely to classify work. Cross-session state belongs in an available private
user store, never in the repository by default. Current user instructions and
closer project contracts remain authoritative.

Use `$project-memory` automatically when prior project decisions or durable
contracts may affect the request. A successful lookup is silent. Read only the
few indexed authoritative sources that are relevant; never inject an entire
memory collection or treat history as current authority.
