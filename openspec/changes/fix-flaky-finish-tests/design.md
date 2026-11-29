# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The existing test driver, planner/step and Git relationships stay the same. A shared fixture helper owns only test bookkeeping. |
| T2 State | No | All added state lives in a test invocation or its temporary directory. |
| T3 Concurrency | Yes | A Dart test timeout can begin teardown while an awaited planner call is still running. Teardown must await the in-flight call. |
| T4 Boundaries | No | Existing process invocations and planner runner seam; no shared product interface or new IPC. |
| T5 Volume | No | Fixed fixtures and a finite, sequential set of local commands. |
| T6 Risk | No | Only fresh test directories are created or deleted. No user data or credentials. |

TIER: FULL

## Context

- The Windows case builds a committed archive with 150 deltas and specifies `windows: false` for POSIX sizing; its jj context intercepts jj reads and runs Git for real (`cli/test/finish/undo_plan_test.dart:3972-4001,4387-4404`). The label describes the line-length model, not its host OS. The test has no real jj checkout or executable to isolate.
- Job [141427364601](https://github.com/sh1ny/specwright/actions/runs/46288776635/job/141427364601) logged the 30-second Dart-test timeout before a late `not_a_repo`. The unconditional teardown deletes the temporary directory, and the planner reports `not_a_repo` when its directory or Git worktree is gone (`cli/test/finish/undo_plan_test.dart:232-252`; `cli/lib/src/finish/undo_plan.dart:639-665`). Its Git calls have no deadline (`cli/lib/src/vcs/tool_runner.dart:14-35`). This explains how teardown can create the follow-on error; the old log does not trace individual child exits.
- Job [141468796895](https://github.com/sh1ny/specwright/actions/runs/46302004774/job/141468796895) failed in `archive` → `commitAll` → quiet `git commit`, before setting `diff.ignoreSubmodules` or staging the gitlink (`cli/test/finish/undo_plan_test.dart:108-118,196-208,2815-2829`). The helper discards stdout and exit code. In a disposable repository, both an empty staged index (exit 1, stdout only) and a rejecting `commit-msg` hook (exit 1, both streams empty) matched the reported stderr. They demonstrate different failure classes, not the exact historical trigger. `makeRepo` already sets local identity and disables signing (`cli/test/finish/undo_plan_test.dart:281-301`); the sibling step suite likewise inherits parent settings and reports only stderr (`cli/test/finish/undo_step_test.dart:7-11,33-49,552-561`).
- The planner builds one jj fileset from touched paths, emits it in one `jj commit` and checks every emitted command line before returning (`cli/lib/src/finish/undo_plan.dart:1892-1924,2102-2105,2324-2335`).
- Both Dart gitlink fixtures stage a newly added gitlink, but neither establishes that the ordinary cached diff hides it (`cli/test/finish/undo_plan_test.dart:2815-2829`; `cli/test/finish/undo_step_test.dart:552-561`). The corresponding Python checks cover updating a tracked gitlink and verify that the ordinary cached diff hides the change (`evals/finish/test_undo_plan.py:1059-1069`; `evals/finish/test_undo_steps.py:150-167`). A disposable Git 2.55.0.windows.4 repository also hid a tracked update and showed it with `--ignore-submodules=none`.

## Decisions

### D1: Local process configuration and archive precondition

- **Choice:** Give each case a fresh short temporary root, an isolated home/config directory outside the repositories, and a replacement child environment stripped of inherited Git/jj overrides. Set local identity, disable Git system config and attributes, and initialize with no Git templates. Use the same map for the planner and step, with only explicit scenario overlays. Keep the Git and jj planner fixtures in their own repository roots; the jj planner fixture remains real Git history plus the existing jj seam. Route setup Git calls through one checked runner that logs cwd, argv, exit code, stdout and stderr. Require the expected archive paths in the index before committing. In both gitlink cases, update a tracked gitlink and check that the configured cached diff hides it while a cached diff with `--ignore-submodules=none` finds it, before checking the planner or step's refusal.
- **Rejected:** Disable only hooks, allow empty commits, or treat the commit as retryable. None identifies a no-op archive or prevents other host config and environment from changing the setup.
- **Reversal cost:** Low. **Important:** no. **Chosen by:** agent.

### D2: Wait for the operation, not the timer

- **Choice:** Register the complete test-body future with its fixture, not each planner/step call individually. This keeps the root alive if the body starts another Git command or plan after an earlier await. The body still reports its own errors; teardown waits for settlement. Prove the ordering with a blocked body that resumes and uses real Git after cleanup has begun, with no sleeps. An outer timeout measured in minutes only identifies hangs. Keep the real 32,766-byte POSIX test with fewer paths by using three-byte BMP characters. Keep each component within the usual 255-byte filename limit; prove the complete jj commit command is above the byte limit but below it by character count. Assert the `jj commit` refusal rather than duration.
- **Rejected:** Raise the guard alone, skip Windows, or substitute a smaller fake command-line limit. An early timeout could still race teardown in the first case; the others remove existing coverage.
- **Reversal cost:** Low. **Important:** no. **Chosen by:** agent.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Test-only; record historical Linux trigger as unknown | Production work or hold for reproduction | Low | Yes | User |
| S2 | Milestone | Standalone maintenance | Attach to M9 | Low | No | User |
| S3 | Releases | No version bump, tag or release | Release this change | Low | Yes | User |
| D1 | Setup | Explicit environments and a staged-archive check | Hook-only workarounds or empty commits | Low | No | Agent |
| D2 | Lifetime | Await settlement and retain the real boundary | Bigger guard alone, Windows skip or fake limit | Low | No | Agent |

## Assumptions

- A1: The historical Linux commit trigger is unknown; the CI log lacks the exit code and stdout. No task depends on picking one reproduced trigger.
- A2: Dart's timeout can start teardown without canceling continuations of the timed-out body. Verify the pinned Dart test runner's timeout and teardown code before changing fixture lifetime; the planned barrier regression will separately verify the fixture's ordering without using a timer. D2 depends on this.

## Carried constraints

- C1: A timed-out body's async continuation can still start another operation. Keep the root until the complete body settles; a true hang can need the CI job deadline or an external stop locally. Invariant and deliberate test-runner limitation. Destination: `doc comment: cli/test/finish/undo_fixture.dart UndoFixture.close`.
- C2: The checked setup runner must replace the child environment, not merge it back with the parent's. Planner/step launches stay on their production path and may return errors or raw bytes under the existing seams. Invariant. Destination: `doc comment: cli/test/finish/undo_fixture.dart UndoFixture.git`.
- C3: The jj fixture measures the complete `jj commit` argv under the planner's POSIX accounting: sum each argument's UTF-8 bytes plus its separator, and add the final terminator (`cli/lib/src/finish/undo_plan.dart:1728-1735`). The sum must exceed 32,767, the equivalent character count must fit, and every component must fit the filesystem. Invariant. Destination: `doc comment: cli/test/finish/undo_plan_test.dart jjLimitDeltas`.
- C4: Require the intended archive additions in the index after staging and before `git commit`, rather than letting a no-op archive reach the commit. Invariant. Destination: `doc comment: cli/test/finish/undo_plan_test.dart archive`.
- C5: Commit a tracked `160000` baseline at `sub`, then stage a different object ID for the same path. Create that baseline after any archive `git add -A` so no intervening staging deletes it. The ordinary cached diff must omit it and `--ignore-submodules=none` must name `sub`. Invariant. Destination: `doc comment: cli/test/finish/undo_fixture.dart UndoFixture.stageHiddenGitlink`.

## Diagrams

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

Fixture Git failure stops setup with exit code and both streams in the test output. A no-op archive fails before commit. Planner and step errors remain outcomes under test. If the body never settles, cleanup does not delete the repository under a live child; the CI build job's 30-minute limit (`.github/workflows/sw-build.yml:21`) or external termination of a local run is the last stop. No failure is retried.

## Resource bounds

The oversized fixture builds 118 capability paths, each with an 83-character BMP suffix (249 bytes), plus the `cNNN` prefix. Per-test disk work is bounded by that input. Git calls are sequential, but the real local launcher does not bound their duration or output (`cli/lib/src/vcs/tool_runner.dart:14-35`). The fixture retains one settlement future. Do not increase the load by 10x or 100x: it would test a different performance concern. No per-command timer.

## Flow and state gaps

Set up teardown ownership as soon as the temporary root exists. Retain the test-body future and keep any per-case permission restoration inside that body's `finally`. On timeout, draining the body precedes deletion even if the body starts more Git calls. Teardown's error handler only observes settlement; it does not replace or consume the body's returned error.

## Mechanism ledger

| Mechanism | Decision and evidence |
|---|---|
| Private config and fixture runner | Build; inherited config can reject a fixture commit, and the old helper loses its explanation. |
| Await body at teardown | Build; Dart emitted a result after marking the Windows case complete. Waiting on a single Git child or planner call leaves later operations exposed. |
| Staged archive precondition | Build; the reproduced empty commit is a distinct setup defect that must fail before commit. |
| Transport hook, production deadline, retries | Do not build; production scope and the real assertions stay unchanged. |

## Risks and trade-offs

Windows command lookup must keep executable search and OS loader variables. The UTF-8 fixture uses shorter path components than before to fit each filesystem. Preserve explicit adversarial environment overlays, raw Git responses and the existing jj bookmark seam.

## ADRs

ADR 0014 bounds the network and reviewer paths, not the finish planner's local Git calls. ADR 0043's version-stamp check remains before Git. No new ADR.

## Open Questions

None affecting implementation. Better failure output can identify the Linux trigger if it recurs.
