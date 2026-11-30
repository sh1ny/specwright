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
| Each published release carries checked binaries | Run is retried | `evals/cli/test_workflows.py` | `test_manual_dispatch_checks_expected_commit`; `test_retry_cannot_select_stale_artifact`; `test_attach_rejects_moved_or_deleted_tag` | green |
| Each published release carries checked binaries | Full rerun rebuilds the same source differently | `evals/cli/test_workflows.py` | `test_retry_cannot_select_stale_artifact` | green |
| Each published release carries checked binaries | Manual run targets a release made with an older helper | `evals/cli/test_attach_release.py` | `test_workflow_uses_current_helper_for_old_tag` | green |
| Manual release dispatch verifies the expected commit | Manual dispatch supplies the correct commit | `evals/cli/test_workflows.py` | `test_manual_dispatch_checks_expected_commit` | green |
| Manual release dispatch verifies the expected commit | Manual dispatch supplies no usable commit | `evals/cli/test_workflows.py` | `test_manual_dispatch_requires_expected_commit_input`; `test_manual_dispatch_checks_expected_commit` | green |
| Manual release dispatch verifies the expected commit | Manual dispatch supplies a different commit | `evals/cli/test_workflows.py` | `test_manual_dispatch_checks_expected_commit` | green |
| Manual release dispatch verifies the expected commit | Automatic publication remains pinned to the event commit | `evals/cli/test_workflows.py` | `test_resolve_refuses_tag_moved_since_publication` | green |

## 1. Verify the expected release commit

- [x] 1.1 Extend the workflow evals and run `python -m unittest evals/cli/test_workflows.py` against the old workflow to show that it accepts wrong or invalid manual input.
- [x] 1.2 Require the full SHA and reject a mismatch in the resolver. Document a new manual run in CONTRIBUTING. Record C1 in the `native-cli` delta. Verify with the workflow module, the carried attachment and artifact modules, and strict OpenSpec validation.
