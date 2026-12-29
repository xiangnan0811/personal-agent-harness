# User documentation

Start with the requested audience, task and product version. Inspect the
existing entry points, project authority, implementation, tests and available
checks. Apply only the steps relevant to the requested scope.

An audit stays read-only. Return findings and proposed fixes in conversation.
For authorized writing or restructuring, make the smallest coherent change
that lets readers complete the task. Preserve project conventions and public
paths. Resolve changes of authority or layout with the user before moving
content. Documentation work grants no permission to change product behavior,
install tools, publish, or add a site or CI workflow.

## Follow the reader's path

- Identify supported ways to use the product from actual entry points. For
  each mode in scope, show how to choose it, prerequisites, the shortest path
  from a fresh start to a useful result, and how to recognize success.
- Give each fact one authoritative home. Link from other paths with enough
  context to act. Reuse generated references and edit their source. Surface
  conflicts between promised and observed behavior with evidence.
- Explain concepts in dependency order, introducing each term before use.
  Keep background off the critical path to first success.
- Organize guides by user goal. Give starting conditions, ordered actions,
  expected results and recovery for likely failures. Warn before side effects.
- Compare the affected reference against the public interface. Cover supported
  operations, inputs, types, required values, defaults, precedence, incompatible
  combinations, outputs, errors and side effects where applicable. Flag missing
  entries and obsolete options.

## Verify and report

Walk each affected path from its published entry point. Check examples as
printed, including setup, working directory, placeholders and expected output.
Run safe examples within authorization and compare observed results. For a
read-only audit, inspect any example that would write or contact an unauthorized
service without executing it. Mark unrun examples and explain what remains
unverified. Never infer success from a similar command in a test.

Check links from the reader's location, including navigation, rendered heading
anchors and incoming links to moved or renamed sections. Verify old URLs and
fragments still reach the intended content through preserved targets or
existing redirects. For external checks, verify a public read-only destination
and keep project data and credentials out of URLs, headers and bodies. Without
separate authority, leave private or signed links unrequested and report the
gap without reproducing sensitive parameters. Report unresolved breaks.
Reuse available checks without requiring a site build or new CI setup.

Report the affected reader task, exact location, evidence and smallest fix
for each material finding. For edits, summarize what changed, what you
verified for each affected mode and any remaining gaps.
