# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| install-update → Update confines branch files to its validation directory | Safe branch paths can be validated | `cli/test/update/inflight_test.dart` | reads a change that exists only on a local branch from git, not the checkout | green |
| install-update → Update confines branch files to its validation directory | Windows refuses unsafe branch paths | `cli/test/update/inflight_test.dart` | refuses Windows tree names (table-driven) | green |
| install-update → Update confines branch files to its validation directory | Branch paths cannot leave the scratch directory | `cli/test/update/inflight_test.dart` | refuses parent components; refuses a destination outside the scratch directory; refuses dangling destination links | green |

## 1. Contain branch writes

- [x] 1.1 Add path-rejection tests and confirm they fail before the fix. Feed names only, never branch contents, to the old extractor in these tests.
- [x] 1.2 Enforce C1 by preflighting all branch file paths and C2 by documenting why invalid paths refuse the change. Update the install prompt's refusal guidance. Run `mise exec -- dart test test/update/inflight_test.dart` from `cli/` and mark the rejection cases green.

## Workflow follow-up

- Archive and sync the spec on the PR branch after code CI and PR reviews pass. Verify the archive with OpenSpec and leave the PR open.
