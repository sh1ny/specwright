## Test map

The deltas describe existing behavior. No runtime test needs to fail before a spec correction.

| Requirement | Scenario | Test file or mechanical check | Test name | State |
|---|---|---|---|---|
| jj undo | Undo plan on jj | `evals/finish/test_undo_jj.py` | `test_undo_plan_jj_commands_and_result` | green |
| jj undo | Archive committed on another branch | `evals/finish/test_undo_jj.py` | `test_undo_plan_jj_other_branch_moves_wc` | green |
| jj undo | Touched path already changed | `evals/finish/test_undo_jj.py` | `test_undo_plan_jj_guard_fails_first` | green |
| jj undo | Wrong branch | `evals/finish/test_undo_jj.py` | `test_undo_plan_jj_wrong_branch` | green |
| GitButler undo | Undo a deferred archive | `cli/test/finish/undo_plan_test.dart`; `evals/vcs/test_gitbutler_undo.py` | `the committed plan guards through vcs.sh and commits through it`; `test_undo_plan_uses_but_commit` | green |
| GitButler undo | Touched path has an uncommitted edit | `evals/vcs/test_gitbutler_undo.py` | `test_an_archived_member_edited_after_a_gitbutler_plan` | green |
| Native PR contracts | Snapshot outcomes are covered on the native binary | `evals/pr-pair/test_pr_snapshot.py`; `evals/pr-pair/test_parity.py` | `test_empty_pr_snapshot_parses`, `test_full_prints_the_unclipped_body`, `test_last_check_done_wakes`; `test_reviewer_config_snapshot` | green |
| Native PR contracts | Stale revision posts nothing | `evals/pr-pair/test_pr_reply.py` | `test_reply_refuses_a_changed_rev` | green |
| Native PR contracts | Removed reviewer flag | `evals/pr-pair/test_pr_snapshot.py` | `test_reviewer_flag_exits_2_naming_reviewer_config` | green |
| Native PR contracts | Reviewer config cannot be parsed | `evals/pr-pair/test_parity.py` | `test_bad_reviewer_config_exits_2_before_gh` | green |
| Snapshot precedence | A fixed case differs from its record | `evals/pr-pair/test_parity.py` | `test_fixed_cases_are_listed_differences` | green |
| Snapshot precedence | An unaffected case still matches its record | `evals/pr-pair/test_parity.py` | `test_full_for_each_kind` | green |
| Changed paths | Renamed, deleted and untracked paths count | `evals/runner/test_changed.py` | `test_renamed_deleted_and_untracked_paths_count` | green |
| Changed paths | A change to the native release command | `evals/runner/test_changed.py`; classify native paths against `evals/suites.json` without running suites | `test_one_mapped_path_runs_only_its_suite`; `classify` for the release example | green |
| Changed paths | A rule that targets one test file | `evals/runner/test_changed.py` | `test_a_file_target_runs_only_that_file` | green |
| Changed paths | An uncommitted file counts | `evals/runner/test_changed.py`; classify native paths against `evals/suites.json` without running suites | `test_an_unstaged_change_counts`; `classify` for the finish example | green |
| Changed paths | A path the map does not cover | `evals/runner/test_changed.py` | `test_an_uncovered_path_runs_every_suite` | green |
| Changed paths | Only paths that need no eval | `evals/runner/test_changed.py` | `test_only_no_eval_paths_run_nothing_and_exit_0` | green |
| Changed paths | A base that does not resolve | `evals/runner/test_changed.py` | `test_an_unknown_base_exits_2`, `test_a_base_with_no_merge_base_exits_2` | green |
| Changed paths | Suites named together with --changed | `evals/runner/test_changed.py` | `test_changed_with_suite_names_exits_2` | green |
| Undo planner offline | Plan with an unreachable origin | `evals/finish/test_undo_plan.py` | `test_plan_runs_no_network_command` | green |
| Undo planner offline | A network command added to the sw finish source | `evals/finish/test_undo_plan.py` | `test_sw_finish_source_has_no_network_command`, `test_dart_scan_names_an_injected_line` | green |

## 1. Align native workflow specifications

- [x] 1.1 C1: Confirm the jj plan sequence and both branch cases against the native undo evals.
- [x] 1.2 C2: Confirm the GitButler plan guards, read-only Git and named-path commit against the Dart ordered-step test and the GitButler undo evals.
- [x] 1.3 C3: Confirm native snapshot and reply outcomes, format 2 digest and evaluator diagnostic prefix against the PR fixtures.
- [x] 1.4 C4: Verify both native paths select the named targets and existing runner routing tests cover the behavior.
- [x] 1.5 C5: Verify the native unreachable-origin and Dart-source cases and validate the change plus the synced specs strictly.

## Workflow follow-up

- Run pre-ship review, open the PR with all five closing references, and watch it to a reviewed, green head.
- Archive on the PR branch, validate the resulting specs, and leave the merge to the owner.
