# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | A Dart test driver joins the Python fixtures and the real bounded launcher. |
| T2 State | No | One run owns each timer and listener; no persistent format changes. |
| T3 Concurrency | Yes | The fake Git process and test driver synchronize before expiry; the driver waits for the descendant to close its connection. |
| T4 Boundaries | Yes | One loopback connection carries readiness and process-exit evidence. |
| T5 Volume | No | Fixed test fixtures, not production inputs. |
| T6 Risk | No | Fake repositories and credentials only; no production fence change. |

TIER: FULL

## Context

- `rounds` binds the code login before its loop over remote checks; only a stop inside the loop is reduced to an unreadable side (`cli/lib/src/pr/workflow.dart:1755-1779`). The eval lowers the deadline before either operation (`evals/pr-pair/test_workflow_transport.py:413-419`).
- The fenced path starts one stopwatch and passes the remaining duration to each operation, checking for expiry again after the runner returns (`cli/lib/src/pr/workflow_transport.dart:112-153`). The pass eval waits out a 25-second budget and polls its descendant by PID (`evals/pr-pair/test_workflow_transport.py:324-368`). The cleanup eval sleeps in Git and jj while unrelated calls run under a two-second network limit (`evals/pr-pair/test_workflow_transport.py:246-272`).
- `runPrCommand` accepts a `PrContext` factory (`cli/lib/src/commands/pr.dart:41-68`); the context carries the external helper command (`cli/lib/src/pr/context.dart:49-69`). `BoundedRun` sets its deadline through `Timer`, then cancels it when the run finishes (`cli/lib/src/process/bounded_run.dart:302-310,721-731`). The fence tests already capture this callback in a Dart zone and invoke it after a process-ready event (`cli/test/fence/fenced_text_test.dart:183-224`). The eval CI job installs the pinned SDK and builds `sw` before running Python (`.github/workflows/evals.yml:141-163`).
- The existing Dart test checks that the fenced command gets less of the shared budget than the first lookup (`cli/test/pr/workflow_transport_test.dart:360-386`). This eval will continue to exercise the consequence of that budget expiring after credential verification.
- Default network limits, environment overrides, and the final remaining duration are defined at `cli/lib/src/process/limits.dart:8-10,75-104`; Git network reads resolve them at `cli/lib/src/pr/workflow.dart:191-201`. Helper exit also checks elapsed time (`cli/lib/src/process/bounded_run.dart:498-508`).
- `codeLogin` awaits `tokenFor` before returning the bound login (`cli/lib/src/pr/workflow.dart:104-107`); `tokenFor` awaits both auth calls, rejects mismatch, and returns the verified token (`cli/lib/src/pr/workflow.dart:284-335`). `rounds` binds the login before starting remote reads (`cli/lib/src/pr/workflow.dart:1755-1775`). Fenced Git awaits identity verification before preparation and launch (`cli/lib/src/pr/workflow_transport.dart:172-180`); verification awaits `api user`, rejects mismatch, and returns the token environment (`cli/lib/src/fence/fence.dart:272-309`). The fake logs calls at entry (`evals/fakes/gh.py:1274-1279`), so the readiness evidence must be scoped to the current dispatch.

## Decisions

### D1: Drive expiry from the target process

- **Choice:** Keep the Python Git/GitHub fixtures and use the native PR dispatcher in a test-only Dart entry point with the existing compiled `sw` helper. Start an independent two-minute guard and its stopwatch before dispatch; remove inherited network overrides. The command's 120-second window starts later, and a fenced child's window ends no earlier than its enclosing window. In both bounded cases require one readiness-triggered manual expiry and peer-initiated EOF from the selected process: the off-host Git fixture for rounds or the fenced descendant for pass. No other process holds that connection. At readiness, the selected subprocess has not exited and no cleanup timer has started; earlier successful calls have canceled their timers. Require exactly one active timer for a bounded peer and none for a local one. Cancel the chosen timer before invoking its callback. Missing readiness, a missing or extra active timer, any guard expiry, or a native expiry without a recorded manual trigger fails; failure is sticky. Check the earlier guard stopwatch both at readiness and before accepting results so delayed guard delivery cannot produce a pass.
- **Rejected:** Move the mapping checks into a runner mock and remove the real subprocess cases. That loses the evidence that the production launcher kills the fenced read's descendant. Adding a production hook is out of scope.
- **Reversal cost:** Low. Only the three tests and their driver depend on the connection protocol.
- **Important:** No. The choice changes neither product behavior nor shared runner setup or settings.
- **Chosen by:** Agent.

Give each invocation a fresh fake-`gh` log. At bounded-read readiness, snapshot that log. Assert that `auth token --hostname github.com --user me` precedes `api --hostname github.com user --jq .login` with the fixture token in the caller cwd, and that the fenced read also has that ordered pair in the target cwd after the caller pair. Assert exit 0, `ok: true`, one round, `remote_unreadable: [code]`, and empty `unpushed` for rounds. Assert exit 3, `deadline_exceeded` naming `git ls-remote`, and `unknown: true` for pass. Require both cleanup invocations independently: Git must reach its selected state call and jj must reach its selected plan call. Each driver must observe zero active deadline timers at that operation before releasing it, and each invocation must return success.

The owner directed that the round 5 requirements be implemented without another design review. Keep the independent hang guard and its stopwatch outside the dispatcher zone through result validation. The zone records timers created only by native dispatch, so the guard is not counted for either the one-active-timer or zero-active-timer check.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Three transport tests only | Production hook, higher deadlines, retries | Low | No | User |
| S2 | Milestone | M9 test stability outside exit criteria | Change a milestone criterion | Low | No | User |
| D1 | Expiry | Native dispatcher and readiness-controlled timer | Replace real process cases with mocks | Low | No | Agent |

## Assumptions

None.

## Carried constraints

- **C1:** The test fires the active deadline after the target connects. An elapsed wait is never the success condition. Kind: invariant. Destination: doc comment: `cli/test/pr/transport_deadline_driver.dart` `main`.
- **C2:** Only the selected off-host read fixture or the fenced descendant holds its readiness connection; wait for peer-initiated EOF before destroying the driver's endpoint. Kind: invariant. Destination: doc comment: `cli/test/pr/transport_deadline_driver.dart` `main`.
- **C3:** Observe no active deadline when a selected local Git or jj process is ready, before releasing that peer. Kind: invariant. Destination: doc comment: `cli/test/pr/transport_deadline_driver.dart` `main`.
- **C4:** Start the monotonic hang guard before native dispatch and remove inherited network overrides. Guard expiry, or an outcome without the required manual expiry, fails the test and cannot be cleared by later events. Check the guard stopwatch again before accepting a result. Kind: invariant. Destination: doc comment: `cli/test/pr/transport_deadline_driver.dart` `main`.
- **C5:** Credential evidence must come from a fresh per-dispatch log captured at read readiness. Check `auth token` then `api user`, with the correct cwd and token for each expected identity, before accepting the bounded read result. Kind: invariant. Destination: doc comment: `cli/test/pr/transport_deadline_driver.dart` `main`.
- **C6:** A held fixture exits on driver loss, whether the connection is refused before readiness or closes after readiness. The fake Git parent waits for its descendant to exit. Do not rely on POSIX spawn markers for this behavior. Kind: invariant. Destination: doc comment: `evals/pr-pair/test_workflow_transport.py` `WorkflowTransport.deadline_peer`.

## Diagrams

```mermaid
flowchart LR
  P[Python eval] --> D[Dart test driver]
  D --> R[Native PR dispatcher]
  R --> H[Compiled process helper]
  H --> G[Git fixture and descendant]
```

```mermaid
sequenceDiagram
  participant R as PR dispatcher
  participant G as Target subprocess
  participant D as Test driver
  R->>R: Finish credential checks
  R->>G: Start selected Git read
  G->>D: Connect when ready
  D->>R: Fire the active deadline
  R->>G: Stop process tree
  G-->>D: Peer connection closes
```

```mermaid
flowchart LR
  D[Driver] -->|writes selected port| P[Per-test scratch file]
  P -->|read before connect| S[Peer fixture]
```

## State & Ownership

| State | Owner (sole writer) | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Timer registry | Dispatcher zone only | One dispatch | `isActive` excludes canceled or fired registrations | Driver memory |
| Independent guard and stopwatch | Driver outside dispatcher zone | Through result validation | Canceled after validation; never entered in the dispatcher timer registry | Driver memory |
| Listener port | Driver | One scenario invocation | OS closes listener; temp fixture is removed | Scratch port file |
| Accepted connection | Driver and peer each own one endpoint | One target subprocess | EOF on target termination, or driver release for a local call | Socket |

## Failure & Visibility

| Component | Fails / dies mid-operation | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Command or fake target | Command exits before the intended peer connects | Fail with the command's output; close the listener | No retry | Eval output |
| Driver | Readiness or peer EOF is missing at the hang guard | Latch failure, close the listener, release held peers, and reject any already-queued peer. Trigger a live bounded-call deadline if needed for cleanup and await the dispatcher. | No retry | Eval output |
| Timer probe | Required deadline is absent, or a local VCS call arms one | Release the peer and fail with a diagnostic | No retry | Eval output |

## Resource Bounds

Each driver binds one ephemeral loopback port and owns at most one live target peer at a time. Peers transfer no payload. Only the fixed scenario's subprocesses connect; 10x or 100x more test runners get independent listeners and scratch paths. The two-minute driver guard starts before dispatch. A three-minute outer subprocess timeout is an emergency hang guard for the driver and its cleanup, not an assertion. The network overrides are removed so real command deadlines cannot precede the driver guard.

## Flow & State Gaps

The driver creates the listener and writes the port before dispatching. A bounded peer waits for release, so the case must fire the timer and await peer EOF without sending release, even when the PR command has returned. Local peers are released only after observing no active timer. The guard latches failure, closes the listener and any held peer, and immediately closes any connection already queued for delivery. Only then does the driver await dispatcher cleanup. Guard-initiated closure cannot count as peer exit evidence.

For both suite and direct invocation, the Python fixture owns the outer timeout and reaps the Dart driver on normal completion or its own timeout. On Windows it uses the runner's job support (`evals/runner_proc.py:66-102`). On POSIX under the suite runner, launch with `start_new_session: false` so that the suite's group stop reaches the driver; a direct module run starts a private driver group. On the fixture's own timeout, stop the driver by its `Popen` handle in the suite case or stop the private driver group in the direct case, then reap it and sweep the invocation's detached helper groups. In suite runs use the runner's per-module `SPECWRIGHT_TEST_SPAWN_DIR`; compare marker names before and after the sequential invocation. Direct runs use a fresh scratch registry. On suite interruption the runner stops the module group and sweeps registered groups (`evals/run.py:227-246,259-266,273-296`); the OS reaps the orphaned driver if the module cannot.

The POSIX marker write is best effort (`cli/lib/src/process/posix_tree.dart:39-49`); a missing marker does not show that `go` was withheld. The only fixture work that waits deliberately must exit if the driver is gone. It exits on connection refusal if it has not reached readiness, or on EOF if it was already connected. The fake Git parent waits for its child to exit. If `go` was not sent, closing the control pipe makes the helper exit without starting a command (`cli/lib/src/process/exec_helper.dart:132-135`). Sweeping registered groups is emergency cleanup, not process-exit evidence. Neither suite interruption nor the fixture's own timeout is a passing test result; only peer-initiated EOF in the normal timeout assertion counts as observed closure.

## Mechanism Ledger

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Test-only timer and readiness connection | Yes | A command-wide elapsed budget cannot distinguish credential startup from the intended Git timeout. The fixture must also prove termination of a real descendant. | A native test seam that controls this deadline and preserves the same process evidence without a bridge. |
| Longer deadline or retry | No | A runner can still hit the wrong stage. | None; the assertions are about order, not runtime. |

## Risks / Trade-offs

The timer probe uses the command state, not a duration threshold: readiness arrives while the selected process is still running, and the other commands are sequential. An absent or extra live timer fails with a diagnostic. The affected evals use the pinned SDK already installed by CI; other cases still invoke the compiled CLI directly.

## ADRs

- **In force, constraining this change:** ADRs 0031 and 0045.
- **To record during apply:** None.
