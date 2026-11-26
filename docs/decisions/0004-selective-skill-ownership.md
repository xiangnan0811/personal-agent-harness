# Selective upstream adoption and skill ownership

- Status: accepted for the 0.11.0 source
- Continues [the implementation basis](0003-implementation-basis.md) and its explicit interview rule.

Before 0.10.0, PAH bundled a broad offline Matt catalog. In 0.10.0 PAH adopted
selected Matt and pstack behavior into shared owners across five installers.
Keeping the full upstream catalog discoverable would duplicate prompts,
coordination procedures and invocation choices. Upstream source and license
attribution stay in the [adaptation record](../../src/codex/skills/work-governance/references/upstream-notices.md).
Future adoption is selective and can land in an existing owner's procedure,
project runner or verified native mechanism.

In 0.11.0, `grill-with-docs` owns explicit design interviews, `code-review`
owns read-only candidate review, and `pah-implement` owns explicit implementation
from an approved request, ticket or whole specification. Native review and
`pre-commit-review` retain their respective dispatch and commit-candidate
responsibilities. Execution and completion remain the implementation contracts.

Live compatibility wrappers would leave multiple names for the same work. The
[legacy map](../../src/codex/skills/work-governance/references/matt-catalog.md)
carries retired names for project reconciliation. The installer uses explicit
retirement and rollback, carries forward compatible saved optional selections,
and identifies the new required review owner in the plan. Pinned pstack
adaptations use existing verification, design, execution and work records.

### 0.11.1 review and PR names

In Claude Code 2.1.332, installing PAH 0.11.0 changes the effective
`/code-review` provider from Claude's bundled skill to PAH's required skill.
All five hosts now use `pah-review` for PAH review and `pah-pr` for optional
PR drafting. This keeps shared workflow references portable and leaves both
unqualified names available to native or personal providers. The
[migration notes](../releases/0.11.1.md) describe how upgrades preserve selections.
