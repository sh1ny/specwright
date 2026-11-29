# Tasks

## Test map

Source-build regressions, including the amended `install-update` scenario.

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| install-update → A main install builds sw from the clone | Linux fixture replaces an inode that still has a writer | `cli/test/update/place_test.dart` | `replacement runs while a writer holds the old fixture` | green |
| install-update → A main install builds sw from the clone | Copy child closes its writer, then exits | `cli/test/update/sw_install_test.dart` | `waits for a successful copy child exit before checking` | green |
| install-update → A main install builds sw from the clone | Copy fails before placement | `cli/test/update/sw_install_test.dart` | `a failed copy child leaves the installation unchanged` | green |
| install-update → Linux source-build staging refuses a replaced installer | An install replaces the running sw before its copy child starts | `cli/test/update/sw_install_test.dart` | `the compiled installer refuses its replacement` | green |

## 1. Document executable copy ownership

- [x] 1.1 Record C1 and C3 in ADR 0046 and index the amendment in `openspec/architecture.md`; verify with OpenSpec validation.

## 2. Fix Linux executable staging

- [x] 2.1 [evidence] Verify A2 and A3 against the pinned SDK and Linux pipe-gated probes; add the fixture regression and record its red run → evidence/linux-regression.md.
- [x] 2.2 Add installer regressions for the two copy barriers, start and exit failures, capped diagnostics, and the compiled entry point after pathname replacement; run the updater test modules.
- [x] 2.3 Implement the private production copy child and carry C2 in the shared fixture helper; run both updater test modules green with pinned Dart on Linux.

## 3. Prepare the patch release

- [x] 3.1 Run `<sw> release bump --to 0.41.1`; verify with `<sw> release check` and `<sw> release notes --proposal openspec/changes/fix-updater-etxtbsy/proposal.md`.

## Workflow follow-up

- Pass pre-ship review and open the PR. Require the Linux ARM64 CLI build and both requested reviewers before archiving on the PR branch. Watch the archive head; the owner merges.
