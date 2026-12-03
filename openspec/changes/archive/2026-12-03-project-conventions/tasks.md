# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| Project branch prefixes | Nested prefix | evals/update/test_inflight.py | test_nested_prefix_selects_paired_branch | green |
| Project branch prefixes | GitButler recognizes the active change directory | cli/test/vcs/gitbutler_backend_test.dart | a nested prefix owns the same active change directory | green |
| Project branch prefixes | Unmatched name | evals/update/test_inflight.py | test_custom_branch_fallback | green |
| Project branch prefixes | Ambiguous or invalid map | evals/update/test_inflight.py | test_invalid_branch_map_refuses | green |
| Project branch prefixes | Existing conventional branch | evals/update/test_inflight.py | test_custom_prefixes_keep_legacy_and_recorded_branches | green |
| Project branch prefixes | Branch outside update's configured prefixes | evals/update/test_inflight.py | test_custom_prefixes_keep_legacy_and_recorded_branches | green |
| Project branch prefixes | Another prefix already holds the change | evals/update/test_inflight.py | test_change_branch_finds_existing_change_at_another_prefix | green |
| Project branch prefixes | Custom branch has no record at archive | evals/git-workflow/test_instructions.py | test_archive_checks_recorded_branch_before_moving | green |
| Subject format | Ticket-style commit | evals/git-workflow/test_fit_subject.py | test_custom_task_subject | green |
| Subject format | Invalid format | evals/git-workflow/test_fit_subject.py | test_invalid_subject_conventions_do_not_edit | green |
| Subject format | Metadata remains distinct from user content | evals/git-workflow/test_task_cover.py | test_custom_scope_ignores_legacy_looking_subject | green |
| Subject format | Workflow message fields | evals/git-workflow/test_fit_subject.py | test_custom_workflow_subjects | green |
| Subject format | Formatted archive and local merge | evals/git-workflow/test_fit_subject.py | test_custom_workflow_subjects | green |
| Subject limit | Longer subject limit | evals/git-workflow/test_fit_subject.py | test_configured_limit_keeps_longer_subject | green |
| Subject limit | First word does not fit | evals/git-workflow/test_fit_subject.py | test_custom_prefix_and_first_word_do_not_fit | green |
| Subject limit | Invalid limit | evals/git-workflow/test_fit_subject.py | test_invalid_subject_conventions_do_not_edit | green |
| Task evidence | Exact match | evals/git-workflow/test_task_cover.py | test_trailer_match_is_exact | green |
| Task evidence | Task ID inside other text | evals/git-workflow/test_task_cover.py | test_task_id_inside_text_is_not_evidence | green |
| Task evidence | Task covered twice | evals/git-workflow/test_task_cover.py | test_task_covered_twice_names_both | green |
| Task evidence | Trailer outside its group | evals/git-workflow/test_task_cover.py | test_cross_group_trailer_reported | green |
| Task evidence | Formatted task commit | evals/git-workflow/test_task_cover.py | test_custom_task_trailers_cover_exact_change | green |
| Task evidence | Formatted commit has the wrong change or group | evals/git-workflow/test_task_cover.py | test_custom_scope_ignores_legacy_looking_subject | green |
| Custom task trailers | No user trailer | evals/git-workflow/test_fit_subject.py | test_custom_task_subject | green |
| Custom task trailers | User trailers follow the generated trailers | evals/git-workflow/test_fit_subject.py | test_custom_group_preserves_user_trailers | green |
| Custom task trailers | Resume after settings changed | evals/git-workflow/test_instructions.py | test_resume_reuses_full_custom_task_message | green |
| Custom task trailers | Interrupted jj commit | evals/vcs/test_advance.py | test_advance_respects_custom_scope_over_legacy_subject | green |
| Finish resume | Interrupted after the archive commit, local mode | evals/git-workflow/evals.json | eval-finish-resume-after-archive-commit | green |
| Finish resume | Interrupted after the merge, before the branch deletion | evals/git-workflow/test_instructions.py | ChangeFinishResume | green |
| Finish resume | Resumed on the branch it deletes | evals/git-workflow/test_instructions.py | ChangeFinishResume | green |
| Finish resume | Archive-recovery branch after the change merged | evals/git-workflow/test_instructions.py | ChangeFinishResume | green |
| Finish resume | Store merged by hand, code PR still open | evals/git-workflow/test_instructions.py | ChangeFinishResume | green |
| Finish resume | Interrupted after the archive commit, pr mode | evals/git-workflow/test_instructions.py | ChangeFinishResume | green |
| Finish resume | Every repo already done | evals/git-workflow/evals.json | eval-finish-resume-from-main | green |
| Finish resume | Archive commit not found | evals/git-workflow/test_instructions.py | ChangeFinishResume | green |
| Finish resume | Archive committed on the branch but archive paths dirty | evals/git-workflow/test_instructions.py | ChangeFinishResume | green |
| Release merge evidence | Format changes after a local merge | evals/release/test_release.py | test_local_merge_marker_outlives_subject_setting | green |
| Release merge evidence | Marker on a non-merge | evals/release/test_release.py | test_local_merge_marker_outlives_subject_setting | green |
| Archive gate | Custom subject on an archive-only commit | evals/review-routes/test_review_run.py | test_gate_accepts_archive_trailer | green |
| Archive gate | Legacy archive with a scope trailer | evals/review-routes/test_review_run.py | test_gate_accepts_legacy_archive_with_scope_trailer | green |
| Archive gate | Shorter limit without a subject template | evals/git-workflow/test_fit_subject.py | test_limit_only_preserves_archive_proof | green |
| Archive gate | Code change in the archive commit | evals/review-routes/test_review_run.py | test_archive_trailer_does_not_bypass_path_checks | green |
| Archive gate | Trailer names a different change | evals/review-routes/test_review_run.py | test_wrong_archive_trailer_overrides_legacy_subject | green |
| Store release proof | Code PR merged in the range | evals/release/test_release.py | test_merged_pr_in_range | green |
| Store release proof | Batch with no supported PR interface | evals/release/test_batch_release.py | test_non_github_pr_mode_prepares_store_notes_for_manual_merge | green |
| Store release proof | PR from another prefix | evals/release/test_release.py | test_other_prefix_is_not_proof | green |
| Store release proof | Prefix changed after the code PR merged | evals/release/test_release.py | test_recorded_branch_counts_after_prefix_changes | green |
| Store release proof | Code still pending | evals/release/test_release.py | test_pending_left_out | green |
| Store release proof | PR discovery fails | evals/release/test_release.py | test_discovery_failure_stops | green |
| Store release proof | Batch preparation cannot discover merged PRs | evals/release/test_batch_release.py | test_store_discovery_failure | green |
| Store release proof | Store and code use separate named remotes | evals/release/test_release.py | test_release_notes_resolve_independent_named_remotes | green |
| Store release proof | Local-store archive has not reached store main | evals/release/test_release.py | test_release_notes_exclude_archive_only_on_manual_share_branch | green |
| Release ordering | Pre-release versions are ordered numerically | evals/release/test_release.py | test_semver_release_order_and_spelling | green |
| Release ordering | The branch version is compared with main | evals/release/test_release.py | test_semver_check_compares_the_branch_with_main | green |
| Release ordering | Build metadata is not a bump | evals/release/test_release.py | test_semver_metadata_is_not_a_bump | green |
| Release ordering | Calendar release boundary | evals/release/test_release.py | test_calver_boundary_and_invalid_months | green |
| Release ordering | Scheme does not change installed version | evals/release/test_release.py | test_calver_boundary_and_invalid_months | green |
| Release ordering | Unsupported scheme | evals/release/test_release.py | test_unknown_scheme_stops_before_writes | green |
| Release ordering | Current version is incompatible with the configured scheme | evals/release/test_release.py | test_incompatible_current_version_is_bad_current | green |
| Release ordering | Batch prepare refuses incompatible main | evals/release/test_batch_release.py | test_incompatible_current_version_stops_batch_prepare | green |
| Release ordering | Batch ship refuses incompatible main | evals/release/test_batch_handoff.py | test_calendar_ship_checks_the_current_main_version | green |
| Release ordering | Earlier tags use an incompatible scheme | evals/release/test_batch_release.py | test_batch_ignores_historical_tags_from_another_scheme | green |
| Release ordering | Equal SemVer precedence in previous tags | evals/release/test_batch_release.py | test_batch_semver_tag_precedence_breaks_ties_by_history | green |
| Roadmap merge proof | Both repos merged | evals/git-workflow/evals.json | roadmap store status, local and PR cases | green |
| Roadmap merge proof | Date-prefixed change merged | evals/git-workflow/evals.json | roadmap store status, local case | green |
| Roadmap merge proof | Code partly integrated | evals/git-workflow/evals.json | roadmap store status, local and PR cases | green |
| Roadmap merge proof | Same branch name merged from a fork | evals/git-workflow/evals.json | roadmap store status, PR case | green |
| Roadmap merge proof | Code PR merged into another branch | evals/git-workflow/evals.json | roadmap store status, PR case | green |
| Roadmap merge proof | Planning-only change squash-merged | evals/git-workflow/evals.json | roadmap store status, PR case | green |
| Roadmap merge proof | Store fetch fails | evals/git-workflow/evals.json | roadmap store status, PR case | green |
| Roadmap merge proof | Custom local merge remains proof | evals/release/test_release.py | test_local_merge_marker_outlives_subject_setting | green |
| Roadmap merge proof | Same final segment on another prefix | evals/release/test_release.py | test_recorded_branch_counts_after_prefix_changes | green |

Release tests exercise the Git evidence reader in `sw release`. `ChangeFinishResume` checks the finish skill's instructions; it does not run an agent through custom merge recovery end to end.

## 1. Convention evidence contract

- [x] 1.1 Write ADR 0050 and update the architecture index and evidence contracts (C3). Verify the ADR names the branch record and legacy evidence it retains.

## 2. Branch conventions

- [x] 2.1 Write and run the branch settings, duplicate-branch and update scan regressions in `evals/update/test_inflight.py`; record the missing behavior.
- [x] 2.2 Resolve and validate branch settings in `sw`, use them before both branch writes, and record custom branch names in the first planning commit. Use the record in update and before archive. Run the new branch and update regressions, and check `openspec schema validate specwright`. Document `branch.prefixes` and `branch.default_prefix` in the matching README section and template.

## 3. Commit subjects and task evidence

- [x] 3.1 Write and run the custom fit, task coverage and custom message recovery regressions in the test map; record the missing behavior.
- [x] 3.2 Render and fit custom subjects without changing the existing defaults. Update task and group commits, planning, amendments and review fixes, and read custom coverage without guessing from subjects. Run the stepped fit, task coverage and skill modules. Document the settings in the README and template, including where project and user trailers go.

## 4. Archive and merge evidence

- [x] 4.1 Write and run the archive gate and release store proof regressions; record the missing behavior.
- [x] 4.2 Render archive and local merge messages, and update their readers in finish, preship review, roadmap and release. Preserve range and path checks (C2) and exact branch/repository proof (C1, C6). Run the affected gate and store notes cases. Document archive and merge messages in the README table.

## 5. Release version ordering

- [x] 5.1 Write and run the custom scheme cases for bump, check, batch preparation and release history in the test map; record the missing behavior.
- [x] 5.2 Share order and validation across release operations without changing the install version or default release behavior (C4, C5). Run the affected version, branch checks, history and batch tests. Document the scheme and version patterns in the README, template and release skill.

## 6. Workflow verification

- [x] 6.1 Validate the OpenSpec change and schema, verify the eval suite map and check proposal release notes. Re-run the specific compatibility cases from the test map; leave multiplatform suites to CI.

## Workflow follow-up

- Pass Claude pre-ship review. Ship and watch the PR until code CI and both GitHub reviews settle.
- Archive on the PR branch, validate the synced specs, and leave the merge to the owner.
