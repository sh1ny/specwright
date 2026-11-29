# Tasks

## Test map

No spec deltas. Product behavior remains unchanged.

| Existing coverage or fixture regression | Test | Expected result |
|---|---|---|
| Fixture lifetime (C1) | `undo_plan_test.dart`: teardown keeps the repository until the whole test body settles | Start cleanup while the body is blocked. Release the barrier in `finally` and drain body and cleanup; the body can run Git before its directory is removed. |
| Hidden staged gitlink (C2, C4, C5, C6) | `undo_plan_test.dart`, `undo_step_test.dart`: staged gitlink cases | The configured diff hides `sub`, the explicit diff names it, and the real CLI planner/step refuse as before. |
| POSIX jj command budget (C3) | `undo_plan_test.dart`: a jj fileset over 32,766 UTF-8 bytes | The real spec paths were created and staged; full argv exceeds the byte budget but fits by character count; the planner refuses the `jj commit` step. |
| Staged archive precondition (C4) | `undo_plan_test.dart`: an unstaged archive file stops setup before commit | The fixture names the missing `tasks.md` from the NUL-delimited index comparison, and HEAD stays at its pre-archive tip. |

## 1. Isolate finish/undo fixtures

- [x] 1.1 Record the completed A2 source check and red evidence: the two linked CI jobs and the barrier regression's second `git rev-parse` failing because unconditional teardown removed its cwd. Do not rerun the historical flaky cases.
- [x] 1.2 Give each fixture a private repository, config and environment. Carry C2, C4 and C5 into setup, archive and shared gitlink fixtures. Verify C4 with a missing staged `tasks.md` and unchanged HEAD. Carry C6 into the affected planner case by running its real CLI under the fixture environment, without changing other state-probe scenarios. Verify both staged-gitlink cases with an invalid parent `GIT_DIR`.
- [x] 1.3 Carry C1 and C3 into full-body teardown and the bounded-size fileset fixture. Verify the lifetime regression, the real POSIX byte-boundary case, and the existing ordered jj plan. Run the suite map test after tracking the fixture helper.

## Workflow follow-up

- Remaining workflow: pre-ship review, PR, then CI and reviewer checks (Codex, KintsugiReview and Kody).
- Archive stays on the PR branch, with a fresh CI check on the archive head. Merge belongs to the owner.
- Releases are paused by the owner (item 159): no version bump, tag or release.
