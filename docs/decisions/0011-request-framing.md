# Request Framing Methods

- Status: accepted for 0.11.15
- Continues [selective skill ownership](0004-selective-skill-ownership.md), [explicit delivery and cleanup](0006-explicit-delivery-and-cleanup-methods.md) and [proportionate safeguards](0010-proportionate-safeguards.md).

## Context

pstack's `reframe` and `sharpen` methods were widely discussed as a way to
improve a request before work starts. PAH already has strong execution, review
and completion contracts, but no small read-only method for checking the
problem's vocabulary or deepening the requested work against the project's real
constraints. The `in-your-own-words` method was considered and left out; ordinary
conversation covers a brief restatement without another entrypoint.

## Decisions

### Two explicit-only entries share one contract

`pah-reframe` and `pah-sharpen` are optional skills with
`disable-model-invocation: true`. They use the `pah-` prefix because the bare
names are generic enough to collide with host or personal commands. The shared
contract lives in `work-governance/references/request-framing.md`, which remains
installed when either optional skill is skipped. Each `SKILL.md` owns its
procedure and repeats the read-only and stopping constraints, because OMP,
AGY, Pi and Claude do not install `agents/openai.yaml`.

The methods add no router line and never start on the model's own initiative.
Invoking one selects a way to rewrite the request; it does not authorize
implementation. A rewritten request is produced only after the skill's gate
permits it.

### Reframe is bounded by usefulness

The working interpretation is one sentence, not a separate playback stage.
Terms are capped at eight with no minimum; a candidate label counts as a term.
Existing project terms are reused without counting. Neighboring fields are
optional and capped at two. A term that depends on an unconfirmed public source
is removed; a term whose source is only illustrative may remain with
`未验证示例` and no URL. Ambiguity that changes the target or scope produces one
question and a stop, not a silent choice. Readings the material supports that
point to different change sites, layers or owners count as that ambiguity even
when both could be pursued; a live probe showed a model merging them into one
rewrite, so the procedure now forbids it.

### Sharpen starts from project reality

Before expert advice, the method states three to five checkable project facts
with `path:line`; each fact says what it makes necessary or rules out. A user
quotation can support a recommendation but does not count as a gate fact. With
fewer than two facts, it asks one decision-changing question or stops. Every
recommendation must carry a project or user basis, a real trigger and the
user-visible consequence; unsupported recommendations are deleted. The
four upstream questions are internal prompts, not an invitation to invent expert
consensus. Safety, operations, configuration and migration steps still need a
plausible trigger and a reason existing mechanisms miss it.

### Read-only includes private state

Neither method writes the workspace, scratch, recovery state or a private cache.
Project files are read directly; discovery that persists a profile is skipped.
A helper invocation uses `PYTHONDONTWRITEBYTECODE=1 python3 -B` and is read-only;
discovered verification commands are read, not executed. Public searches and
fetches use generic, public concepts and omit project names, paths, code, errors,
identifiers and credentials. No web access is a valid outcome with no links.

### Prose is the mechanism

The skills are instructions, not hooks, permission gates or enforcement code. A
model that ignores them is a host and trust matter. Acceptance therefore combines
static installation checks with live probes; the live probes are evidence of
observed behavior, not a claim that every host enforces the boundary.

## Consequences

The default context path is unchanged: neither skill is model-eligible and
neither is required. Installations may skip either or both. Hosts that expose
explicit-only skills through native discovery gain an entrypoint; hosts that only
read by path require an explicit file read. The main residual risk is prose
drift and model non-compliance, which review and live probes can expose but not
eliminate.
