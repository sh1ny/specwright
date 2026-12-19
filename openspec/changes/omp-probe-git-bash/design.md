# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components (new component, or 3+ with directed relationships) | no | Changes stay inside `sw review` (`cli/lib/src/review/run.dart`) and the review skill's routes reference; no new component. |
| T2 State (persistent state, caches, 3+ state machine) | no | Selection writes no state; the stale OMP catalog is OMP's state, not ours. |
| T3 Concurrency (background work, workers (processes, threads or isolates), async pipelines, timers, retries) | yes | Probes are child processes under a deadline timer (`cli/lib/src/review/run.dart:2489-2499`, `:2663-2671`); this change sets a new deadline. |
| T4 Boundaries (data format, migration, shared interface, IPC, external) | yes | The `sw review select` JSON is the contract the review skill reads (`skills/specwright-review/references/routes.md:5`); this change adds `error: reviewer_unavailable` and a `warning`. |
| T5 Volume (grows without a fixed bound) | no | Probe output stays capped at 1 MiB per stream (`cli/lib/src/review/run.dart:47`); the reason adds one bounded stderr line. |
| T6 Risk (security, money, data loss, unrecoverable user data) | yes | A review the project did not choose (same model family) passes the review gate silently; that is the defect. Stderr text also reaches agent context. |

TIER: FULL

## Context

What fails. OMP's catalog behaviour is observed, not read from OMP's code; the observations are A1-A3:

- A forced catalog fetch (`omp models refresh`) took 11.4 s on the reporting machine; a warm `omp models find` took 0.75-1.6 s over 10 runs (A1).
- Every route probe runs with `_probeTimeout = Duration(seconds: 10)` (`cli/lib/src/review/run.dart:48`), passed as the deadline of both the `--version` probe (`:2493-2498`) and the model probes (`_probeCommand`, `:2667-2671`).
- OMP's own log of a failing probe holds only start-up lines, and the `select` call returned about 12 s after it started: the probe was stopped at the deadline (A2).
- The same failure was seen from PowerShell and cleared for good after one manual `omp models find` with no deadline (A3). Git Bash and `TMPDIR` are not the cause: from Git Bash with a POSIX-form `TMPDIR` the probe passes once the catalog is fresh.

Why the reason says `exited 127`:

- `_probeCommand` returns `result.exitCode ?? 127` (`cli/lib/src/review/run.dart:2679`). A deadline, a start error and a helper exit all leave `exitCode` null (`cli/lib/src/process/bounded_run.dart:11-13`, `:32`).
- `_resolveOmpModel` folds the deadline (`run.$4`), the start error (`run.$6`), a non-zero exit and unparseable JSON into one message, `probe failed: omp models find exited ${run.$5}` (`cli/lib/src/review/run.dart:2651-2654`); `omp config get` does the same (`:2622-2626`), and `agy models` reports start errors the same way (`:2589-2591`).
- The launch helper starts the probe's target itself. When it cannot, it writes one line `bounded: cannot start <exe>: <error>` to stderr and exits 127 (`cli/lib/src/process/exec_helper.dart:134-166`), and `BoundedResult` carries that 127 as `exitCode` (`cli/lib/src/process/bounded_run.dart:708-715`); the helper's frames are stripped before stderr is kept (`:108-149`). So a target that never started looks like a program that exited 127; only its stderr line tells them apart, and a program can print the same line. `startError` (a helper that could not start) is null-exit.
- Only the `--version` probe distinguishes the deadline and appends the last stderr line (`cli/lib/src/review/run.dart:2522-2534`), with `exitCode ?? 127` (`:2527`) for a failed start. No reason names the executable.

Why the subagent reviews without anyone noticing:

- `_select` adds every unusable route to `skipped` and continues (`cli/lib/src/review/run.dart:404-408`); with nothing chosen it returns `route: chosen ?? 'subagent'` with `ok: true` (`:426-428`).
- The skill dispatches the subagent on `subagent` (`skills/specwright-review/references/routes.md:7`) and stops only on exit 1 (`:5`).
- An explicit `run --route omp` ignores a failed `--version` probe's reason and reports `omp_too_old` with version `unknown` (`cli/lib/src/review/run.dart:686-689`, `:2542-2546`).

Constraints: ADR 0007 defines selection as "a probe failure ... means unavailable and moves on", then `subagent` (`docs/adr/0007-reviewer-routes-with-a-specwright-owned-contract.md`, Decision, first bullet); ADR 0051 keeps the subagent as the harness's native reviewer. The long-line probe refusals of `native-cli` stay length refusals (`_isLengthRefusal`, `cli/lib/src/review/run.dart:186-188`).

## Decisions

### D1: Classify each skipped route as absent or unusable at the point it is skipped

- **Choice:** `_select` records, beside each skipped route, whether it is absent (`current runtime`, `not installed`, agy not approved or its approved executable missing) or unusable (every other reason: a failed or timed-out probe, version floor, model not found, a probe line refused for length, agy workspace config). A probe line refused for any other reason (`_isLengthRefusal` false, `cli/lib/src/review/run.dart:186-188`) keeps propagating with its own error and no later route is probed: an `Unrepresentable` line (a NUL or lone surrogate, `cli/lib/src/process/launch.dart:96-116`) maps to `not_utf8` through `VcsStop.refusal` (`cli/lib/src/commands/review.dart:20-35`, `cli/lib/src/vcs/stop.dart:20-35`), and an unsafe batch character stays `internal_error` (`evals/review-routes/test_review_run.py:2083-2092`). Unusable routes drive D2 and D3. The skipped list's JSON shape stays `{route, reason}`. All of D1-D3 apply to `select` only: an explicit `run` names one route, has no order to walk, and keeps its version-floor stop with the probe reason for every failed result the launcher returns, start errors included; a refusal the launcher throws keeps its own error (`cli/lib/src/review/run.dart:2489-2506`, `:686-693`; C5). The rule holds for every runtime, Antigravity included: the review-routes delta narrows the Antigravity host's `subagent` scenario to absent routes (`openspec/specs/review-routes/spec.md:402-404`).
- **Rejected:** match reason strings after the loop, because a reason worded differently later would silently change which routes block; add a `kind` field to every skipped entry, because receipts and stored selections would change shape for no reader.
- **Reversal cost:** low.
- **Important:** no.
- **Chosen by:** agent

### D2: `reviewer_unavailable` is a stop with the skipped list

- **Choice:** with no route chosen and at least one unusable route, `_select` throws `ReviewStop('reviewer_unavailable', <message>, extra: {'skipped': [...]})`: exit 1, one JSON line `{ok: false, error, message, skipped}`. The message lists each unusable route as `<route>: <reason>` and says to fix the reviewer or change `review.order`. Exit 1 is already the skill's stop-and-show code (`skills/specwright-review/references/routes.md:5`).
- **Rejected:** keep exit 0 with `route: null`, because every caller written for today's contract reads `route` and would dispatch something.
- **Reversal cost:** medium (skill and eval contract).
- **Important:** yes, binds the `select` contract.
- **Chosen by:** agent (the coordinator handed decisions back)

### D3: Fallback warning

- **Choice:** when the chosen route comes after one or more unusable routes, the result's `warning` holds one clause `<route> could not be used (<reason>)` per unusable route in `review.order`, then `using <chosen>, the next route in review.order`. Absent routes (D1) add no clause. An existing `agy` non-Gemini warning follows after `; `, so `warning` stays one string. The warning belongs to the `select` output only: `run` loads a saved selection through `_loadSelection`, which keeps only `skipped` (`cli/lib/src/review/run.dart:2692-2715`), and its receipt stays as today. The skill keeps the `select` output and shows its `warning` to the user and in its own report.
- **Rejected:** a separate `fallback` list field, because `select` already emits `warning` for the agy model check (`cli/lib/src/review/run.dart:425`, `:434`) and one field means one rule for the skill. The skill does not mention `warning` today (`skills/specwright-review/references/routes.md:3-10`); its routes step 1 gains "show `warning` to the user and in the receipt report".
- **Reversal cost:** low.
- **Important:** yes, changes what users see.
- **Chosen by:** user ("One reviewer fails its check but a later one in the order passes: use the later one and show a warning.")

### D4: Two probe deadlines

- **Choice:** `_versionProbeTimeout` 10 s for `--version`; `_modelProbeTimeout` 60 s for `omp config get modelRoles`, `omp models find` and `agy models`. One OMP route's probe deadlines sum to 70 s (it runs either the role or the selector probe, `cli/lib/src/review/run.dart` `_resolveOmpModel`). That is not a wall-clock bound: the launcher's stop and pipe-drain waits after a deadline (`cli/lib/src/process/bounded_run.dart:120-130`) and process start come on top, so a caller must not use 70 s as an outer deadline.
- **Rejected:** one shared 60 s deadline, because a hung `--version` says nothing a catalog fetch needs time for; retry on timeout, because nothing shows a retry helps (A3 points the other way) and it doubles the worst case.
- **Reversal cost:** low.
- **Important:** yes, chosen on one measurement (11.4 s). Evidence that would change it: a catalog fetch over 30 s on a normal connection.
- **Chosen by:** agent (S3)

### D5: One probe-failure formatter

- **Choice:** a single function builds every failure reason from the probe's label (`--version`, `omp models find`, ...), the resolved path and the `BoundedResult`: deadline → `took longer than <n>s`; the helper's start error → `could not start: <error>`; a target the helper could not start is the helper's exit 127 with its `bounded: cannot start` line, reported as such by the exit rule below, with no guess at who wrote the line; helper exit → `the launch helper ended before it reported an exit status`; output past the cap and held pipes keep today's wording; non-zero exit → `exited <code>` plus `: <last non-empty stderr line>`. Shape: `probe failed: <label> (<path>): <cause>`, path before cause, so the cause (and a stderr line's end) sits at the end of the reason, where the bound keeps it. Exit 0 is then read by each probe's expected shape: `omp config get modelRoles` needs a JSON object whose `value` is an object, else `printed no role map`; `omp models find` needs a JSON list, or an object whose `models` is a list, else `printed no model list` (today `{"models": {}}` falls through to "not found", `cli/lib/src/review/run.dart` `_resolveOmpModel`); `agy models` output is read as today (`parseAgyModelsOutput`, first token of each line) and keeps `returned no models`: its line format is not defined well enough to call an answer malformed, and this change does not take that on. A well-formed answer without the role or model stays `Model "<m>" not found`. Each variable field is bounded on its own as the reason is built, never the whole reason: control characters become spaces, a path over 120 characters keeps its first 60 and last 57 around `...`, and probe text (a stderr line, a version line or a parsed version), a start error or a configured model name in `Model "<m>" not found` over 200 characters keeps its first 100 and last 97; lookups and comparisons use the whole value. A refusal the launcher throws (`Unrepresentable`, an unsafe batch character) never reaches this formatter and keeps its existing message through `VcsStop.refusal` (`cli/lib/src/vcs/stop.dart:20-35`), unbounded as today: it names the caller's own executable and settings, not text a probe printed, and changing it would touch the shared VCS stop. The probe name and the cause class (`exited <code>`, `took longer than <n>s`, `could not start`, `wrote too much to <stream>`, `is below required <floor>`) are fixed text and never cut, so a reason stays under 500 characters by construction and always names what failed. The launch helper's line keeps `bounded: cannot start` at its start and its error at its end; a version-floor reason names the version `_extractVersion` parsed from the whole line (`cli/lib/src/review/run.dart:2604-2610`) when there is one, else the line, and the comparison reads the whole parsed version. An explicit `run` whose `--version` probe failed keeps its `omp_too_old`/`agy_too_old` error code and appends the probe reason to the message.
- **Rejected:** copy all of stderr, because it reaches agent context and receipts without a bound; change the explicit run's error code to a new `probe_failed`, because `native-cli` pins `omp_too_old` for the long-line cases (`cli/test/review/routes_test.dart:645-665`).
- **Reversal cost:** low.
- **Important:** yes, changes what users see.
- **Chosen by:** agent

### D8: `sw` interface 4

- **Choice:** raise `interfaceVersion` from 3 to 4 (`cli/lib/src/commands/version.dart:22`), because `sw review select` now exits 1 with `reviewer_unavailable` where it returned `subagent`, an incompatible change to a command result; the file's own rule says such a change raises the number rather than listing exceptions (`:8-21`). Every skill that runs `sw` requires interface 4 and names 3, 2 or 1 as an older project; `skills/specwright-pr/SKILL.md`'s `interface 4` line and `evals/cli/test_sw_interface_pin.py` keep them equal. `updateInterface`, which the install prompt drives, is a separate number and stays 3. The release version is not bumped here.
- **Rejected:** keep interface 3, because a skill of this version on an older interface-3 binary would get `subagent` after an unusable reviewer and dispatch the same-family review this change removes.
- **Reversal cost:** medium (every skill's interface line).
- **Important:** yes, binds the skill-to-binary contract.
- **Chosen by:** user ("Owner chose A: one more scoped design pass with all five round-4 repairs, including the interface bump 3 to 4")

### D6: Test seam for probe results

- **Choice:** `runReviewOperation` takes an optional `probeRunner` that receives the probe argv and `RunLimits` and returns a `BoundedResult`. Dart tests use it to assert each probe's deadline and to feed deadline, start-error and helper-exit results without real time (no sleeping fake, no elapsed-time assertion). A target the helper cannot start is tested through the real helper: an eval puts an `omp` that resolves but cannot run (on Windows an `omp.exe` that is not an executable) on `PATH` and checks the reason carries the helper's `bounded: cannot start` line and the path. The Python evals use the fake `omp` for exit codes, stderr, the environment it receives and a missing binary.
- **Rejected:** a 60 s sleeping fake in the evals, because a test whose outcome needs real time to pass fails on a slow runner and costs a minute per run.
- **Reversal cost:** low.
- **Important:** no.
- **Chosen by:** agent

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | No silent fallback to the subagent | Unusable ordered route with nothing after it stops selection | Warning only; stop on missing routes | low | yes | user |
| S2 | Fallback to a later ordered route | Allowed, announced in `warning` | Stop on any failure | low | yes | user |
| S3 | Model probe deadline | 60 s, `--version` 10 s | 30 s; retry | low | yes | user |
| S4 | Unresolvable configured model | Counts as unusable | Keep subagent fallback | low | yes | user |
| D1 | Absent vs unusable | Classified where skipped | String match; `kind` field | low | no | agent |
| D2 | Stop shape | `ReviewStop` exit 1 with `skipped` | exit 0 with `route: null` | medium | yes | agent |
| D3 | Fallback warning | One `warning` string in `select` output, ordered clauses | Separate field; in the run receipt | low | yes | user |
| D4 | Deadlines | 10 s / 60 s, not a wall-clock bound | One shared; retry | low | yes | agent |
| D5 | Failure reasons | One formatter, path, bounded stderr line; malformed answers named per probe | Whole stderr; new run error code | low | yes | agent |
| D6 | Test seam | Injected probe runner | Sleeping fake | low | no | agent |
| D8 | `sw` interface | 4, skills require it | Keep 3 | medium | yes | user |

## Assumptions

- **A1:** A stale OMP catalog refresh finishes within 60 s on the machines that run reviews. Not checked because only one machine was measured (11.4 s forced fetch). Depends on it: D4.
- **A2:** The failing probe was stopped at its 10 s deadline while OMP was refreshing its catalog. Not checked against OMP's code (third-party); inferred from OMP's log of that probe and the timing of the `select` call. Depends on it: D4.
- **A3:** A catalog refresh stopped part-way leaves the catalog stale, so the next probe refreshes again. Not checked against OMP's code; observed as failures that persisted across retries until one run without a deadline. Depends on it: D4 (why a longer deadline, not a retry).
- **A4:** Concurrent OMP probes from several agents do not corrupt OMP's catalog. Not checked; OMP owns its catalog and Specwright never writes it. Depends on it: none.

## Carried constraints

- **C1:** A route probe that ends without an exit status is never reported with an exit code; the reason names the cause and the resolved path. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: Probe failures name their cause
- **C2:** `subagent` is selected only when every ordered route is absent (not installed, not approved, current runtime) or cross-model review is off; an unusable route never hands the review to the subagent. Kind: invariant. Destination: ADR 0054
- **C3:** The model probes are not retried on a timeout: no evidence shows a retry helps (A3), and it doubles selection's worst case. Kind: rejected alternative. Destination: doc comment: cli/lib/src/review/run.dart _modelProbeTimeout
- **C5:** Windows length refusals keep their two outcomes: a line an older check refused stays `not_utf8` on an explicit run and `unrepresentable command line: <path>` in selection; a line only the newer checks refuse is a failed start (`omp_too_old` on an explicit run, `could not start` in selection). The shared formatter must not merge them. Kind: invariant. Destination: spec: specs/native-cli/spec.md → Requirement: Long Windows arguments reach native tools whole
- **C4:** Every variable field of a skip or stop reason the probe formatter builds is bounded on its own (path 120, probe text, start error or model name 200, middle cut, control characters to spaces) and the probe name and cause class are never cut, so no such reason reaches `skipped`, warnings, `reviewer_unavailable` or explicit-run messages unbounded or without its cause; thrown launcher refusals keep their existing messages. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: Every variable field of a skip reason is bounded
- **C7:** The fallback warning lives only in the `select` output and the skill's report; `run` never copies it into its receipt or its output, and makes its own agy non-Gemini warning beside the receipt from its own settings, as today (`cli/lib/src/review/run.dart:2166`, `:2212`, `:2231`). Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: Reviewer routes are tried in the configured order
- **C6:** Only a probe line refused for length makes a route unusable; any other refusal stops selection with its own error (`not_utf8` or `internal_error`) and probes no later route. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: Reviewer routes are tried in the configured order

<!-- ===== LIGHT tier ends here. ===== -->

## Diagrams (FULL)

Selection (T3, T4):

```mermaid
flowchart TD
  S[select] --> O{next route in review.order}
  O -->|none left| E{any unusable?}
  E -->|yes| U[exit 1 reviewer_unavailable + skipped]
  E -->|no| SA[route subagent]
  O --> R{runtime / installed / approved?}
  R -->|no| A[skip: absent] --> O
  R -->|yes| V[--version probe, 10 s]
  V -->|fail| X[skip: unusable, reason names cause + path] --> O
  V --> G{agy: Git top level, workspace config?}
  G -->|config found| X
  G --> M[model probe, 60 s]
  M -->|fail / not found| X
  M -->|ok| C[route chosen]
  C --> W{unusable before it?}
  W -->|yes| WW[ok + warning]
  W -->|no| OK[ok]
```

Probe run (T3):

```mermaid
sequenceDiagram
  participant S as sw select
  participant H as launcher (job / session)
  participant P as omp models find
  S->>H: argv, deadline 60 s, 1 MiB cap
  H->>P: start
  alt answers in time
    P-->>H: exit 0, JSON
    H-->>S: exitCode 0
  else past deadline
    H->>P: stop process tree
    H-->>S: limit deadlineExceeded, exitCode null
    S->>S: reason "took longer than 60s (path)"
  end
```

## State & Ownership (FULL)

| State | Owner (sole writer) | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Selection result (stdout JSON, saved by the skill as `--selection`) | `sw review select` | One review | Re-run `select` | The file the skill saved |
| OMP model catalog | OMP | OMP's own TTL | OMP refreshes it during `models find` when stale | OMP's `models.db` (not ours; never touched) |

## Failure & Visibility (FULL)

| Component | Fails / dies mid-operation → | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| `--version` probe | Route unusable with cause and path | Fix the CLI, re-run `select` | yes | User, through the warning or `reviewer_unavailable` |
| Model probe | Same; a timeout leaves OMP's catalog stale | A run that lets the fetch finish; the 60 s deadline is that run | yes | User |
| Selection with no usable route | Exit 1 `reviewer_unavailable` | User fixes the route or edits `review.order` | yes | User (the skill stops and shows the message) |
| Explicit `run` whose `--version` probe failed | `omp_too_old`/`agy_too_old` with the probe reason | Same | yes | User |

## Resource Bounds (FULL)

| Queue / buffer / cache / transfer | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Probe stdout / stderr | 1 MiB each (unchanged) | `wrote too much to <stream>` | 10 s / 60 s | Routes are a handful; no growth |
| Each variable field of a reason | path 120, probe text 200 characters | Cut in the middle; probe name and cause never cut | n/a | n/a |
| Selection time | Sum of probe deadlines per route tried, plus launcher stop and drain time, plus the agy route's `git rev-parse --show-toplevel` (no deadline of its own, `cli/lib/src/review/run.dart:383-395`, `:2437-2453`), unchanged here | Routes skipped in order | 70 s of deadlines per OMP route (D4); no total bound | n/a |

## Flow & State Gaps (FULL)

- **Partial completion:** a probe stopped at its deadline leaves OMP's catalog stale; the next `select` probes again with the same 60 s.
- **Concurrent selections:** several agents may probe OMP at once; each probe is an independent process with its own deadline. How OMP handles concurrent catalog writes is OMP's (A4); a probe slowed by contention gets the same 60 s.
- **Saved selection files:** `run --selection` reads only the saved `skipped` list, as today; a saved selection with or without a `warning` (the agy non-Gemini warning existed before this change) loads unchanged, and the receipt never carries the warning (D3).
- **Restart mid-selection:** nothing is written until the JSON line; an interrupted `select` leaves no state.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why (harm nobody catches / expensive later) | Evidence that would change the call |
|---|---|---|---|
| Longer model-probe deadline | yes | Without it the stale catalog is never refreshed by a probe, so OMP stays unusable | none |
| `reviewer_unavailable` stop | yes | Without it a same-family review passes the gate unseen | none |
| Retry of a timed-out probe | no | No evidence it helps; doubles the worst case (C3) | A probe failure mode that a retry does clear |
| Pre-warming the catalog (`omp models refresh`) | no | Runs an OMP subcommand whose behaviour is OMP's own; the deadline suffices | Catalog fetches that exceed 60 s |
| Escape hatch flag to allow the subagent | no | `review.order` and `cross_model: false` already express the choice | A project needing a one-off override |

## Risks / Trade-offs

- [A project whose order lists a broken but installed CLI now stops where it used to get a subagent review] → the message names the route and both fixes (repair it, or remove it from `review.order`); release notes mark it **BREAKING**-adjacent under Changed.
- [Selection can wait 70 s of probe deadlines per OMP route, plus stop time] → only when OMP is slow; a warm probe takes about a second.
- [Probe text in reasons reaches agent context] → each variable field bounded, control characters replaced, cause never cut (C4).

## ADRs

- **In force, constraining this change:** 0007 (route selection, fail closed), 0051 (subagent stays in the running harness), 0042 (skills and `sw` at interface 3, raised on an incompatible result change).
- **To record during apply:** 0054, "An unusable reviewer route stops selection", superseding the part of 0007's first Decision bullet that sends selection on to the subagent after a probe failure. It also records D8, interface 4, superseding 0042's interface number (not its mechanism). Update the architecture index rows for `specwright-review` + `sw review` and for the `sw` native CLI to cite 0054, and the 0042 index entry to name it superseded in part.
