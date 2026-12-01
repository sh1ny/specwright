## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| Batch publishers can edit notes before preparation | Preview generates an editable draft without preparing a candidate | `evals/release/test_batch_release.py` | `test_preview_round_trips_without_candidate_writes` | green |
| Batch publishers can edit notes before preparation | An unchanged draft round-trips | `evals/release/test_batch_release.py` | `test_preview_round_trips_without_candidate_writes` | green |
| Batch publishers can edit notes before preparation | Preview fails a normal pre-branch gate | `evals/release/test_batch_release.py` | `test_preview_checks_skip_worktree_before_returning_draft` | green |
| Preparation validates an edited batch draft before writing | Edited draft is committed with the bump | `evals/release/test_batch_release.py` | `test_edited_draft_uses_invocation_path_and_normalizes_crlf` | green |
| Preparation validates an edited batch draft before writing | Stale or invalid draft leaves the checkout unchanged | `evals/release/test_batch_release.py` | `test_invalid_or_stale_draft_does_not_prepare`, `test_draft_size_limit_includes_header`, `test_draft_symlink_is_refused` | green |
| Preparation validates an edited batch draft before writing | Conflicting options or absent paths are refused | `evals/release/test_batch_release.py` | `test_malformed_draft_options_are_usage_errors` | green |
| The edited batch draft uses the existing release handoff | Shipping an edited batch uses the prepared commit | `evals/release/test_batch_handoff.py` | `test_edited_draft_handoff_pins_commit` | green |
| The edited batch draft uses the existing release handoff | Publishing an edited batch uses the committed body | `evals/release/test_batch_publish.py` | `test_publish_uses_exact_edited_draft_body` | green |

## 1. Edit batch notes before preparation

- [x] 1.1 Add the mapped batch release, handoff and publish regressions. Confirm they fail on the installed pre-change `sw`.
- [x] 1.2 Implement preview and draft import, retaining the release handoff and publication rules (C1) and the main-only draft binding (C2). Run the mapped evals and the existing default path tests against the rebuilt binary.
- [x] 1.3 Document how to save and edit the draft in CLI help, the README, contributor instructions and the release skill. Check strict OpenSpec validation and proposal release notes.

## Workflow follow-up

- Run pre-ship review, ship and watch the PR, then archive on the PR branch without merging it.
