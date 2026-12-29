# Merge

Method: squash, unless the project's delivery contract prescribes another or
repository settings disallow squash; then follow the project. The subject
follows the project's PR-title convention.

Immediately before merging, re-resolve by repository, PR ID, base and head: state
open, merge state clean, every required check successful for the exact head SHA
(a check that has not appeared yet is pending, not green), required review
present, base tip unchanged. A head behind its base may be updated; that creates
a new head SHA. Stop on conflict or unexpected content. Otherwise repeat
monitoring and the final PR comparison for the updated range, then recheck
merge readiness including checks triggered by PR edits. Require post-edit
run evidence for affected checks even if the head SHA stayed the same.
Never use an admin override or other bypass, and never merge on a pending,
missing or failed required check.

Bind the merge to the verified head (for GitHub,
`gh pr merge <id> --repo <repo> --squash --match-head-commit <sha>`). Afterwards
verify the state is merged, the result's parent is the observed base tip, and its
diff against that parent equals the verified range diff.

Then monitor the project's post-merge checks on the result to a terminal state. A
failure is reported as observed; a rerun of failed jobs is investigation, so
report both runs. Stop at `merged`.
