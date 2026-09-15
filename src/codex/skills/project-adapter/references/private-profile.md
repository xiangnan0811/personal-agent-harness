# Private Project Profile

The adapter store defaults to
`~/.local/state/personal-agent-harness/project-adapters/`, or the matching
`$XDG_STATE_HOME` location. It must remain outside every project and Git
repository.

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

Identity preference is explicit local id, hashed Git remote, hashed root commit,
then a hashed local path. A single existing root-commit profile remains readable
after adding a remote; multiple candidates require explicit resolution. An
explicit id is itself hashed and is never written to the profile. A changed
remote or local path may require the explicit identity-link helper described in
the source README. Links store only keys, not paths, and never merge records.

One profile is limited to 32 KiB. A store accepts at most 200 profiles and 2 MiB.
Discovery replaces the profile for the same project key instead of appending
history.

Result meanings:

- `profile`: a current private profile was found.
- `no_adapter`: no profile exists; repository work may continue, and discovery
  can create one without changing the project.
- `valid`: every referenced project path still exists as a normal file.
- `issues`: one or more pointers became stale; rediscover before relying on it.
- command error with exit code 2: private discovery failed; do not claim that
  the repository has no instructions or verification entrypoints.
