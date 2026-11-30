# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| Each published release carries checked binaries | Release published | `evals/cli/test_attach_release.py`; `evals/cli/test_verify_artifact.py` | `test_unsealed_release_gets_five_binaries_then_sums`; `test_matching_checksum_and_version_pass` | green |
| Each published release carries checked binaries | One target fails its check | `evals/cli/test_workflows.py`; `evals/cli/test_verify_artifact.py` | `test_attach_needs_every_verify_job`; `test_checksum_mismatch_fails_without_running` | green |
| Each published release carries checked binaries | Tag's VERSION differs from the tag | `evals/cli/test_attach_release.py` | `test_tag_version_mismatch_attaches_nothing` | green |
| Each published release carries checked binaries | Interface mismatch at the tag | `evals/cli/test_verify_artifact.py` | `test_interface_mismatch_fails_naming_both` | green |
| Each published release carries checked binaries | Tag moves or disappears after resolution | `evals/cli/test_workflows.py` | `test_attach_rejects_moved_or_deleted_tag` | green |
| Each published release carries checked binaries | Publication event and live tag disagree | `evals/cli/test_workflows.py` | `test_resolve_refuses_tag_moved_since_publication` | green |
| Each published release carries checked binaries | Run is retried | `evals/cli/test_workflows.py` | `test_attach_rejects_moved_or_deleted_tag`; `test_retry_cannot_select_stale_artifact` | green |
| Each published release carries checked binaries | Full rerun rebuilds the same source differently | `evals/cli/test_workflows.py` | `test_retry_cannot_select_stale_artifact` | green |
| Each published release carries checked binaries | Manual run targets a release made with an older helper | `evals/cli/test_attach_release.py` | `test_workflow_uses_current_helper_for_old_tag` | green |
| SHA256SUMS is uploaded last and seals the release | Re-run after a failed upload | `evals/cli/test_attach_release.py` | `test_partial_unsealed_release_is_replaced_then_sealed` | green |
| SHA256SUMS is uploaded last and seals the release | Overlapping runs for one tag | `evals/cli/test_workflows.py`; `evals/cli/test_attach_release.py` | `test_release_concurrency_queues_per_tag`; `test_sealed_complete_release_changes_nothing` | green |
| SHA256SUMS is uploaded last and seals the release | A binary changed before the seal | `evals/cli/test_attach_release.py` | `test_readback_mismatch_writes_no_seal` | green |
| SHA256SUMS is uploaded last and seals the release | Sealed release run again | `evals/cli/test_attach_release.py` | `test_sealed_complete_release_changes_nothing` | green |
| SHA256SUMS is uploaded last and seals the release | Sealed release missing a binary | `evals/cli/test_attach_release.py` | `test_sealed_release_missing_binary_fails` | green |
| SHA256SUMS is uploaded last and seals the release | Sealed release has a bad manifest | `evals/cli/test_attach_release.py` | `test_sealed_release_refuses_invalid_manifest`; `test_sealed_release_refuses_failed_download` | green |
| SHA256SUMS is uploaded last and seals the release | No release for the tag | `evals/cli/test_attach_release.py` | `test_tag_without_release_fails` | green |
| Release workflow actions are pinned to commits | A workflow uses a mutable external action ref | `evals/cli/test_workflows.py` | `test_release_actions_are_pinned` | green |
| Batch publish verifies an existing GitHub release | Published release matches the approved notes | `evals/release/test_batch_publish.py` | `test_resume_accepts_matching_published_release` | green |
| Batch publish verifies an existing GitHub release | Existing release is a draft | `evals/release/test_batch_publish.py` | `test_resume_refuses_existing_draft` | green |
| Batch publish verifies an existing GitHub release | Existing published release has different notes | `evals/release/test_batch_publish.py` | `test_resume_refuses_different_release_body` | green |
| Batch publish verifies an existing GitHub release | Create conflicts or is cut off | `evals/release/test_batch_publish.py` | `test_create_recovery_checks_existing_release`; `test_cut_off_create_distinguishes_absent_and_unreadable_release` | green |

## 1. Bind release jobs to one source

- [x] 1.1 Add workflow evals for full action SHAs and source-bound retries. Run `python -m unittest evals/cli/test_workflows.py` against the old workflows and confirm that the new checks fail.
- [x] 1.2 Pin all actions to the verified upstream commits. Resolve the tag, check the publication event and live tag, keep SHA-scoped artifacts immutable, and use the workflow revision's helper with the source's `VERSION`. Verify C1 and C2 in the `native-cli` delta and rerun the workflow module.

## 2. Verify an existing batch release

- [x] 2.1 Extend the fake GitHub CLI and add batch publish evals for matching, draft, mismatched, absent and unreadable evidence. Run the changed cases from `evals/release/test_batch_publish.py` against the checkout bootstrap binary and confirm that unsafe successes fail the tests.
- [x] 2.2 Type-check GitHub evidence and validate the draft flag and exact body at all three acceptance points. Verify C4 in the `releases` delta. Build the CLI and rerun the new `test_batch_publish.py` cases and the existing `test_release.py` cases for GitHub status, existing releases and cut-off create.

## 3. Verify an existing checksum seal

- [x] 3.1 Add the sealed release evals for exact names and remote digests, both notice formats, unreadable assets and an older tag using the workflow's helper. Run `python -m unittest evals/cli/test_attach_release.py` before changing the helper and confirm it accepts an invalid seal.
- [x] 3.2 Validate the manifest against the actual published bytes without writing to a sealed release. Verify C3 in the `native-cli` delta. Rerun the attachment module and `python -m unittest evals/cli/test_verify_artifact.py` for the carried version and interface scenarios.

## Workflow follow-up

- Pending with the release operator: pre-ship review of the completed head.
- Pending with the release operator: fenced PR shipment and watch, without merging.
- Pending with the release operator: archive on the PR branch, verification of the archive head, and handoff of the PR URL and head SHA.
