# Tasks

## Test map

No spec delta. These regression tests cover the build-tool fix in #238.

| Behavior | Test file | Test name | State |
|---|---|---|---|
| Do not rewrite matching LF or CRLF output | `cli/test/review/references_test.dart` | `matching LF output stays untouched`; `matching CRLF output stays untouched` | red |
| Replace stale output without changing the prior file; create missing output | `cli/test/review/references_test.dart` | `changed output replaces the old file`; `missing output is generated` | red / existing |
| Concurrent starts publish complete output and clean up | `cli/test/review/references_test.dart` | `concurrent generators publish complete output` | red |
| Recover from a transient Windows sharing refusal on the first read | `cli/test/review/references_test.dart` | `Windows retries a refused output comparison` | red |

## 1. Fix reference generation

- [ ] 1.1 Add direct generator regression tests and run `mise exec -- dart test test/review/references_test.dart` from `cli/` to see the in-place write fail.
- [ ] 1.2 Implement conditional atomic generation and the Windows retry. Carry C1 and C2 into the `writeReferences` doc comment. Run the same Dart test and `mise exec -- dart analyze --fatal-infos tool/references.dart test/review/references_test.dart` from `cli/`.

## Workflow follow-up

- Confirm the Windows CLI CI job runs the direct generator tests before archiving the PR branch.
