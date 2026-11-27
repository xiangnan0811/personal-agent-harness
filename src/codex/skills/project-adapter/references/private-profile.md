# Private Project Profile

The adapter store defaults to
`~/.local/state/personal-agent-harness/project-adapters/`, or the matching
`$XDG_STATE_HOME` location; a set `PERSONAL_AGENT_HARNESS_HOME` takes
precedence over both. Recovery state (`private_work_state.py`) deliberately
ignores both overrides. It remains outside the protected target checkout
(or supplied non-Git project directory), including when invoked from a module.
The root cannot contain the target project either. An explicitly selected cache
may live in another checkout's proven ignored/untracked subtree, such as
source-local verification scratch. The containing worktree's own ignore rules
and index must pass; an outer repository's exclusion is not sufficient.
Links, reparse paths, malformed metadata and Git command failures are errors.
This evidence-based exception does not change global default construction and
applies equally to CLI- and environment-selected paths. Missing-cache reads
create nothing. Profiles remain disposable pointer-only caches, never authority.

Each profile contains only:

- a one-way workspace key, the repository key, the relative module path inside
  that repository, and the identity method used to derive the repository key;
- repository-relative paths to a few existing authority and build files,
  collected from the current directory up to the git root, including markdown
  files under `docs/decisions/` and `docs/contracts/` when present;
- coarse stack names;
- generated test, build, lint, and type-check command entrypoints;
- discovery and update timestamps.

A repository root profile is not a substitute for a subdirectory profile.
`show` does not reuse another workspace's file map. Schema 1 profiles remain
readable and keep their original source resolution.

It never stores the project path, Git remote, repository name, file contents,
script bodies, environment values, credentials, prompts, conversations, task
history, or command output.

New identities are keyed, in order, by an explicit local id, the local Git
common directory, then a hashed local path. The common-directory key is per
repository, so worktrees of one repository share a repository key while two
independent clones of the same remote do not. A workspace key derived from the
checkout and the module path inside it distinguishes subdirectories and
worktrees. Hashed Git remote and root-commit keys do not create new identities;
they are read only as fallbacks, so a profile written by an earlier version
stays usable when it is the single matching candidate, while multiple
candidates require explicit resolution. An explicit id is itself hashed and is
never written to the profile. Moving a project or associating two clones
requires the sibling `work-governance/scripts/link_identity.py` helper: preview
with `--kind adapter --project <path> --previous-key <previous_key>`, then rerun
with `--apply --expected-key <key shown by the preview>` once confirmed. Links
store only keys, not paths, and never merge records. A symlinked or
reparse-point `--project` path is refused.

One profile is limited to 32 KiB. A store accepts at most 200 profiles and 2 MiB.
Discovery replaces the profile for the same project key instead of appending
history.

Result meanings:

- `profile`: a stored profile was found; run `audit` before reuse. This result
  alone does not establish that its pointers or generated commands are current.
- `no_adapter`: no profile exists; repository work may continue, and discovery
  can create one without changing the project.
- `valid`: authority/build pointers, stack signals and generated commands match
  current discovery.
- `stale`: discovery differs from the cached pointers, signals or commands;
  run `discover` before reuse.
- `issues`: the stored profile is invalid or unreadable. Report the problem;
  `discover` also refuses a damaged profile rather than overwriting it.
- `needs_link`: a legacy remote/root-commit profile needs an explicit identity
  association. The result supplies its `previous_key` and a `hint` naming the
  link command above; do not link automatically.
- `created` / `updated`: discovery wrote a new profile or replaced a valid one.
- command error with exit code 2: private discovery failed; do not claim that
  the repository has no instructions or verification entrypoints. Invalid cached
  field types return a controlled JSON error without rewriting the damaged file.
