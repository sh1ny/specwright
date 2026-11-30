# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| change-finish → Finish offers a release once the change is on main | Untagged version after a PR merge | `evals/release/test_skill_text.py` | `TestFinishText.test_offers_untagged_oldest_first` | green |
| change-finish → Finish offers a release once the change is on main | Auto release | `evals/release/test_skill_text.py` | `TestFinishText.test_release_step_before_roadmap_offer` | green |
| change-finish → Finish offers a release once the change is on main | An earlier version was left untagged | `evals/release/test_skill_text.py` | `TestFinishText.test_offers_untagged_oldest_first` | green |
| change-finish → Finish offers a release once the change is on main | Version already tagged | `evals/release/test_skill_text.py` | `TestFinishText.test_no_offer_when_untagged_empty` | green |
| change-finish → Finish offers a release once the change is on main | Releases disabled | `evals/release/test_skill_text.py` | `TestVersionCheckOptIn.test_version_check_only_with_release_enabled` | green |
| change-finish → Finish offers a release once the change is on main | Batch mode with auto still set | `evals/release/test_skill_text.py` | `TestFinishText.test_release_step_before_roadmap_offer` | green |
| change-finish → Finish offers a release once the change is on main | Auto publish fails | `evals/release/test_skill_text.py` | `TestFinishText.test_publish_failure_keeps_roadmap_offer` | green |
| change-finish → Local finish publishes no tag without a push decision | Local merge with auto release | `evals/release/test_skill_text.py` | `TestFinishText.test_local_mode_never_publishes` | green |
| change-finish → Local finish publishes no tag without a push decision | Local merge after main was pushed | `evals/release/test_skill_text.py` | `TestFinishText.test_local_mode_reads_local_tags_unfenced` | green |
| change-finish → Local finish publishes no tag without a push decision | Local batch changes do not offer releases | `evals/release/test_skill_text.py` | `TestFinishText.test_release_step_before_roadmap_offer` | green |
| change-finish → Local finish lists untagged versions from local tags | Local finish with a github.com origin and no login | `evals/release/test_skill_text.py` | `TestFinishText.test_local_mode_reads_local_tags_unfenced` | green |
| change-finish → Local finish lists untagged versions from local tags | Local finish in batch mode | `evals/release/test_skill_text.py` | `TestFinishText.test_release_step_before_roadmap_offer` | green |
| pr-merge → Watch offers a release after an agent merge | Unattended agent merge with auto release | `evals/release/test_skill_text.py` | `TestWatchText.test_release_only_after_cleanup` | green |
| pr-merge → Watch offers a release after an agent merge | Offer without auto | `evals/release/test_skill_text.py` | `TestWatchText.test_offer_without_auto` | green |
| pr-merge → Watch offers a release after an agent merge | An earlier version was left untagged | `evals/release/test_skill_text.py` | `TestWatchText.test_untagged_oldest_first` | green |
| pr-merge → Watch offers a release after an agent merge | Cleanup stopped | `evals/release/test_skill_text.py` | `TestWatchText.test_release_only_after_cleanup` | green |
| pr-merge → Watch offers a release after an agent merge | Publish fails after the merge | `evals/release/test_skill_text.py` | `TestWatchText.test_publish_failure_reported` | green |
| pr-merge → Watch offers a release after an agent merge | Batch mode with auto still set | `evals/release/test_skill_text.py` | `TestWatchText.test_release_only_after_cleanup` | green |
| project-planning → Close offers untagged releases | Versions left untagged | `evals/release/test_skill_text.py` | `TestCloseText.test_offer_needs_yes_and_never_blocks` | green |
| project-planning → Close offers untagged releases | Everything tagged | `evals/release/test_skill_text.py` | `TestCloseText.test_offer_needs_yes_and_never_blocks` | green |
| project-planning → Close offers untagged releases | No tag yet | `evals/release/test_skill_text.py` | `TestCloseText.test_offer_needs_yes_and_never_blocks` | green |
| project-planning → Close offers untagged releases | User declines | `evals/release/test_skill_text.py` | `TestCloseText.test_offer_needs_yes_and_never_blocks` | green |
| project-planning → Close offers untagged releases | Releases disabled | `evals/release/test_skill_text.py` | `TestCloseText.test_disabled_no_offer` | green |
| project-planning → Close offers untagged releases | Batch mode in interactive or autonomous close | `evals/release/test_skill_text.py` | `TestCloseText.test_disabled_no_offer` | green |
| project-planning → Autonomy never passes a gate meant for the owner | Autonomous close with an agreed split and an amendment | `evals/git-workflow/test_roadmap_autonomy.py` | `OwnerGates.test_agreed_split_amendment_pending` | green |
| project-planning → Autonomy never passes a gate meant for the owner | Autonomous close with an unagreed listing | `evals/git-workflow/test_roadmap_autonomy.py` | `OwnerGates.test_unagreed_listing_promoted_no_split_line` | green |
| project-planning → Autonomy never passes a gate meant for the owner | Autonomous close with an unverified user criterion | `evals/git-workflow/test_roadmap_autonomy.py` | `OwnerGates.test_user_criterion_never_passed` | green |
| project-planning → Autonomy never passes a gate meant for the owner | Owner agrees in an interactive run | `evals/git-workflow/test_roadmap_autonomy.py` | `OwnerGates.test_owner_agreement_still_acts` | green |
| project-planning → Autonomy never passes a gate meant for the owner | Autonomous close with untagged versions | `evals/git-workflow/test_roadmap_autonomy.py` | `OwnerGates.test_release_not_published` | green |
| project-planning → Autonomy never passes a gate meant for the owner | Autonomous batch close with untagged versions | `evals/release/test_skill_text.py` | `TestCloseText.test_disabled_no_offer` | green |
| releases → Release timing is configurable | Existing release settings | `evals/release/test_release.py` | `TestOptIn.test_enabled_runs` | green |
| releases → Release timing is configurable | Batch change planned and applied | `evals/release/test_skill_text.py` | `TestSchemaText.test_tasks_instruction_requires_the_bump_task` | green |
| releases → Release timing is configurable | Invalid mode | `evals/release/test_batch_release.py` | `TestMode.test_invalid_mode_before_writes` | green |
| releases → A batch is prepared on its own branch | Clean checkout at current main | `evals/release/test_batch_release.py` | `TestPrepare.test_exact_commit` | green |
| releases → A batch is prepared on its own branch | Unusable checkout or target | `evals/release/test_batch_release.py` | `TestPrepare.test_invalid_checkout_and_target` | green |
| releases → A batch is prepared on its own branch | Target is older than a published release | `evals/release/test_batch_release.py` | `TestPrepare.test_version_must_exceed_published` | green |
| releases → A batch is prepared on its own branch | A version file fails preflight | `evals/release/test_batch_release.py` | `TestPrepare.test_version_preflight` | green |
| releases → A batch is prepared on its own branch | A write fails after branch creation | `evals/release/test_batch_release.py` | `TestPrepare.test_failed_commit_leaves_branch` | green |
| releases → A batch is prepared on its own branch | Backend reports a commit on the wrong base | `evals/release/test_batch_release.py` | `TestPrepare.test_wrong_parent_refused`, `TestPrepare.test_backend_commit_with_extra_parent_is_left_but_not_reported_ready` | green |
| releases → A batch is prepared on its own branch | A commit hook edits a version file outside its capture | `evals/release/test_batch_release.py` | `TestPrepare.test_hook_edits_candidate_refused` | green |
| releases → A batch is prepared on its own branch | A hook changes a version file mode or makes the notes a symlink | `evals/release/test_batch_release.py` | `TestPrepare.test_hook_changes_version_mode_refused`, `TestPrepare.test_hook_commits_notes_as_symlink_refused` | green |
| releases → A batch is prepared on its own branch | Git checkout hook fails after creating the branch | `evals/release/test_batch_release.py` | `TestPrepare.test_checkout_hook_failure` | green |
| releases → A batch is prepared on its own branch | jj cannot advance the release bookmark | `evals/release/test_batch_release.py` | `TestBackends.test_jj_advance_failure` | green |
| releases → A batch is prepared on its own branch | GitButler reports a different target or foreign assignment | `evals/release/test_batch_release.py` | `TestBackends.test_gitbutler_checks_target_and_assignment` | green |
| releases → The release skill ships only the prepared batch branch | Prepared batch is ready for review | `evals/release/test_batch_handoff.py` | `TestHandoff.test_release_pr_has_pinned_head`, `TestHandoff.test_jj_handoff_creates_pr_for_exact_bookmark`, `TestHandoff.test_gitbutler_handoff_creates_pr_for_exact_branch` | green |
| releases → The release skill ships only the prepared batch branch | Validation fails or the branch tip changed | `evals/release/test_batch_handoff.py` | `TestHandoff.test_invalid_handoff_stops_before_push`, `TestHandoff.test_fresh_main_version_blocks_handoff` | green |
| releases → The release skill ships only the prepared batch branch | Branch moves after the push reads the expected tip | `evals/release/test_batch_handoff.py` | `TestHandoff.test_push_uses_captured_commit`, `TestHandoff.test_jj_move_after_observing_bookmark_does_not_push_replacement` | green |
| releases → The release skill ships only the prepared batch branch | Release remote changes | `evals/release/test_batch_handoff.py` | `TestHandoff.test_remote_change_refuses`, `TestHandoff.test_concurrent_remote_branch_is_not_advanced` | green |
| releases → The release skill ships only the prepared batch branch | Pull request creation fails | `evals/release/test_batch_handoff.py` | `TestHandoff.test_create_retry_reuses_branch` | green |
| releases → The release skill ships only the prepared batch branch | PR lookup returns a different head or base | `evals/release/test_batch_handoff.py` | `TestHandoff.test_pr_wrong_head_or_base_refused` | green |
| releases → The release skill ships only the prepared batch branch | Release branch will merge locally | `evals/release/test_batch_handoff.py` | `TestHandoff.test_local_finish_reports_manual_handoff` | green |
| releases → A batch collects archives across unpublished versions | Earlier bumps were never tagged | `evals/release/test_batch_release.py` | `TestRange.test_crosses_untagged_versions` | green |
| releases → A batch collects archives across unpublished versions | A previous tag is local only | `evals/release/test_batch_release.py` | `TestRange.test_remote_only_tags_set_boundary` | green |
| releases → A batch collects archives across unpublished versions | First batch with no published release | `evals/release/test_batch_release.py` | `TestRange.test_first_batch` | green |
| releases → A batch collects archives across unpublished versions | An archive lands between preparation and the release merge | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_late_archive_appears_once` | green |
| releases → A batch collects archives across unpublished versions | Prior batch notes do not name a main commit | `evals/release/test_batch_release.py` | `TestRange.test_invalid_boundary`, `TestRange.test_well_formed_boundary_on_second_parent_refuses` | green |
| releases → A batch collects archives across unpublished versions | The prior notes entry is unreadable | `evals/release/test_batch_release.py` | `TestRange.test_unreadable_boundary`; also checks unreadable version history in `TestRange.test_unreadable_primary_history_refused` | green |
| releases → A batch collects archives across unpublished versions | Main history is too shallow to select a range | `evals/release/test_batch_release.py` | `TestRange.test_shallow_history_refused` | green |
| releases → A batch collects archives across unpublished versions | A published tag disagrees with main history | `evals/release/test_batch_release.py` | `TestRange.test_unusable_remote_anchor` | green |
| releases → A batch collects archives across unpublished versions | Lightweight previous release tag without batch notes | `evals/release/test_batch_release.py` | `TestRange.test_lightweight_boundary` | green |
| releases → A batch collects archives across unpublished versions | Lightweight previous release tag with batch notes | `evals/release/test_batch_release.py` | `TestRange.test_lightweight_boundary` | green |
| releases → A batch collects archives across unpublished versions | A higher tag exists only off main | `evals/release/test_batch_release.py` | `TestRange.test_off_main_tag` | green |
| releases → A batch collects archives across unpublished versions | Tag version order differs from history order | `evals/release/test_batch_release.py` | `TestRange.test_highest_main_semver` | green |
| releases → A batch collects archives across unpublished versions | Local tag inventory fails | `evals/release/test_batch_release.py` | `TestRange.test_local_tag_failure` | green |
| releases → A batch collects archives across unpublished versions | An archive is only on a change branch | `evals/release/test_batch_release.py` | `TestRange.test_branch_only_archive` | green |
| releases → A batch collects archives across unpublished versions | A separate planning store supplies the archive | `evals/release/test_batch_release.py` | `TestRange.test_store_range` | green |
| releases → A batch collects archives across unpublished versions | A store archive arrives too late | `evals/release/test_batch_release.py` | `TestRange.test_late_store_archive_excluded` | green |
| releases → Batch publication uses committed release notes | A release branch reaches main | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_merged_candidate` | green |
| releases → Batch publication uses committed release notes | Release PR has not merged | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_unmerged_candidate` | green |
| releases → Batch publication uses committed release notes | Main advanced after preparation | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_late_archive_appears_once` | green |
| releases → Batch publication uses committed release notes | Main carries the batch without a PR | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_direct_local_candidate` | green |
| releases → Batch publication uses committed release notes | Non-GitHub target | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_non_github_remote` | green |
| releases → Batch publication uses committed release notes | No remote is available for publication | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_missing_remote` | green |
| releases → Batch publication uses committed release notes | An old bump has no batch notes | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_missing_notes` | green |
| releases → Batch publication uses committed release notes | Committed versions disagree | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_version_mismatch` | green |
| releases → Batch publication uses committed release notes | The committed notes cannot be used | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_invalid_notes`, `TestPublishBatch.test_bom_before_notes_header_is_rejected` | green |
| releases → Batch publication uses committed release notes | The committed notes contain metadata but no changelog | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_invalid_notes` | green |
| releases → Batch publication uses committed release notes | A local-only tag has different notes | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_annotation_conflict` | green |
| releases → Batch publication uses committed release notes | The local tag ref changes after verification | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_push_uses_verified_tag` | green |
| releases → Batch publication uses committed release notes | A remote-only tag has different notes | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_annotation_conflict` | green |
| releases → Batch publication uses committed release notes | A batch tag points at another commit | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_wrong_tag_target` | green |
| releases → Batch publication uses committed release notes | The notes contain non-ASCII text and blank lines | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_body_byte_exact` | green |
| releases → Batch publication uses committed release notes | A release page is missing for an existing matching tag | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_resume_uses_matching_annotation` | green |
| releases → Batch status reads the committed candidate | Notes changed in the working tree | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_status_uses_committed_notes` | green |
| releases → Batch status reads the committed candidate | Notes missing on main but present on another branch | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_missing_notes` | green |
| releases → Batch preparation requires a batch-capable installation | The matching binary predates batch preparation | `evals/release/test_batch_release.py`, `evals/release/test_skill_text.py` | `TestPrepare.test_same_stamp_source_install_enables_prepare`, `TestBatchSkill.test_explicit_release_stops_without_prepare` | green |
| releases → Releases are opt-in | Enabled project | `evals/release/test_release.py` | `TestOptIn.test_enabled_runs` | green |
| releases → Releases are opt-in | Missing release block | `evals/release/test_release.py` | `TestOptIn.test_missing_block_refuses` | green |
| releases → Bump writes one commit across the version files | Minor bump | `evals/release/test_release.py` | `TestBump.test_minor_bump_rewrites_only_versions` | green |
| releases → Bump writes one commit across the version files | Target not greater | `evals/release/test_release.py` | `TestBump.test_target_not_greater` | green |
| releases → Bump writes one commit across the version files | Interrupted bump is completed | `evals/release/test_release.py` | `TestBump.test_interrupted_bump_completes` | green |
| releases → Bump writes one commit across the version files | Malformed target | `evals/release/test_release.py` | `TestBump.test_malformed_target` | green |
| releases → Bump writes one commit across the version files | Standalone bump in batch mode | `evals/release/test_batch_release.py` | `TestMode.test_batch_refuses_bump` | green |
| releases → Rebase-merged releases are refused | Rebase-merged bump | `evals/release/test_release.py` | `TestReleaseCommit.test_rebase_commit_refused` | green |
| releases → Rebase-merged releases are refused | Rebase merge method configured | `evals/release/test_release.py` | `TestOptIn.test_rebase_method_refused` | green |
| releases → Notes list the changes merged since the previous release | One change in the range | `evals/release/test_release.py` | `TestNotes.test_one_change` | green |
| releases → Notes list the changes merged since the previous release | Several changes in the range | `evals/release/test_release.py` | `TestNotes.test_several_changes_in_order` | green |
| releases → Notes list the changes merged since the previous release | No change in the range | `evals/release/test_release.py` | `TestNotes.test_empty_range` | green |
| releases → Notes list the changes merged since the previous release | Backfill in a clone without the tags | `evals/release/test_release.py` | `TestNotes.test_backfill_boundary_counts_origin_only_tags` | green |
| releases → Notes list the changes merged since the previous release | Backfill with no earlier tag | `evals/release/test_release.py` | `TestNotes.test_backfill_no_tag` | green |
| releases → Notes list the changes merged since the previous release | No change in the range has a section | `evals/release/test_release.py` | `TestNotes.test_no_sections_gives_todays_notes_byte_for_byte` | green |
| releases → Older untagged versions are published first | Older version untagged | `evals/release/test_release.py` | `TestUntagged.test_older_blocks_newer` | green |
| releases → Older untagged versions are published first | Tag push failed earlier | `evals/release/test_release.py` | `TestUntagged.test_local_only_tag_is_not_published` | green |
| releases → Older untagged versions are published first | First release's tag push failed | `evals/release/test_release.py` | `TestUntagged.test_first_release_push_failed` | green |
| releases → Older untagged versions are published first | Backfill below the latest tag | `evals/release/test_release.py` | `TestUntagged.test_backfill_below_latest` | green |
| releases → Older untagged versions are published first | Batch skips unpublished versions | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_unpublished_versions_do_not_block` | green |
| releases → The release summary comes from the bumping change | Bumping change archived with another in the same commit | `evals/release/test_release.py` | `TestSectionedNotes.test_summary_from_bump_task_in_same_commit` | green |
| releases → The release summary comes from the bumping change | No change has a bump task | `evals/release/test_release.py` | `TestSectionedNotes.test_summary_from_last_section_without_bump_task` | green |
| releases → The release summary comes from the bumping change | Bumping change without a valid section | `evals/release/test_release.py` | `TestSectionedNotes.test_summary_from_earlier_when_bumper_has_none` | green |
| releases → The release summary comes from the bumping change | Native bump task wins over a later-sorting archive | `evals/release/test_release.py` | `TestSectionedNotes.test_summary_from_native_bump_task` | green |
| releases → The release summary comes from the bumping change | A batch covers an earlier bump | `evals/release/test_batch_release.py` | `TestRange.test_crosses_untagged_versions` | green |
| releases → The bump task writes the release summary | Bump task in a project with releases | `evals/release/test_skill_text.py` | `TestSchemaText.test_bump_task_rewrites_summary_and_checks_notes` | green |
| releases → The bump task writes the release summary | Batch tasks leave the version alone | `evals/release/test_skill_text.py` | `TestSchemaText.test_tasks_instruction_requires_the_bump_task` | green |
| releases → The bump task writes the release summary | Releases off | `evals/release/test_skill_text.py` | `TestSchemaText.test_tasks_instruction_requires_the_bump_task` | green |
| releases → Release operations run in the project's sw | Publish without Python or bash | `evals/release/test_release_sw.py` | `TestRunsInSw.test_publish_runs_without_python_or_bash` | green |
| releases → Release operations run in the project's sw | Check reads the GitButler backend in process | `evals/release/test_release_sw.py` | `TestSwResolution.test_gitbutler_backend_read_without_pr_pair` | green |
| releases → Release operations run in the project's sw | Status keeps its document | `evals/release/test_release_sw.py` | `TestSwResolution.test_status_matches_preport_document` | green |
| releases → Release operations run in the project's sw | No matching sw | `evals/release/test_release_sw.py` | `TestSwResolution.test_untagged_sw_missing_starts_no_network` | green |
| releases → Store-backed notes use the code-merge proof | Code PR merged in the range | `evals/release/test_release.py` | `TestStoreNotes.test_merged_pr_in_range` | green |
| releases → Store-backed notes use the code-merge proof | PR from another prefix | `evals/release/test_release.py` | `TestStoreNotes.test_other_prefix_is_not_proof` | green |
| releases → Store-backed notes use the code-merge proof | Code still pending | `evals/release/test_release.py` | `TestStoreNotes.test_pending_left_out` | green |
| releases → Store-backed notes use the code-merge proof | PR discovery fails | `evals/release/test_release.py` | `TestStoreNotes.test_discovery_failure_stops` | green |
| releases → Store-backed notes use the code-merge proof | Batch preparation cannot discover merged PRs | `evals/release/test_batch_release.py` | `TestStoreDiscovery.test_store_discovery_failure` | green |
| releases → Store-backed notes use the code-merge proof | Store and code use separate named remotes | `evals/release/test_release.py` | `TestStoreNotes.test_release_notes_resolve_independent_named_remotes` | green |
| releases → Store-backed notes use the code-merge proof | Local-store archive has not reached store main | `evals/release/test_release.py` | `TestStoreNotes.test_release_notes_exclude_archive_only_on_manual_share_branch` | green |
| releases → Ship, local merge and watch check the version against main | Ship of a duplicate version | `evals/release/test_skill_text.py` | `TestShipText.test_ship_checks_version_against_fetched_main_before_push` | green |
| releases → Ship, local merge and watch check the version against main | Main merged a duplicate while the PR waited | `evals/release/test_skill_text.py` | `TestWatchText.test_watch_checks_version_before_ready_and_merge` | green |
| releases → Ship, local merge and watch check the version against main | Local merge of a duplicate version | `evals/release/test_skill_text.py` | `TestFinishText.test_local_merge_checks_version_before_merge` | green |
| releases → Ship, local merge and watch check the version against main | A conflicting manual bump in batch mode | `evals/release/test_batch_release.py` | `TestMode.test_batch_conflict_names_prepare` | green |
| releases → Ship, local merge and watch check the version against main | Releases disabled | `evals/release/test_skill_text.py` | `TestVersionCheckOptIn.test_version_check_only_with_release_enabled` | green |
| releases → Notes open with the release summary and group the items | One change with a section | `evals/release/test_release.py` | `TestSectionedNotes.test_one_change_with_section` | green |
| releases → Notes open with the release summary and group the items | Exact layout of several groups | `evals/release/test_release.py` | `TestSectionedNotes.test_exact_layout_of_several_groups` | green |
| releases → Notes open with the release summary and group the items | Two changes with sections | `evals/release/test_release.py` | `TestSectionedNotes.test_two_changes_items_in_change_order` | green |
| releases → Notes open with the release summary and group the items | A change with a section and an older one without | `evals/release/test_release.py` | `TestSectionedNotes.test_mixed_section_and_why_line` | green |
| releases → Notes open with the release summary and group the items | Many items | `evals/release/test_release.py` | `TestSectionedNotes.test_over_150_items_count_line` | green |
| releases → Notes open with the release summary and group the items | More than 100 changes in the range | `evals/release/test_release.py` | `TestSectionedNotes.test_over_100_changes_keeps_bumping_summary` | green |
| releases → Notes open with the release summary and group the items | A batch has sections and a fallback change | `evals/release/test_batch_release.py` | `TestRange.test_batch_layout` | green |
| releases → Re-runs never move a published tag | Re-run after an interrupted publish | `evals/release/test_release.py` | `TestPublish.test_rerun_creates_only_release` | green |
| releases → Re-runs never move a published tag | Tag only on origin | `evals/release/test_release.py` | `TestPublish.test_origin_only_tag_fetched` | green |
| releases → Re-runs never move a published tag | Tag on another commit | `evals/release/test_release.py` | `TestPublish.test_conflicting_tag_stops` | green |
| releases → Re-runs never move a published tag | Lightweight tag | `evals/release/test_release.py` | `TestPublish.test_lightweight_tag_stops` | green |
| releases → Re-runs never move a published tag | Remote tags unreadable | `evals/release/test_release.py` | `TestPublish.test_ls_remote_failure` | green |
| releases → A bumped version is greater than main's before it merges | Two changes bump to the same version | `evals/release/test_release.py` | `TestCheckMain.test_duplicate_bump_refused` | green |
| releases → A bumped version is greater than main's before it merges | Main moved past the bump | `evals/release/test_release.py` | `TestCheckMain.test_main_ahead_refused` | green |
| releases → A bumped version is greater than main's before it merges | Bump still ahead | `evals/release/test_release.py` | `TestCheckMain.test_bump_ahead_passes` | green |
| releases → A bumped version is greater than main's before it merges | Version file edited without a bump | `evals/release/test_release.py` | `TestCheckMain.test_version_file_edit_without_bump_passes` | green |
| releases → A bumped version is greater than main's before it merges | Bump reverted on the branch | `evals/release/test_release.py` | `TestCheckMain.test_bump_reverted_on_branch_passes` | green |
| releases → A bumped version is greater than main's before it merges | Branch did not bump | `evals/release/test_release.py` | `TestCheckMain.test_no_bump_passes` | green |
| releases → A bumped version is greater than main's before it merges | Main was merged into the branch after the duplicate landed | `evals/release/test_release.py` | `TestCheckMain.test_duplicate_after_main_merged_in_refused` | green |
| releases → A bumped version is greater than main's before it merges | Main has no version yet | `evals/release/test_release.py` | `TestCheckMain.test_main_without_version_passes` | green |
| releases → A bumped version is greater than main's before it merges | A batch change bumped to an existing version | `evals/release/test_batch_release.py` | `TestMode.test_batch_conflict_names_prepare` | green |
| releases → An invalid section falls back to the Why line | Unknown heading in an archived proposal | `evals/release/test_release.py` | `TestSectionedPublish.test_invalid_section_falls_back_with_warning` | green |
| releases → An invalid section falls back to the Why line | Valid sections | `evals/release/test_release.py` | `TestSectionedNotes.test_valid_sections_empty_warnings` | green |
| releases → An invalid section falls back to the Why line | Proposal over the read bound | `evals/release/test_release.py` | `TestSectionedNotes.test_proposal_over_64kb_falls_back_keeps_why` | green |
| releases → An invalid section falls back to the Why line | Publish re-run after the tag exists | `evals/release/test_release.py` | `TestSectionedPublish.test_rerun_after_tag_reports_no_warnings` | green |
| releases → An invalid section falls back to the Why line | A batch contains an invalid or oversized proposal | `evals/release/test_batch_release.py` | `TestRange.test_batch_layout` | green |
| releases → A cut-off tag push or release creation is decided by a read-back | Push cut off after it landed | `evals/release/test_release.py` | `TestBoundedNetwork.test_push_cut_off_after_landing_counts_done` | green |
| releases → A cut-off tag push or release creation is decided by a read-back | Push cut off while another clone's tag won | `evals/release/test_release.py` | `TestBoundedNetwork.test_push_cut_off_other_tag_object_is_tag_mismatch` | green |
| releases → A cut-off tag push or release creation is decided by a read-back | Push cut off with origin's tag on another commit | `evals/release/test_release.py` | `TestBoundedNetwork.test_push_cut_off_other_commit_is_tag_conflict` | green |
| releases → A cut-off tag push or release creation is decided by a read-back | Release creation cut off before it landed | `evals/release/test_release.py` | `TestBoundedNetwork.test_release_create_cut_off_not_found` | green |
| releases → A cut-off tag push or release creation is decided by a read-back | Read-back fails too | `evals/release/test_release.py` | `TestBoundedNetwork.test_push_cut_off_read_back_fails_state_unknown` | green |
| releases → A cut-off tag push or release creation is decided by a read-back | Remote retargeted after the tag push is cut off | `evals/release/test_release.py` | `TestBoundedNetwork.test_publish_readback_does_not_follow_retargeted_remote` | green |
| releases → A cut-off tag push or release creation is decided by a read-back | Batch push lands and the local tag moves before read-back | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_cutoff_uses_verified_tag` | green |
| releases → A release uses the tag on origin | Lost push race | `evals/release/test_release.py` | `TestPublish.test_lost_push_race_stops` | green |
| releases → A release uses the tag on origin | Batch read-back proves the verified tag landed | `evals/release/test_batch_publish.py` | `TestPublishBatch.test_cutoff_uses_verified_tag` | green |

## 1. Record batch release policy

- [x] 1.1 Record ADR 0047 and index it (C6, C7, C10). Compare it with ADRs 0010 and 0015; verify the docs link and policy against the reviewed design.

## 2. Configure batch mode and suppress per-change releases

- [x] 2.1 Confirm the mode, version-conflict and workflow tests fail on the current implementation. Add the setting, leave per-change as default, suppress batch bumps and automatic offers, and preserve the existing proof checks (C1). Verify the CLI, skills and schema with their mapped tests.
- [x] 2.2 Set this checkout to batch mode. Update the settings template, README and contributing release policy. Validate settings and schema; confirm configured version files still agree and do not change. The owner skipped the bump for this change.

## 3. Prepare a batch from captured main

- [x] 3.1 Confirm the prepare and range tests fail. Implement captured main and prior tag selection, bounded archive and store reads, and rendering with the recorded main boundary (C3, C5, C11, C14). Verify the mapped archive, store and notes tests.
- [x] 3.2 Implement preflight, backend branch and commit, and exact candidate verification (C2, C8). Run the mapped branch and candidate tests. The late-archive test also verifies publication in group 4.

## 4. Publish from committed notes

- [x] 4.1 Confirm the batch status and publication tests fail. Select the first version commit on main, validate the version files and committed notes, and use the verified tag and annotation through push, read-back and release creation (C4, C9, C15). Run the mapped publication, status and per-change regression tests, including the sequential late-archive case.

## 5. Open an explicit release PR

- [x] 5.1 Confirm the handoff tests fail. Implement a pinned release-branch push and PR handoff, retry from the same evidence, and give the source installation instructions when the installed CLI lacks prepare (C12, C13). Verify the mapped handoff and skill tests. Preparation and handoff do not merge or publish.

## Workflow follow-up

- Ship and watch the change PR. Archive on its PR branch when reviewed and green; do not merge, bump, tag or publish this change.
