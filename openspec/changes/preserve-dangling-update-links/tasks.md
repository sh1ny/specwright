# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| Swap preserves dangling symlinks for rollback | Swap replaces a dangling symlink | `evals/update/test_update.py` | `TestRecover.test_swap_and_rollback_preserve_dangling_links` | red |
| Swap preserves dangling symlinks for rollback | Rollback restores a dangling symlink | `evals/update/test_update.py` | `TestRecover.test_swap_and_rollback_preserve_dangling_links` | red |
| Swap preserves dangling symlinks for rollback | Rollback restores a dangling symlink before the replacement arrives | `evals/update/test_update.py` | `TestRecover.test_swap_and_rollback_preserve_dangling_links` | red |

## 1. Preserve dangling links

- [ ] 1.1 Add relative skill and agent symlink cases to `test_swap_and_rollback_preserve_dangling_links`. Run `python -m unittest evals/update/test_update.py` and confirm the regression fails with the original updater.
- [ ] 1.2 Classify managed replacement paths without following symlinks in plan and swap. Run `python -m unittest evals/update/test_update.py` with the rebuilt updater and verify the link cases and the existing `TestStage.test_update_completes` pass.
- [ ] 1.3 Carry C1 to the `install-update` delta and verify it with `openspec validate preserve-dangling-update-links --strict`. Check the proposal's release notes with `sw release notes --proposal` and leave version files unchanged.

## Workflow follow-up

- Archive on the PR branch after checks and reviews pass. The archive syncs the delta to the main `install-update` spec.
- Handle the separate managed-destination policy in #295.
