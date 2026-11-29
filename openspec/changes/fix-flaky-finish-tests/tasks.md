# Tasks

## Test map

No spec deltas. Product behavior remains unchanged.

| Existing coverage or fixture regression | Test | Expected result |
|---|---|---|
| Fixture lifetime (C1) | `undo_plan_test.dart`: teardown keeps the repository until the whole test body settles | Cleanup starts while the body is blocked; after release that body can run another Git command, then its directory is removed. |
| Hidden staged gitlink (C2, C4, C5) | `undo_plan_test.dart`, `undo_step_test.dart`: staged gitlink cases | The configured diff hides `sub`, the explicit diff names it, and the planner/step refuse as before. |
| POSIX jj command budget (C3) | `undo_plan_test.dart`: a jj fileset over 32,766 UTF-8 bytes | Full argv exceeds the byte budget but fits by character count; the planner refuses the `jj commit` step. |

## 1. Isolate finish/undo fixtures

- [ ] 1.1 Settle A2 by reading the pinned Dart test runner's timeout callback and teardown sequence. Establish red evidence from the two historical CI jobs and an event-driven lifetime regression against unconditional deletion; do not rerun the historical flaky cases to reproduce them.
- [ ] 1.2 Give each fixture a private repository, config and environment. Carry C2, C4 and C5 into the setup runner, archive helper and shared gitlink fixture. Verify both staged-gitlink cases and their explicit cached-diff preconditions.
- [ ] 1.3 Carry C1 and C3 into full-body teardown and the bounded-size fileset fixture. Verify the lifetime regression, the real POSIX byte-boundary case, and the existing ordered jj plan. Run the suite map test after tracking the fixture helper.

## Workflow follow-up

- Complete pre-ship review, ship the PR and watch all platform checks plus Codex, KintsugiReview and Kody.
- Archive on the PR branch, verify the archive head and leave merge to the owner.
- Releases are paused by the owner (item 159): no version bump, tag or release.
