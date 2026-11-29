# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | A private copy subprocess joins the installer and the staged binary it checks. |
| T2 State | No | The build path already owns a temporary stage and removes it on exit (`cli/lib/src/update/sw_install.dart:298-302,332-335`). No durable state changes. |
| T3 Concurrency | Yes | A Linux fork can retain a writable descriptor after the original writer closes it. |
| T4 Boundaries | Yes | A private argv and exit-status handoff crosses the new process boundary. |
| T5 Volume | Yes | `--build` does not impose a file size limit before copying (`cli/lib/src/update/sw_install.dart:291-305`). |
| T6 Risk | No | The installer retains the existing check before placement (`cli/lib/src/update/sw_install.dart:306-330`). It does not gain a new source of executable content. |

TIER: FULL

## Context

Existing-behavior citations refer to the reviewed `main` baseline; D7 cites the current branch for the copy child it registers.

See [proposal.md](proposal.md) for the CI failures and scope. `installFakeSw` and `copyFakeSw` copy executables in the Dart test process (`cli/test/update/fake_sw.dart:34-47,53-57`). `sw-install --build` copies the executable through `UpdateFileOps.copy`, chmods it, and then checks it (`cli/lib/src/update/sw_install.dart:303-309`; `cli/lib/src/update/file_ops.dart:69-82`). The check launches `version --json` (`cli/lib/src/update/place.dart:64-84`), and the native launcher uses `Process.start` (`cli/lib/src/process/launch.dart:248-262`).

## Decisions

### D1: Put the Linux executable copy in a child

- **Choice:** For `--build` on Linux, run a private copy operation in the same `sw` executable. The child opens the source read-only, writes with one bounded reusable buffer, flushes, closes both handles and exits. The parent waits for exit before chmod or version check. For updater tests, compile the copy operation into the fake executable and use it through the shared helper. The fixture prepares a fresh file in the destination directory and renames it into place only after the child has exited and the new file is executable.
  Launch `/proc/self/exe` on Linux, not the installed path: a second install can replace the pathname (`cli/lib/src/update/place.dart:217-235`), but the helper must run the parent's executable image. The existing launcher keeps explicit paths as given (`cli/lib/src/process/resolve.dart:54-64`) and already drains capped stdout and stderr (`cli/lib/src/process/launch.dart:166-175,470-505`). Do not add a generic launch path.
  The in-process Dart tests call `runUpdateCommand` directly (`cli/test/update/sw_install_test.dart:142-164` in the reviewed baseline), so they supply a process starter through `UpdateFileOps` that starts the compiled fixture. Preserve the removal/rename overrides. The Linux test `the compiled installer refuses its replacement` compiles a wrapper around `cli/bin/sw.dart`, proves a normal child dispatch succeeds, then pauses a second run before apply and replaces its path. Assert a replacement diagnostic, no replacement process and no placement. The CLI workflow `build / build (linux-arm64)` runs this test (`.github/workflows/sw-build.yml:23-31,63-64`); require that job on the PR.
- **Rejected:** Keep the installer copy in process and isolate only the test suites. A sibling fork in a process that writes the staged file could still keep its descriptor. Flushing and closing in that process, or just renaming the same inode, does not release a descriptor inherited by a fork.
- **Reversal cost:** Low. The child uses private arguments and exit status from the same running `sw` image or does not run (D5).
- **Important:** Yes, new process boundary and narrow amendment to ADR 0039.
- **Chosen by:** user (item 139, e4398).

### D2: Prove execution with a held writer

- **Choice:** On Linux, start a fixture child that opens the old destination for writing, flushes a readiness line to stdout, and waits for stdin EOF. Treat early exit or EOF before readiness as failure. Confirm that the version check on the old inode reports `Text file busy`; reinstall through the shared helper and check the new executable while the holder is still alive. Close stdin and reap the holder in `finally`, including on failed assertions.
  Run `--build` against a real copy child gated by a loopback connection. First wait for the child to hold the staged file without execute permission. Release its write handle and await a second signal while the child is still alive. At both barriers the staged file must still be non-executable and neither notice nor binary may have been placed. Release the child to exit, and then assert successful version checking and placement. If installation returns before a rendezvous, fail immediately. Repeat with a nonzero exit after the staged write and verify `file_operation_failed`, stage removal and an unchanged installed binary and notice. Keep a failed-start case. Both failures use the existing JSON error boundary (`cli/lib/src/commands/update.dart:91-114`).
  The test owns its child handles, listener, accepted socket and the control streams. Bound readiness and teardown as hang guards only. In `finally`, release writable control endpoints, close the listener and socket, and await child exits and the pending install before deleting files. If normal shutdown exceeds a generous guard, kill the child through its process handle and await its exit, then fail the test. The compiled-wrapper regression owns and reaps its subprocess the same way.
- **Rejected:** Repeated copy-and-exec stress runs. Scheduling would decide whether they detect a regression.
- **Reversal cost:** Low.
- **Important:** No. The test covers existing fixture behavior at a real Linux process boundary.
- **Chosen by:** agent.

### D3: Observe version starts and bound diagnostics

- **Choice:** At both production-copy barriers, assert that the existing launcher process-start seam has seen no version invocation. In that test, wrap and delegate the staged binary's actual `Process.start`; after a successful child exit, require the staged `version --json` launch to occur. A failed copy must not start checking. Report no child output on overflow; use a fixed overflow diagnostic instead.
- **Rejected:** Infer no check from unchanged mode or placement alone, or report the launcher's overflow chunk.
- **Reversal cost:** Low.
- **Important:** Yes, owner checkpoint at the design-review cap.
- **Chosen by:** user (item 139, one additional pass limited to these two points).

### D4: Preserve staging error and live-image guarantees

- **Choice:** Convert a pre-start `Unrepresentable` from `launch` to `FileSystemException` with fixed diagnostic text; retain the command's `file_operation_failed` JSON and best-effort stage cleanup. Describe the existing failures if the age sweep removes a live stage. Carry `/proc/self/exe` as an invariant in ADR 0046.
- **Rejected:** Let a launch refusal escape the JSON boundary, or treat an executable pathname as the identity of the running image.
- **Reversal cost:** Low.
- **Important:** Yes, owner checkpoint at the design-review cap.
- **Chosen by:** user (item 139, one additional pass limited to these three points).

### D5: Stop if the running AOT image is unlinked

- **Choice:** Keep `/proc/self/exe` as the sole production copy-child launch target. Check its Linux unlink marker before dispatch and after the child returns; if the original executable is unlinked, report `file_operation_failed` with a replacement diagnostic, clean the stage, and place nothing. Do not start the replacement or fall back to another copy tool.
- **Rejected:** Use an OS copy utility, which would add a runtime dependency, or reopen the installed pathname and risk running a different binary.
- **Reversal cost:** Low.
- **Important:** Yes, changes the result of a concurrent source-build install.
- **Chosen by:** user (item 139, “Fail cleanly, keep the design”).

### D6: Accept the remaining AOT startup window for this change

- **Choice:** Keep the copy child and the fail-closed rule for a detected replacement. On the ambiguous ` (deleted)` suffix, compare device and inode with the running image so a literal filename still works. Record the remaining AOT startup race in ADR 0046 and [#272](https://github.com/sh1ny/specwright/issues/272).
- **Rejected:** Add native OFD locking or a hard-link pin in this change. Dart's Linux lock is process-associated; a true OFD lock would require new native locking code.
- **Reversal cost:** Low.
- **Important:** Yes, owner waiver of pre-ship F1. The owner accepted the narrow window between concurrent installs of the same `sw`; the goal here is to fix the updater's CI `ETXTBSY` failure.
- **Chosen by:** user (item 139, “Ship it, file an issue”).

### D7: Register exactly the Linux copy child in the launch policy

- **Choice:** Extend the two existing self-launch requirements (`openspec/specs/native-cli/spec.md:462-498`) only for `/proc/self/exe __copy-executable SOURCE TARGET` in `UpdateFileOps.copyExecutable`. The existing Linux early return keeps other platforms on the in-process copy. The child receives the source build and then the staged executable's path, not the stage directory (`cli/lib/src/update/file_ops.dart:10-12,161-179`). The caller creates a private stage and passes it as `destDir` (`cli/lib/src/update/sw_install.dart:298-305`). The launch starts no shell, Python or shipped script.
  Classify the existing `launch` as an executable copy helper. Require the enclosing function, its non-Linux copy-and-return before the launch, and its `target` definition from `destDir` and the source basename. Require the literal argv list with the fixed constants and ordered `source, target` operands, and the exact literal definitions of the constants. Reject the proc executable literal in other source files. Test that changing the command, executable, operands or site, removing the platform gate, or redirecting the destination to the source fails even when the launch count is unchanged. Keep the existing allowed launches and every other prohibition.
- **Rejected:** Register the call as an external tool or change the launcher to bypass the scanner. The launch starts `sw` itself, so its permit must name the private command and its only site.
- **Reversal cost:** Low. No production behavior changes; the delta records the already approved child and CI enforces its limits.
- **Important:** Yes, a narrow amendment to the native CLI self-launch policy.
- **Chosen by:** user (item 139, approved the private Linux copy child exception and guard test).

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Shared fixture and production `--build` staging | Fixture only | Low | Yes | user |
| D1 | Copy ownership | Linux-only same-binary subprocess, awaited before chmod and check | In-process write with test isolation | Low | Yes | user |
| D2 | Regression | Gate a held writer with pipe events and run the real check | Stress retries | Low | No | agent |
| D3 | Check observation and output | Observe real version starts; fixed overflow error and 4 KiB diagnostic cap | Infer order or report overflow bytes | Low | Yes | user |
| D4 | Failure contract and image identity | Bounded launch refusal, existing sweep errors, live-image invariant in ADR 0046 | Uncaught launch refusal or pathname identity | Low | Yes | user |
| D5 | AOT pathname replacement | Retain the same-image target, stop on an unlinked running image | Start the replacement or use an OS copy tool | Low | Yes | user |
| D6 | Residual AOT window | Keep copy isolation; document and track the waived startup race | OFD locking or a hard-link pin in this change | Low | Yes | user |
| D7 | Launch policy | Permit exactly the Linux copy child at its existing updater site | Generic tool permit or scanner bypass | Low | Yes | user |

## Assumptions

- **A1:** The precise overlapping fork in the historical CI jobs is unknown. CI logs show the kernel error and the failed executable paths, not descriptor ownership. Depends on it: none; the pipe-gated repro demonstrates the failure mechanism independently.
- **A2:** The pinned Linux copy truncates the same destination inode, closes its writable descriptor, and can still leave it in a peer fork. The runtime is pinned at `mise.toml:1-6`, but its native implementation is outside the repository. Before implementing D1 or D2, verify the [pinned copy source](https://github.com/dart-lang/sdk/blob/3.13.7/runtime/bin/file_linux.cc#L468-L527) and [pinned fork and exec source](https://github.com/dart-lang/sdk/blob/3.13.7/runtime/bin/process_linux.cc#L372-L416), and record the pipe-gated kernel result and the red fixture regression under the pinned Linux SDK.
- **A3:** A Linux shell can exec `/proc/self/exe` after its original image is unlinked. The pinned compiled Dart binary cannot reliably start that way: its AOT runtime [reopens the resolved pathname for an appended snapshot](https://github.com/dart-lang/sdk/blob/3.13.7/runtime/bin/main_impl.cc#L1189-L1204). The compiled replacement test disproved the original startup assumption. See [the Linux evidence](evidence/linux-regression.md) and D5.

## Carried constraints

- **C1:** A Linux executable staging writer belongs only to its dedicated copy child. The installer waits for its exit before chmod and version check; parent close, close-on-exec, and rename of an inode with an inherited writer are insufficient. Kind: invariant. Destination: ADR 0046.
- **C2:** A Linux fixture copy must create a fresh inode, wait for its copy child to exit, then rename the runnable file onto the requested path. Rewriting the old inode leaves any old writer attached to the returned file. Kind: invariant. Destination: doc comment: cli/test/update/fake_sw.dart copyFakeSw.
- **C3:** Linux production copy launches through `/proc/self/exe`, never directly by the installed pathname. A detected unlink fails before placement. Dart can separately reopen the pathname during snapshot startup; the owner accepted that residual window. Kind: deliberate gap. Destination: ADR 0046.
- **C4:** Only Linux source-build executable staging may use the `/proc/self/exe __copy-executable SOURCE TARGET` self-launch. The target is the staged executable, not the source build. Kind: invariant. Destination: `openspec/specs/native-cli/spec.md` → A launch-site allowlist guards process starts.

## Diagrams

```mermaid
flowchart LR
  U[Installer] --> W[Private copy child]
  W --> S[Private stage]
  U --> V[Staged sw version check]
  V --> S
  U --> P[Notice and binary placement]
```

```mermaid
sequenceDiagram
  participant P as Installer
  participant W as Copy child
  participant K as Kernel
  P->>W: Start child
  W->>K: Open, write, flush, close
  W-->>P: Exit status
  P->>K: Set execute bits
  P->>K: Start staged version check
```

```mermaid
flowchart LR
  A[Same executable path] --> B[Private copy mode]
  C[Source and destination arguments] --> B
  B --> D[Exit status and error text]
  D --> E[Parent file operation result]
```

## State & Ownership

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Stage directory | Installer | Source-build attempt | Existing stage cleanup and stale sweep | Installer's private directory |
| Writable staged file | Copy child | Child lifetime | Failed copy is not checked or placed | Open descriptor in child |
| Test fixture config | Test process | Test case | Existing temporary-directory cleanup | `fake_sw.txt` beside the published fixture |
| Test subprocesses and control endpoints | Test case | A readiness/teardown window | Close gates and sockets and reap each child before directory cleanup, including on errors | The test's process handles and socket streams |

## Failure & Visibility

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Copy child | Pre-start `Unrepresentable`, failed start, copy, flush or exit | Translate the thrown refusal at the Linux copy call (`cli/lib/src/process/launch.dart:91-117,198-200`) with fixed text within the 4 KiB bound. All copy failures use `file_operation_failed` and best-effort stage cleanup (`cli/lib/src/commands/update.dart:102-114`; `cli/lib/src/update/sw_install.dart:333-335`). The generic launcher keeps its refusal behavior. | No retry in the command | Caller |
| Running Linux installer | Its executable pathname is replaced and the old image is unlinked | A detected unlink returns `file_operation_failed`, cleans the private stage and stops before the staged version check or placement. The parent never directly starts the replacement executable. Dart AOT startup can still load a replacement snapshot if another install replaces the pathname in its startup window (D6). | Caller can invoke the current `sw` explicitly | Caller |
| Installer | Interrupted, or a concurrent install removes an old stage | The one-hour sweep is age-based and best effort, not a liveness check (`cli/lib/src/update/sw_install.dart:26,358-383`). The child writes only the private stage. A missing stage during the subsequent notice copy gives `file_operation_failed`; a missing executable at entry or a launch failure during the version check gives `sw_check_failed` (`cli/lib/src/update/place.dart:72-90`; `cli/lib/src/update/sw_install.dart:305-313`). After a successful check, a missing executable or notice during the two staged hash reads gives `file_operation_failed` before placement (`cli/lib/src/update/sw_install.dart:315-327`). | A new attempt has its own stage | Caller on failure or interruption |
| Version check | Bad executable or wrong version/interface | Existing check and cleanup, no change to installed binary | No retry in the command | Caller |

## Resource Bounds

| Resource | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Copy buffer | One fixed-size reusable byte buffer | Write the slice already read before reading again | No new deadline for source-build file copies | Same memory, linear I/O |
| Copy process | One child per Linux build install or fixture copy | Wait for exit; no retries | No new deadline | No additional children for larger files |
| Child output | The existing launcher uses a 4 KiB per-stream overflow threshold; it can return the chunk that crosses it (`cli/lib/src/process/launch.dart:397-414,446-455`) | The copy caller discards stdout and reports a fixed message on overflow or pipe error. It decodes and reports stderr only when it fits in 4 KiB as valid UTF-8, including a start-failure diagnostic; otherwise use fixed text | No new launch deadline | Same threshold and reporting cap |
| Test readiness and cleanup | One generous guard for each wait phase, never a correctness threshold | Fail on timeout; close all test endpoints, kill a child that does not exit, and await its exit | Test only | No polling or sleeps |

## Flow & State Gaps

The copy operation remains one counted `cp` before its first write (`cli/lib/src/update/file_ops.dart:12-26,69-82,125-136`). A failed child does not reach chmod, version check or placement. Windows and macOS keep their current copy path; tagged downloads, test-only placement hooks, and the general launcher are unchanged. The fixture's Linux replacement uses a fresh inode so a writer on an earlier copy cannot block the new executable.

## Mechanism Ledger

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Private copy subprocess | Yes | A fork elsewhere in the parent cannot inherit a descriptor opened only in the child | A runtime guarantee that no peer fork can hold the writer after close |
| Existing capped launch | Yes | Drain both streams concurrently; convert start, exit, overflow and pipe errors into file-operation failures. Do not retain or report an overflow chunk; forward at most 4 KiB of valid UTF-8 diagnostics | None. Child arguments and exit status are the private contract |
| Linux-only fixture publication by rename | Yes | Replacing the destination does not reopen the inode the test holder still has | Fixture helpers no longer support replacing an existing path |
| Generic launcher change, sleeps or retries | No | All would broaden scope or leave kernel-dependent scheduling in the test | None for this fix |

## Risks / Trade-offs

One extra process per Linux source build or fake executable copy. The normal version check remains separate and unchanged. The regression uses readiness, EOF and process exit; no time-based correctness assertion.

## ADRs

- **In force, constraining this change:** 0027 (one Dart binary), 0034 (no shell), 0039 (installation in `sw`).
- **To record during apply:** ADR 0046, amending ADR 0039 only for Linux source-build executable copies.
