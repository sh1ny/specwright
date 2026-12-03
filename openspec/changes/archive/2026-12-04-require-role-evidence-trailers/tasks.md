# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| `preship-review`: Custom archive evidence does not relax the gate | Custom subject on an archive-only commit | `evals/review-routes/test_review_run.py` | `test_gate_accepts_archive_trailer` | green |
| `preship-review`: Custom archive evidence does not relax the gate | Legacy archive with identity attribution | `evals/review-routes/test_review_run.py` | `test_gate_accepts_legacy_archive_with_identity_trailer` | green |
| `preship-review`: Custom archive evidence does not relax the gate | Marked commit lacks archive evidence | `evals/review-routes/test_review_run.py` | `test_archive_only_rejects_missing_archive_trailer` | green |
| `preship-review`: Custom archive evidence does not relax the gate | Code change in the archive commit | `evals/review-routes/test_review_run.py` | `test_archive_trailer_does_not_bypass_path_checks`, `test_gate_archive_commit_touching_other_files_is_missing` | green |
| `preship-review`: Custom archive evidence does not relax the gate | Trailer names a different change | `evals/review-routes/test_review_run.py` | `test_wrong_archive_trailer_overrides_legacy_subject` | green |
| `releases`: Store-backed notes use the code-merge proof | Code PR merged in the range | `evals/release/test_release.py` | `test_merged_pr_in_range` | green |
| `releases`: Store-backed notes use the code-merge proof | Batch with no supported PR interface | `evals/release/test_batch_release.py` | `test_non_github_pr_mode_prepares_store_notes_for_manual_merge` | green |
| `releases`: Store-backed notes use the code-merge proof | Legacy local merge with identity attribution | `evals/release/test_release.py` | `test_local_mode_uses_legacy_merge_subject_with_identity_trailer` | green |
| `releases`: Store-backed notes use the code-merge proof | First-parent merge with role evidence | `evals/release/test_release.py` | `test_local_merge_marker_outlives_subject_setting` | green |
| `releases`: Store-backed notes use the code-merge proof | Marked commit lacks merge evidence | `evals/release/test_release.py`, `evals/release/test_batch_release.py` | `test_local_mode_leaves_out_merge_without_role_trailer`, `test_non_github_pr_mode_prepares_store_notes_for_manual_merge` | green |
| `releases`: Store-backed notes use the code-merge proof | Merge marker on a commit with one parent | `evals/release/test_release.py` | `test_local_merge_marker_outlives_subject_setting` | green |
| `releases`: Store-backed notes use the code-merge proof | PR from another prefix | `evals/release/test_release.py` | `test_other_prefix_is_not_proof` | green |
| `releases`: Store-backed notes use the code-merge proof | Prefix changed after the code PR merged | `evals/release/test_release.py` | `test_recorded_branch_counts_after_prefix_changes` | green |
| `releases`: Store-backed notes use the code-merge proof | Code still pending | `evals/release/test_release.py` | `test_pending_left_out` | green |
| `releases`: Store-backed notes use the code-merge proof | PR discovery fails | `evals/release/test_release.py` | `test_discovery_failure_stops` | green |
| `releases`: Store-backed notes use the code-merge proof | Batch preparation cannot discover merged PRs | `evals/release/test_batch_release.py` | `test_store_discovery_failure` | green |
| `releases`: Store-backed notes use the code-merge proof | Store and code use separate named remotes | `evals/release/test_release.py` | `test_release_notes_resolve_independent_named_remotes` | green |
| `releases`: Store-backed notes use the code-merge proof | Local-store archive has not reached store main | `evals/release/test_release.py`, `evals/release/test_batch_release.py` | `test_release_notes_exclude_archive_only_on_manual_share_branch`, `test_late_store_archive_excluded` | green |

## 1. Require role trailers

- [x] 1.1 Add review and release regressions for missing role trailers and for legacy subjects with identity attribution. Run the new cases against the base binary and see the marked cases fail while the identity-only cases pass.
- [x] 1.2 Enforce C1 and C2 in `sw review` and `sw release` and document the rule in the README. Check that the mapped review and release cases pass against the fixed binary.

## Workflow follow-up

- Pass Claude pre-ship review, ship the PR without merging, and wait for checks and reviewer feedback before archiving on the PR branch.
