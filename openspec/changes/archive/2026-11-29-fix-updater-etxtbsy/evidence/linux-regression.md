# Linux regression evidence

Both Linux ARM64 jobs reported `ProcessException: Text file busy` while running an updater fixture's `version --json`: [141193111403](https://github.com/sh1ny/specwright/actions/runs/46213786666/job/141193111403) and [140703408797](https://github.com/sh1ny/specwright/actions/runs/46057487261/job/140703408797). The first job also failed on a production-created `.sw-*.stage/sw` in the `--build` version-mismatch case.

## A2: Writer lifetime

Dart 3.13.7 [opens the copy destination with `O_TRUNC | O_CLOEXEC` and closes it before returning](https://github.com/dart-lang/sdk/blob/3.13.7/runtime/bin/file_linux.cc#L481-L527). The [normal process start forks](https://github.com/dart-lang/sdk/blob/3.13.7/runtime/bin/process_linux.cc#L372-L416) before the child reaches [`execvp`](https://github.com/dart-lang/sdk/blob/3.13.7/runtime/bin/process_linux.cc#L522-L560). An Ubuntu probe opened an executable for writing with close-on-exec and forked a child held by a pipe. With the parent's descriptor closed, a fresh launch raised `ETXTBSY`. Closing the gate and reaping the child allowed the same inode to execute.

On pinned Dart 3.13.7 (`linux_x64`), the new pipe-gated test ran against the original fixture copy. From `cli/`, `mise exec -- dart test test/update/place_test.dart --name 'replacement runs while a writer holds the old fixture' --reporter expanded` exited 1. The initial check returned `Text file busy` as expected; the check after replacing the fixture still failed with `Text file busy` at the success assertion. The holder exited cleanly. Neither check relies on runner speed (Windows CI test rule 9: confirm process and file lifecycles).

## A3: Executable identity

An Ubuntu probe paused a copied shell on stdin, atomically replaced its path with a different executable, and released it to exec `/proc/self/exe`. Its original image ran. The compiled Dart test showed an extra constraint: pinned Dart 3.13.7 reopens the resolved pathname to load its appended snapshot. The pre-amendment run of the two updater modules passed 72 tests and failed the compiled replacement check with `__copy-executable is not an AOT snapshot, it cannot be run with 'dartaotruntime'`. The revised test exercises normal compiled dispatch, then verifies `file_operation_failed`, no attempt to start the replacement, and no changes to the existing placement.

## Green verification

`mise exec -- dart test test/update/place_test.dart test/update/sw_install_test.dart --reporter expanded` passed on Dart 3.13.7: 73 tests on Linux x64; 65 passed and 8 were skipped on Windows x64. The Linux run includes normal compiled dispatch and the owner-approved replacement refusal.
