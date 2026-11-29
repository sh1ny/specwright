# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | The staged-gitlink planner test runs the CLI in a child Dart process, which runs real Git. |
| T2 State | No | All added state lives in a test invocation or its temporary directory. |
| T3 Concurrency | Yes | CI logged a test timeout before a late planner result. That order motivated the A2 runner check; the fixture waits for completion before deletion. |
| T4 Boundaries | No | Existing process invocations and planner runner seam; no shared product interface or new IPC. |
| T5 Volume | No | Fixed fixtures and a finite, sequential set of local commands. |
| T6 Risk | No | Only fresh test directories are created or deleted. No user data or credentials. |

TIER: FULL

## Context

The Dart test citations for the original fixtures below refer to the branch base `ed76fc06`.

- The Windows case builds a committed archive with 150 deltas and specifies `windows: false` for POSIX sizing; its jj context intercepts jj reads and runs Git for real (`cli/test/finish/undo_plan_test.dart:3972-4001,4387-4404`). The label describes the line-length model, not its host OS. The test has no real jj checkout or executable to isolate.
- Job [141427364601](https://github.com/sh1ny/specwright/actions/runs/46288776635/job/141427364601) logged the 30-second Dart-test timeout before a late `not_a_repo`. The unconditional teardown deletes the temporary directory, and the planner reports `not_a_repo` when its directory or Git worktree is gone (`cli/test/finish/undo_plan_test.dart:232-252`; `cli/lib/src/finish/undo_plan.dart:639-665`). Its Git calls have no deadline (`cli/lib/src/vcs/tool_runner.dart:14-35`). This explains how teardown can create the follow-on error; the old log does not trace individual child exits.
- Job [141468796895](https://github.com/sh1ny/specwright/actions/runs/46302004774/job/141468796895) failed in `archive` → `commitAll` → quiet `git commit`, before setting `diff.ignoreSubmodules` or staging the gitlink (`cli/test/finish/undo_plan_test.dart:108-118,196-208,2815-2829`). The helper discards stdout and exit code. In a disposable repository, both an empty staged index (exit 1, stdout only) and a rejecting `commit-msg` hook (exit 1, both streams empty) matched the reported stderr. They demonstrate different failure classes, not the exact historical trigger. `makeRepo` already sets local identity and disables signing (`cli/test/finish/undo_plan_test.dart:281-301`); the sibling step suite likewise inherits parent settings and reports only stderr (`cli/test/finish/undo_step_test.dart:7-11,33-49,552-561`).
- The planner builds one jj fileset from touched paths, emits it in one `jj commit` and checks every emitted command line before returning (`cli/lib/src/finish/undo_plan.dart:1892-1924,2102-2105,2324-2335`).
- Both Dart gitlink fixtures stage a newly added gitlink, but neither establishes that the ordinary cached diff hides it (`cli/test/finish/undo_plan_test.dart:2815-2829`; `cli/test/finish/undo_step_test.dart:552-561`). The corresponding Python checks cover updating a tracked gitlink and verify that the ordinary cached diff hides the change (`evals/finish/test_undo_plan.py:1059-1069`; `evals/finish/test_undo_steps.py:150-167`). A disposable Git 2.55.0.windows.4 repository also hid a tracked update and showed it with `--ignore-submodules=none`.
- Applying the fixture isolation under a deliberately invalid parent `GIT_DIR` passed setup, but the planner returned `not_repository` from its state read. The direct command path uses `FinishContext.environment`; the separate state path opens its own `VcsContext` (`cli/lib/src/finish/undo_plan.dart:329-353,490-515`; `cli/lib/src/commands/vcs.dart:59-73`). The Git state probe calls `gitRoot`, which calls `runText` without an environment. `runText` forwards null to `runTool`, which uses the process environment (`cli/lib/src/vcs/probe.dart:61-70,309-311`; `cli/lib/src/vcs/scripts.dart:14-27`; `cli/lib/src/vcs/tool_runner.dart:14-35`). This was a test-only override, not a confirmed production CLI bug.

## Decisions

### D1: Local process configuration and archive precondition

- **Choice:** Give each case a fresh short temporary root, an isolated home and config outside the repositories, and a replacement environment without inherited Git/jj overrides. Set fixture identity, disable Git system config and attributes, and initialize without templates. Share the fixture map across setup and direct planner/step commands, with explicit scenario overlays. D3 covers the separate state read. Keep the Git and jj planner fixture roots separate; the jj fixture still uses real Git history with the existing jj seam. The checked setup runner reports cwd, argv, exit code and both streams. Before commit, require the expected archive paths in the index. Both gitlink cases update a tracked gitlink and verify that only the forced cached diff names `sub`.
- **Rejected:** Disable only hooks, allow empty commits, or treat the commit as retryable. None identifies a no-op archive or prevents other host config and environment from changing the setup.
- **Reversal cost:** Low. **Important:** no. **Chosen by:** agent.

### D2: Wait for the operation, not the timer

- **Choice:** Retain the complete test-body future, including operations started after earlier awaits. The test sees its own errors; teardown waits for settlement. The no-timer regression starts cleanup while a body is blocked, then releases its barrier in `finally` and drains both body and cleanup even if an ordering assertion fails. The body must still be able to run Git after release. Use a generous timeout only as a hang guard. Keep the real POSIX sizing limit with fewer capability paths and assert the `jj commit` refusal, not duration.
- **Rejected:** Raise the guard alone, skip Windows, or substitute a smaller fake command-line limit. An early timeout could still race teardown in the first case; the others remove existing coverage.
- **Reversal cost:** Low. **Important:** no. **Chosen by:** agent.

### D3: Run the staged-gitlink plan in an isolated CLI process

- **Choice:** Start the existing Dart CLI entry point (`cli/bin/sw.dart:1-11`) for the affected planner case with replacement environment, the fixture repo as cwd, and the current SDK and package configuration. Assert exit 1, `staged_changes` and no plan; include exit and both streams in assertion failures. Await the subprocess before teardown. Other in-process planner tests keep the real state probe or their existing state-reader seam; their fixture setup and direct planner calls use the isolated environment.
- **Rejected:** Add a production injection seam or replace the affected case's real Git state read with synthetic state. The former is out of scope and the latter drops integration coverage. Keep the extra process scoped to the affected case.
- **Reversal cost:** Low. **Important:** no product change. **Chosen by:** user.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Test-only; record historical Linux trigger as unknown | Production work or hold for reproduction | Low | Yes | User |
| S2 | Milestone | Standalone maintenance | Attach to M9 | Low | No | User |
| S3 | Releases | No version bump, tag or release | Release this change | Low | Yes | User |
| D1 | Setup | Explicit environments and a staged-archive check | Hook-only workarounds or empty commits | Low | No | Agent |
| D2 | Lifetime | Await settlement and retain the real boundary | Bigger guard alone, Windows skip or fake limit | Low | No | Agent |
| D3 | State probe | Existing CLI in an isolated child for the affected case | Production seam or fake state | Low | No | User |

## Assumptions

- A1: The historical Linux commit trigger is unknown; the CI log lacks the exit code and stdout. No task depends on picking one reproduced trigger.
- A2 (verified): The pinned `test_api` 0.7.15 (`cli/pubspec.lock:348-355`) timeout code in `lib/src/backend/invoker.dart` reports the error and completes the callback counter (lines 329–354). The invoker then enters teardown (lines 438–460) without canceling the body future (lines 304–326). The independent barrier regression ran red against unconditional deletion: its second `git rev-parse` failed with “The directory name is invalid.”

## Carried constraints

- C1: Delete the fixture root only after the complete test body settles, including any commands started after an earlier await. A true hang can need the CI job deadline or an external stop locally. Invariant and deliberate test-runner limitation. Destination: `doc comment: cli/test/finish/undo_fixture.dart UndoFixture.close`.
- C2: The checked setup runner must replace the child environment, not merge it back with the parent's. Planner/step launches stay on their production path and may return errors or raw bytes under the existing seams. Invariant. Destination: `doc comment: cli/test/finish/undo_fixture.dart UndoFixture.git`.
- C3: Create and stage the real spec paths before asserting the `jj commit` refusal. Assert the capability components fit the filesystem byte limit separately. Measure the complete `jj commit` argv using the planner's POSIX accounting: each argument costs its UTF-8 bytes plus its separator, plus one final terminator (`cli/lib/src/finish/undo_plan.dart:1728-1735`). The UTF-8 total must exceed 32,767, while the equivalent character count fits. Invariant. Destination: `doc comment: cli/test/finish/undo_plan_test.dart jjLimitDeltas`.
- C4: After staging and before `git commit`, use NUL-delimited paths to verify each intended archive addition. If a path is missing, name it and leave HEAD unchanged. Invariant. Destination: `doc comment: cli/test/finish/undo_plan_test.dart archive`.
- C5: Commit a tracked `160000` baseline at `sub`, then stage a different object ID for the same path. Create that baseline after any archive `git add -A` so no intervening staging deletes it. The ordinary cached diff must omit it and `--ignore-submodules=none` must name `sub`. Invariant. Destination: `doc comment: cli/test/finish/undo_fixture.dart UndoFixture.stageHiddenGitlink`.
- C6: The staged-gitlink planner exercises the real VCS state probe from an isolated CLI process. The in-process state probe uses the process environment even when direct planner commands get `FinishContext.environment`; the CLI child must use only the fixture environment. Invariant. Destination: `doc comment: cli/test/finish/undo_plan_test.dart gitlinkPlanThroughCli`.

## Diagrams

```mermaid
flowchart LR
  Test[Dart gitlink test] -->|Starts with the fixture environment| CLI[Existing sw CLI]
  CLI -->|Reads repository state and staged paths| Git[Real Git]
```

```mermaid
sequenceDiagram
  participant Harness as Dart test runner
  participant Body as Complete test body
  participant Git as Fixture Git process
  participant Clean as Fixture teardown
  Harness->>Body: Start and retain body future
  Body->>Git: First operation
  opt Hang guard fires before the body settles
    Harness->>Clean: Begin teardown
    Note over Clean: Await the full body
  end
  Git-->>Body: First operation settles
  Body->>Git: Later repository operation
  Git-->>Body: Exit and drain output
  Body-->>Clean: Body settled
  Clean->>Clean: Delete private tree
```

## State and ownership

| State | Writer | Lifetime and invalidation | Authority |
|---|---|---|---|
| Temp root and child environment | One fixture per test | Setup to settled teardown; recreated per case | Fixture directory and environment map |
| Git configuration, worktree and index | The current test's checked Git calls | One fixture; never reused by another case | On-disk repository |
| Body settlement | The fixture wrapper retains the body's future | One test; teardown waits for the complete body | Completion of that future, whether success or error |

## Failure and visibility

Git setup failures report exit code and both streams. A no-op archive fails before commit. Planner and step errors remain outcomes under test. The gitlink case awaits one CLI child and captures both streams. A start exception reports cwd, command and OS error. A wrong exit, invalid JSON or wrong document reports exit code and both streams. If a body never settles, its repository is not deleted; the CI job's 30-minute limit (`.github/workflows/sw-build.yml:21`) or external termination of a local run is the last stop. No retries.

## Resource bounds

The oversized fixture builds 118 capability paths, each with an 83-character BMP suffix (249 bytes) plus the `cNNN` prefix. This bounds fixture disk work. The CLI child uses one fixed local archive, no network or configured hooks, and should print one refusal document. Its captured streams do not need a second cap. Local Git calls are sequential and have no duration or output bound in the real launcher (`cli/lib/src/vcs/tool_runner.dart:14-35`). The fixture retains one settlement future. Increasing the input by 10x or 100x would test performance instead of the argv boundary. No per-command timer.

## Flow and state gaps

Set up teardown ownership as soon as the temporary root exists. Retain the test-body future and keep any per-case permission restoration inside that body's `finally`. On timeout, draining the body precedes deletion even if the body starts more Git calls. Teardown's error handler only observes settlement; it does not replace or consume the body's returned error.

## Mechanism ledger

| Mechanism | Decision and evidence |
|---|---|
| Private config and fixture runner | Build; inherited config can reject a fixture commit, and the old helper loses its explanation. |
| Await body at teardown | Build; Dart emitted a result after marking the Windows case complete. Waiting on a single Git child or planner call leaves later operations exposed. |
| Staged archive precondition | Build; the reproduced empty commit is a distinct setup defect that must fail before commit. |
| Isolated CLI child | Build for the affected staged-gitlink test only; the invalid parent `GIT_DIR` reached its real state probe in-process. |
| Transport hook, production deadline, retries | Do not build; production scope and the real assertions stay unchanged. |

## Risks and trade-offs

Windows command lookup must keep executable search and OS loader variables. The original capability component has 104 characters and 204 UTF-8 bytes; the new one has 87 characters and 253 bytes. The 255-byte component limit is separate from the complete argv budget. Preserve explicit adversarial environment overlays, raw Git responses and the existing jj bookmark seam.

## ADRs

ADR 0014 bounds the network and reviewer paths, not the finish planner's local Git calls. ADR 0043's version-stamp check remains before Git. No new ADR.

## Open Questions

None affecting implementation. Better failure output can identify the Linux trigger if it recurs.
