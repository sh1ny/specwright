# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components (new component, or 3+ with directed relationships) | no | The existing `_DesignCheckpoint` and `_DesignProgress` in `cli/lib/src/review/design_progress.dart` and `_validateDesign` in `cli/lib/src/review/run.dart` change; no new component. |
| T2 State (persistent state, caches, 3+ state machine) | yes | The checkpoint is a state machine over `review`, `owner_checkpoint` and `stopped` (`cli/lib/src/review/design_progress.dart:147-153`); this change adds a transition and one persisted field. |
| T3 Concurrency (background work, workers (processes, threads or isolates), async pipelines, timers, retries) | no | `design-step` and `record` read and write `review.md` in one synchronous call; nothing new runs in the background. |
| T4 Boundaries (data format, migration, shared interface, IPC, external) | yes | The review output format gains `CHANGES_KIND:`, checked on every route (`cli/lib/src/review/run.dart:966-968`, `cli/lib/src/review/run.dart:2289-2290`); the stored progress payload gains an optional field (`cli/lib/src/review/design_progress.dart:155-165`); the `design-step` JSON (`cli/lib/src/review/design_progress.dart:78-86`) gains `confirmation`. |
| T5 Volume (grows without a fixed bound) | no | Reads one review record already bounded at 4 MiB (`cli/lib/src/review/design_progress.dart:197-202`, `cli/lib/src/review/run.dart:43`). |
| T6 Risk (security, money, data loss, unrecoverable user data) | no | No credentials or user data; a wrong status only changes whether one more review run starts. |

TIER: FULL

## Context

The problem and the wanted behaviour are in `proposal.md` and issue #383. The relevant code today:

- `record` counts every validated run: it increments `scopeRound` (reset to 1 after `scope-change`) and `round`, and sets `extended` only for the run right after a `scoped-pass` (`cli/lib/src/review/design_progress.dart:117-120`).
- The result is unresolved for `REVISE`, or for `APPROVE_WITH_CHANGES` with `CHANGES_APPLIED: no` (`cli/lib/src/review/design_progress.dart:213-219`).
- `status` returns `owner_checkpoint` when the result is unresolved, no choice is recorded for the current round, and the scope round has reached the limit or `extended` is set (`cli/lib/src/review/design_progress.dart:147-153`).
- `choice` is the owner choice recorded for the current round only (`cli/lib/src/review/design_progress.dart:139-142`). Right after a `scoped-pass` or `scope-change`, the next run must be a full review: `beforeReview` adds the full-review instruction and `record` refuses a result that sets `CHANGES_APPLIED: yes` (`cli/lib/src/review/design_progress.dart:89-93`, `cli/lib/src/review/design_progress.dart:111-116`).
- `design-step --choice` records a choice only when the computed status is `owner_checkpoint` (`cli/lib/src/review/design_progress.dart:53-59`).
- Both `run` and the subagent `record` call `beforeReview`, which refuses a review at `owner_checkpoint` or `stopped` (`cli/lib/src/review/design_progress.dart:95-103`, `cli/lib/src/review/run.dart:661-664`, `cli/lib/src/review/run.dart:869-871`).
- The limit is `review.design_max_rounds`, default 3 (`cli/lib/src/review/design_progress.dart:40-48`).
- The progress payload is `version`, `round`, `scope_round`, `extended`, `log` (`cli/lib/src/review/design_progress.dart:155-165`). The reader rejects a footer that does not re-serialize to the same text (`cli/lib/src/review/design_progress.dart:244-249`).
- The whole record is read up to `2 * _maxAnswer` (`cli/lib/src/review/design_progress.dart:197-202`), and `_maxAnswer` is 2 MiB (`cli/lib/src/review/run.dart:43`).
- The output check `_validateDesign` requires exactly one `VERDICT:` and one `CHANGES_APPLIED:` line with a value that fits the verdict, and checks nothing else (`cli/lib/src/review/run.dart:2879-2906`). Both routes run it (`cli/lib/src/review/run.dart:966-968`, `cli/lib/src/review/run.dart:2289-2290`).
- The review instruction tells the author to stop "at the configured `review.design_max_rounds` ... without approval" and to hand off again after an unresolved scoped pass (`schemas/specwright/schema.yaml:571-584`).
- `sw` stops with `sw_mismatch` when the project's `VERSION` differs from the running binary (`openspec/specs/review-routes/spec.md:262-263`). Keeping installed skills consistent across branches, worktrees and shared installs is the user's responsibility (`openspec/architecture.md:228`, ADR 0021); a user-level skill in Claude Code overrides the project's skill of the same name (ADR 0021, Consequences). The project schema is placed and replaced by the install and `sw update` (`openspec/architecture.md:91-92`), not by that rule.
- Two design-output tests assert elapsed time below 60 s and poll a process for 5 s (`evals/review-routes/test_review_run.py:1197-1206`), used at `evals/review-routes/test_review_run.py:1249-1271`; their flood fixture test sleeps 0.5 s before checking the process (`evals/review-routes/test_review_run.py:1215-1225`).
- ADR 0044 makes the round limit an owner checkpoint (`docs/adr/0044-change-design-review-binds-rules-and-records-owner-checkpoints.md:14-15`).

The issue's loop: at the limit, an `APPROVE_WITH_CHANGES` / `no` result stops at the checkpoint; the owner's only way on is `scoped-pass`, whose run must be a full review; that full review is past the limit with `extended` set, so a new wording point stops it again.

## Decisions

### D1: The reviewer marks Required Changes with `CHANGES_KIND`

- **Choice:** The template gets a `CHANGES_KIND: <VALUE>` line under `## Required Changes`, for `APPROVE_WITH_CHANGES` only: `wording` when every Required Change only rewords proposal, specs or design and changes no requirement, scenario outcome, decision, state, interface, test or task, and no Critical finding is open; `design` otherwise. `_validateDesign` refuses more than one `CHANGES_KIND:` line, a value other than `wording` or `design`, and the line with any verdict but `APPROVE_WITH_CHANGES`. A missing line is valid and counts as `design`, so every existing review, and every reviewer that does not write the line, keeps today's checkpoint.
- **Rejected:** Inferring "wording only" from an empty `### Critical` section, because a Moderate finding can require a behaviour change, the headings are not validated, and free text such as `None of these remain, but ...` or a nested `####` finding heading cannot be read reliably (round 1 C1, C2). Also rejected: requiring the line on every `APPROVE_WITH_CHANGES`, because older reviews would no longer validate.
- **Reversal cost:** low
- **Important:** yes, binds future changes (review output format)
- **Chosen by:** agent (the owner handed the design back: "Pick the design ... and say why")

### D2: One counted confirmation, tracked by a stored `confirming` flag

- **Choice:** A result is *wording-only* when it is unresolved `APPROVE_WITH_CHANGES` and its `CHANGES_KIND` is `wording`. `record` sets `confirming` on the new progress when the result it replaces was wording-only and carried no owner choice for its round (that is, the new run was a confirmation, not the full review an owner choice demands). A confirmation run also inherits `extended` from the run it confirms, so the scoped-pass handoff survives a raised limit; otherwise `extended` is set only by a recorded `scoped-pass`, as today. `status` returns `owner_checkpoint` as today, except that a wording-only result with `confirming` unset stays `review`. Every run still increments `round` and `scopeRound`. So the confirmation of a wording-only result at or past the limit, or after a scoped pass, stops at the checkpoint whenever it leaves the review unresolved, and raising the limit only to the current scope round does not reopen it. The obligation clears with a passing result (the next run confirms nothing, so it inherits nothing) or a new owner choice (which sets `extended` afresh). A full review the author asks for after unrelated edits still follows a wording-only result, so it is flagged `confirming` too: the conservative outcome, since an unresolved result then stops at the checkpoint.
- **Rejected:** Deriving the exception from `scopeRound == limit` or `extended` with no stored flag, because a limit raised to equal the current round would reopen a failed confirmation, which the existing "Stop or no choice" scenario forbids, and a below-limit confirmation landing on the limit would get a second confirmation (round 1 M1, M2). Also rejected: a fourth owner choice `confirm`, because each wording fix would still cost an owner decision, the cost #383 reports.
- **Reversal cost:** low (an optional field; dropping it later reads old records as unset)
- **Important:** yes, binds future changes (stored progress format) and changes what users see
- **Chosen by:** agent (handed back as for D1)

### D3: `confirming` is written only when true

- **Choice:** The payload gains `"confirming": true` only for a confirmation run; `version` stays 1. A record without the field reads as unset, so every existing record keeps reading and re-serializing as before. The reader accepts the field only as `true`: anything else fails the existing re-serialization check as `bad_design_progress`. The human-readable footer line reads `- Validated round: N (scope round M, confirmation)` for such a run.
- **Rejected:** Bumping `version` to 2, because an older `sw` rejects both a new field and a new version as malformed, so the bump buys nothing, and it would turn every old record into a migration. `sw` itself is pinned to the project's `VERSION` (`sw_mismatch`); the installed schema and skills are not enforced to match. The supported deployment is all three from one version. With an older binary, a record holding `confirming` stops with `bad_design_progress`; with an older installed instruction, the author may ask the owner at a status the new `sw` does not report, and `design-step --choice` refuses it with `no_owner_checkpoint`. Recovery depends on which part is stale. A stale project schema or in-repo skill is fixed by `sw update` (or the install prompt) in that project, which places schema, skills and binary of one version. A stale user-level skill that takes precedence over the project's copy is not touched by a project update: the user updates or removes the user-level copy and restarts the agent session (ADR 0021). The binary's version check alone establishes neither.
- **Reversal cost:** low
- **Important:** yes, binds future changes (stored progress format)
- **Chosen by:** agent

### D4: `design-step` reports `confirmation: true`, and the instruction follows the computed status

- **Choice:** `design-step` adds `confirmation: true` when the status is `review`, the result is wording-only and no owner choice for this round requires a full review; otherwise the field is left out. The schema instruction stops repeating the limit rule: the author hands off exactly when `design-step` reports `owner_checkpoint`; on `confirmation: true` it asks the reviewer to confirm only the listed Required Changes, unless the author edited the design beyond them, which voids the verdict (the Release Notes exemption still applies) and needs a full review.
- **Rejected:** Injecting a confirmation-only `review_instruction` from `beforeReview`, because the CLI cannot see whether the design changed beyond the Required Changes and would narrow a review that has to be full.
- **Reversal cost:** low
- **Important:** yes, binds future changes (shared JSON output) and changes what users see
- **Chosen by:** agent

### D5: Record the exception in ADR 0055, adding to 0044

- **Choice:** ADR 0055 "A wording-only conditional approval gets one confirmation before the owner checkpoint", adding to 0044; update the architecture index row, the FULL change-design row of the resource-bounds table and the reviewer-output contract paragraph.
- **Rejected:** Leave it to the spec, because 0044 states the round limit is an owner checkpoint without exceptions, and accepted ADRs are not edited.
- **Reversal cost:** low
- **Important:** yes, binds future changes
- **Chosen by:** agent

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | How a wording-only conditional approval is confirmed | One additional counted confirmation instead of the owner checkpoint | New owner choice; uncounted confirmations | low | yes | agent (handed back) |
| S2 | Who decides "wording only" | Reviewer's optional `CHANGES_KIND` line | Inferred from an empty Critical section; required line | low | yes | agent (handed back) |
| D1 | `CHANGES_KIND` format and validation | `wording` or `design`, at most once, `APPROVE_WITH_CHANGES` only; missing = `design` | Critical-section parsing; required line | low | yes | agent (handed back) |
| D2 | Bounding the exception | Stored `confirming` flag; confirmation counts and inherits `extended` | Derived from `scopeRound == limit`; `confirm` owner choice | low | yes | agent (handed back) |
| D3 | Storing the flag | Optional `confirming: true`, version 1 | Version 2 payload | low | yes | agent |
| D4 | Telling the author | `confirmation: true`; instruction follows computed status | CLI-injected confirmation instruction | low | yes | agent |
| D5 | Where the rule is recorded | ADR 0055 adding to 0044 | Spec only | low | yes | agent |

## Assumptions

- **A1:** Reviewers given the revised instruction will write `CHANGES_KIND: wording` only for wording edits. Not checked because reviewer behaviour varies by model; a reviewer that omits the line or writes `design` keeps today's checkpoint, and every confirmation is still a reviewer run. Depends on it: D1.

## Carried constraints

- **C1:** The run right after a recorded `scoped-pass` or `scope-change` stays a full review: the exception never lets that run set `CHANGES_APPLIED: yes`, `design-step` does not report `confirmation` before it, and it is never flagged `confirming`. Kind: invariant. Destination: spec: specs/design-review-gate/spec.md → Requirement: A wording-only conditional approval gets one confirmation run
- **C2:** The confirmation run counts as a round, and an unresolved confirmation stops at the checkpoint even when the owner raises the limit only to its scope round; uncounted confirmations and a derived `scopeRound == limit` rule were rejected. Kind: rejected alternative. Destination: ADR 0055
- **C3:** A missing `CHANGES_KIND` line counts as `design`; Specwright never infers the kind from finding sections. Kind: invariant. Destination: doc comment: cli/lib/src/review/design_progress.dart _DesignProgress.wordingOnly
- **C6:** A confirmation run inherits `extended` from the run it confirms; `extended` is otherwise set only by a recorded `scoped-pass`. Kind: invariant. Destination: doc comment: cli/lib/src/review/design_progress.dart _DesignCheckpoint.record
- **C4:** `confirming` is written only when true, so records without it keep re-serializing byte for byte; an older `sw` cannot read a record that has it. Kind: invariant. Destination: doc comment: cli/lib/src/review/design_progress.dart _DesignProgress.withProgress
- **C5:** `confirmation: true` never overrides the voiding rule: design edits beyond the Required Changes (outside the proposal's `## Release Notes`) need a full review, and that review still counts as the confirmation of the wording-only result before it. Kind: invariant. Destination: spec: specs/design-review-gate/spec.md → Requirement: A wording-only conditional approval gets one confirmation run

## Diagrams (FULL)

State machine of `design-step` status after a validated run (T2); `confirm` is reported as status `review` with `confirmation: true`, not a new status value, and `resolved` is the workflow outcome of a passing result, for which `design-step` reports status `review` (the CLI's status values stay `review`, `owner_checkpoint` and `stopped`):

```mermaid
stateDiagram-v2
    [*] --> review
    review --> review: unresolved, scopeRound < limit, no extended
    review --> confirm: wording-only result, confirming unset (any round, after scoped pass too)
    review --> owner_checkpoint: unresolved, (scopeRound >= limit or extended), not wording-only or confirming set
    confirm --> resolved: confirmation sets CHANGES_APPLIED yes
    confirm --> review: confirmation unresolved, scopeRound < limit, no scoped pass before it
    confirm --> owner_checkpoint: confirmation unresolved, scopeRound >= limit or inherited extended
    owner_checkpoint --> full_review: owner records scoped-pass or scope-change
    owner_checkpoint --> review: owner raises the limit above scopeRound (not when extended)
    owner_checkpoint --> stopped: owner records stop
    full_review --> review: validated full run (never confirming)
    review --> resolved: APPROVE, or CHANGES_APPLIED yes
```

Data flow across the boundaries (T4):

```mermaid
flowchart LR
    V[reviewer output] --> C[_validateDesign: VERDICT, CHANGES_APPLIED, CHANGES_KIND]
    C --> W[record: body + progress footer with optional confirming]
    W --> F[review.md]
    F --> P[_DesignProgress.read]
    P --> J[design-step JSON: status, round, scope_round, limit, verdict, choice, confirmation]
    J --> A[author: confirmation request, full review or owner handoff]
```

## State & Ownership (FULL)

| State | Owner (sole writer) | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Review body with `CHANGES_KIND` | the reviewer; written by `sw review run` / `record` via `_atomicWrite` | until the next validated run | replaced by each validated run | `review.md` |
| `confirming` and inherited `extended` in the progress payload | `record` | until the next validated run | recomputed by each `record` from the result it replaces | `review.md` footer |
| `wordingOnly`, `confirmation` | derived on read | one `sw` call | recomputed every call | none stored |

## Failure & Visibility (FULL)

| Component | Fails / dies mid-operation → | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| `_validateDesign` | a bad or repeated `CHANGES_KIND` | exit 3 `invalid_output`, review unchanged | yes | the author, from the error naming the line |
| `record` | crash before the atomic write | `review.md` unchanged, flag unchanged | yes | the author (exit status) |
| Progress reader | a `confirming` value other than `true`, or a record read by an older `sw` | `bad_design_progress` stop | yes, after fixing the record or using the matching `sw` | the author, from the JSON error |
| Confirmation run | reviewer raises new points or crashes | crash: exit 3, nothing recorded; unresolved: counted, checkpoint at or past the limit | yes | the author, and the owner at the checkpoint |

## Resource Bounds (FULL)

| Queue / buffer / cache / transfer | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Review output scanned for `CHANGES_KIND` | 2 MiB validated answer (`_maxAnswer`) | existing `output too large` | `review.timeout`, existing | unchanged, one line scan |
| Persisted record read | 4 MiB (`2 * _maxAnswer`) | existing `bad_design_progress` | none needed | unchanged |
| Extra review runs | one counted confirmation per wording-only result; each further unresolved confirmation counts toward the limit | owner checkpoint | `review.timeout`, existing | unchanged |

## Flow & State Gaps (FULL)

- **Partial completion:** a failed or invalid confirmation leaves `review.md` untouched (exit 3); the wording-only result and its `review` status stay, and the author can run it again.
- **Concurrent operations:** unchanged; one writer per change, atomic replace.
- **Stale data:** the author edits the design beyond the Required Changes while `confirmation: true` is reported. The verdict is void, the author requests a full review; that run is still flagged `confirming` because it followed a wording-only result, so an unresolved result at or past the limit stops at the checkpoint (the conservative outcome, C5).
- **Owner raises the limit:** a failed confirmation stays at `owner_checkpoint` while `scopeRound >= limit`; a limit above `scopeRound` reopens review as today, except after a scoped pass, where the inherited `extended` keeps the handoff whatever the limit.
- **Old record:** a payload without `confirming` reads as unset; a legacy record without a footer takes its round from `- **Round:**` (`cli/lib/src/review/design_progress.dart:220-227`) and has `confirming` unset.
- **Wording-only result after an owner choice:** the full review that follows a choice is never flagged `confirming`, so its wording-only result gets its own confirmation.
- **Restart mid-operation:** all state is re-read from `review.md` on every call.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why (harm nobody catches / expensive later) | Evidence that would change the call |
|---|---|---|---|
| Reviewer-owned `CHANGES_KIND` | yes | without it a behaviour change marked Moderate would skip the owner | none |
| Stored `confirming` flag | yes | without it a raised limit reopens a failed confirmation, against the existing owner-choice requirement | none |
| `CHANGES_KIND` validation | yes | a typo (`Wording`) would silently keep the checkpoint, or a stray line on `REVISE` would mislead the reader | none |
| Required `CHANGES_KIND` on every conditional approval | no | missing counts as `design`, the safe side | reviewers routinely omitting it, which would leave the fix unused |
| New owner choice `confirm` | no | the exception removes the checkpoint it would answer | an owner wanting a confirmation after a `design` checkpoint |
| CLI-injected confirmation instruction | no | the CLI cannot tell whether the design changed beyond the Required Changes | reviewers running full checklists on confirmation requests |

## Test plan notes

New tests drive `sw` through the existing isolated fixtures in `evals/review-routes/test_design_review.py` (both routes: `run` with the fake CLI and the subagent `record`), with complete review bodies that carry `CHANGES_KIND`, and keep the heading-less `CONDITIONAL` fixture as the unclassified case. Each asserts the `design-step` status, round, `confirmation`, the persisted verdict and whether the next review is refused; none reads documentation or measures time. Under the standing test rules, `assert_stopped` in `evals/review-routes/test_review_run.py` drops its elapsed-time assertion (the `invalid`/`output too large` outcome already shows the bound, not the 30 s deadline, stopped the run) and waits for the process to end under a generous hang guard that fails loudly; the flood fixture test drops its 0.5 s sleep and waits on the observable file sizes only. A failed or invalid confirmation followed by a successful retry is tested on both routes, after the existing scoped-pass retry test: the failed attempt leaves `review.md` byte for byte unchanged, so the retry still reports `confirmation: true` and keeps the inherited scoped-pass obligation.

This change edits `test_review_run.py` only for the new `CHANGES_KIND` tests and the `OutputBound` fix above. Two older tests there, `test_held_pipe_after_timely_exit_uses_reader_grace` and `test_timeout_stops_grandchild`, still use real five-second deadlines; they do not touch the checkpoint logic this change modifies, and moving them to an injected clock needs a clock seam in `sw`'s runner. That work is the planned M11 change `fix-ci-test-reliability` (`openspec/roadmap.md`, item 2: #348, #352, #357), and this change leaves them as they are (owner decision at the round 3 checkpoint).

## Risks / Trade-offs

- [A reviewer marks a behaviour change `wording`] → the instruction defines `wording` narrowly; the confirmation is still a reviewer run; the owner sees the Required Changes and `CHANGES_KIND` in `review.md`.
- [An older `sw` reads a record with `confirming`, or an older instruction runs with the new `sw`] → both fail closed (`bad_design_progress`, `no_owner_checkpoint`); recovery is `sw update` in the project for a stale schema or in-repo skill, and updating or removing a stale user-level skill for one that overrides the project's copy (D3).
- [One more run per wording-only result costs reviewer time] → bounded at one counted run; the alternative was an owner decision plus a full review.

## ADRs

- **In force, constraining this change:** 0007 (reviewer routes and fail-closed validation), 0044 (owner checkpoint).
- **To record during apply:** 0055 "A wording-only conditional approval gets one confirmation before the owner checkpoint", adds to 0044.
