# Proposal

## Why

Reviewer selection skips a working OMP reviewer and hands the review to the `specwright-reviewer` subagent, the builder's own model family, without telling anyone. Projects that rely on a cross-model review get a same-family review instead. Two defects combine:

- `omp models find` refreshes OMP's model catalog when it is stale, and a full catalog fetch takes longer than the 10-second probe deadline (11.4 s measured). The probe is stopped before the fetch completes, so the catalog stays stale and every later probe fails the same way until OMP runs once without a deadline. The skip reason reads `probe failed: omp models find exited 127`: a timeout, a failed start and a helper exit all have no exit status, and the message prints 127 in its place. It names neither the timeout, the executable nor OMP's stderr, so the failure was taken for a shell problem (Git Bash, `TMPDIR`) when the same failure happens from PowerShell.
- When a configured route fails its probe and no later route in `review.order` passes, selection returns `subagent` with exit 0. The skill dispatches the subagent, and the only trace is a skipped-route line in the receipt.

This is a bug fix outside the M11 scope; it serves no milestone exit criterion.

## What Changes

- The model probes that may refresh a CLI's catalog (`omp config get modelRoles`, `omp models find`, `agy models`) get a 60-second deadline. The `--version` probe keeps 10 seconds.
- Every failed probe names its real cause: `took longer than <n>s`, `could not start` with the start error, the launch helper ending without an exit status, or `exited <code>` with the last stderr line. Each reason names the resolved executable path.
- **BREAKING:** When a route in `review.order` is installed but cannot be used (failed probe, too old, unresolvable model, unrepresentable probe line, unsafe workspace config) and no later route in the order is selected, `sw review select` exits 1 with `error: reviewer_unavailable`, the message and the skipped list, instead of returning `subagent`. `subagent` stays the result when every ordered route is only missing, unapproved or the current runtime, or `review.cross_model` is false.
- **BREAKING:** `sw version --json` reports `interface` 4, and every skill that runs `sw` requires interface 4. A skill of this version stops on an older binary instead of receiving `subagent` where the new binary stops. This is not a release-version bump.
- When selection passes over an unusable route to a later route in the order, the result carries a `warning` naming the route passed over and its reason. The review skill shows it to the user and in the skill's report; `run` keeps its own agy non-Gemini warning beside the receipt as today, and no warning goes into the receipt itself.
- The review skill stops on `reviewer_unavailable`, shows the reasons and tells the user how to fix the route or change `review.order`; it never dispatches the subagent for it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `review-routes`: selection stops instead of falling back to the subagent when an ordered route is installed but unusable; a fallback to a later ordered route is announced; probe failures name their cause and executable; model probes get a longer deadline.
- `native-cli`: `sw` reports interface 4 and skills require it; the long-line probe scenarios stop with `reviewer_unavailable` when no later route remains, and a newly refused probe line names the refusal instead of `exited 127`.

## Impact

`cli/lib/src/review/run.dart` (`_select`, `_probe`, `_probeCommand`, `_resolveOmpModel`, `_resolveAgyModels`), the review-routes evals and Dart route tests, `skills/specwright-review/references/routes.md`, the reviewer settings docs; the `sw` interface number (`cli/lib/src/commands/version.dart`), the interface line of every skill that runs `sw`, the interface pin and version tests. No new dependency, no settings key, no release-version bump.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: No silent fallback to the subagent

- **Choice:** An installed but unusable route with nothing after it in `review.order` stops selection with `reviewer_unavailable`; a missing route still falls through to `subagent` as today.
- **Rejected:** Keep `subagent` and add a warning (the skill would still run a same-family review the project did not ask for); stop when any route is missing (breaks projects whose order lists CLIs they do not have).
- **Reversal cost:** low
- **Important:** yes, changes behaviour users see.
- **Chosen by:** user ("Fail loudly with the reason, or fall back only to a route the project's review order allows and say so clearly.")

### S2: Fallback to a later ordered route is announced, not refused

- **Choice:** Selection may move past an unusable route to a later route in `review.order`; the result's `warning` names the route and reason.
- **Rejected:** Stop on any probe failure (the order exists to name acceptable fallbacks).
- **Reversal cost:** low
- **Important:** yes, changes behaviour users see.
- **Chosen by:** user (same instruction as S1)

### S3: Model probe deadline of 60 seconds

- **Choice:** 60 s for the model probes, `--version` unchanged at 10 s.
- **Rejected:** 30 s (under 3x the measured 11.4 s fetch, on one machine); retrying a timed-out probe (no evidence a retry helps, and it doubles the wait).
- **Reversal cost:** low
- **Important:** yes, chosen on one measurement.
- **Chosen by:** user ("Reviewer model checks may take up to 60 s; the version check stays at 10 s.")

### S4: An unresolvable configured model counts as unusable

- **Choice:** `Model "<m>" not found` with no later route stops selection like a failed probe.
- **Rejected:** Keep the `subagent` fallback for it (the same silent same-family review for a typo in the model name).
- **Reversal cost:** low
- **Important:** yes, changes behaviour users see.
- **Chosen by:** user ("Configured reviewer model not found and nothing else allowed: stop loudly.")

## Release Notes

Reviewer selection no longer swaps a configured reviewer for a same-family subagent review without saying so, and OMP probes survive a slow model catalog refresh.

### Fixed

- The OMP model probes and the `agy models` probe wait up to 60 seconds, so a stale model catalog no longer makes every OMP review fall back; a failed probe names its cause (timeout, start failure, exit status with the last stderr line) and the executable (#384).

### Changed

- `sw review select` exits 1 with `reviewer_unavailable` when a reviewer in `review.order` is installed but unusable and no later reviewer in the order can run, instead of selecting the `specwright-reviewer` subagent; passing over such a reviewer to a later one adds a `warning` (#384).
- `sw version --json` reports interface 4, and every skill that runs `sw` requires it; a project whose `sw` reports interface 3 or older is told to update (#384).
