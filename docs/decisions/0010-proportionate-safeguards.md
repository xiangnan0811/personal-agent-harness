# Proportionate Safeguards

- Status: accepted
- Adds to the engineering judgment of the completion contract; the cap in [0009](0009-resumable-delivery-and-public-read-only-checks.md) rises again.

## Context

Reviewing three weeks of agent sessions on two small self-hosted products (one
user or a team of five) showed the same drift, across planning, implementation
and review:

- Plans threat-modeled by default. A self-update feature came back with signed
  permits, a dedicated privilege, an operator allow-list and a per-host key
  registration, so the first upgrade needed environment variables, key files and
  manual steps the product never required before.
- Review findings were treated as obligations. A page fix grew from 61 to 134
  files over repeated review rounds and ended with a global lock order.
- Normal states were shown as errors, and manual steps were pushed onto the user.
- The user had to ask "what defense did you add?" before any pruning happened,
  three times. Each time the agent pruned well and admitted the judgment belonged
  in the plan.

The completion contract only said safeguards must be justified and that evidence
creates no hardening obligation. Nothing asked who the audience was, what a
safeguard costs the person operating the product, or whether a finding could
happen in real use. Host orchestration prompts added pressure the other way:
risk keywords selected the heaviest process, reviewers hunted races and edge
cases, and readiness required every confirmed finding closed.

## Decisions

- **A safeguard needs a reason, not just a risk.** It is sized to the stated
  audience, scale and threat model, else the simplest design meeting the request,
  and added only for a trigger plausible in real use, a user-visible consequence
  and a reason existing mechanisms miss it. A check that only pre-empts blame is
  not a safeguard. Protections against real failures stay: the preserve list in
  the completion contract is unchanged.
- **Operator and user cost is design input.** Setup, deployment, upgrade,
  configuration, credential and manual steps are product surface. An added step
  is stated against the current path before implementation and decided by the
  user; simplifying or automating comes first. Slow, empty or large states are
  not errors. Requested behavior is delivered whole, not phased unprompted.
- **A review finding binds through a reachable trigger.** Hardening beyond the
  stated use is optional and never widens the change. Reviewers also flag added
  safeguards, configuration and operator steps that lack a trigger.
- **Reports carry what changes the user's next decision.** Unrun checks take one
  line. Honest status labels stay; ritual caveats go.
- **Host prompts carry the same counterweight locally.** Planner, reviewer,
  implementer and advisor prompts belong to the host and are edited there; this
  repository only states the shared principle.
- **The direct-route word cap rises from 1150 to 1210.** The Claude startup total
  and the known-implementation route, which are nearly the same file set. The
  router (450) and entrypoint (300) caps are unchanged. The cost is about eighty
  tokens per implementation session; the risk is losing the pressure that keeps
  instructions short, so the cap rises only for a recorded reason, and the added
  text replaces the weaker "evidence alone creates no hardening obligation"
  sentence rather than stacking on it.
- **Still no enforcement.** This is operating guidance, not a hook or a gate. It
  cannot guarantee behavior; the plan-time statement of added steps is where it
  helps most.
