# Proposal

## Why

A FULL design review that returns `APPROVE_WITH_CHANGES` with wording-only Required Changes cannot be closed cheaply once the round limit is reached (#383). Only a reviewer run may set `CHANGES_APPLIED: yes`, but that run counts as one more round, so `sw review design-step` reports an owner checkpoint first. After the owner picks a scoped pass, the next run must be a full review and may not confirm Required Changes. A full review can raise new wording points, so the cycle repeats: in one recent bugfix, rounds 8 to 10 each cost an owner decision and a full review after the design was already approved.

This is a bug fix outside the M11 scope; it serves no milestone exit criterion.

## What Changes

- The design review template and reviewer instruction gain one optional machine-readable line for `APPROVE_WITH_CHANGES`: `CHANGES_KIND: wording` when every Required Change only rewords the artifacts and there is no open Critical finding, `CHANGES_KIND: design` otherwise. The output check refuses a second line, another value, or the line with another verdict.
- A wording-only result (`APPROVE_WITH_CHANGES`, `CHANGES_APPLIED: no`, `CHANGES_KIND: wording`) no longer stops at the owner checkpoint at or past the round limit, or right after a scoped pass, unless the run that wrote it was itself a confirmation. `design-step` reports `review` with `confirmation: true`, and the next run confirms the listed Required Changes.
- That confirmation counts as a round like any other run and carries the handoff rule of the run it confirms. If it leaves the review unresolved at or past the limit, or after a scoped pass, the owner checkpoint applies as today; raising the limit only to the current round does not reopen it.
- `REVISE`, an `APPROVE_WITH_CHANGES` marked `design`, and one with no `CHANGES_KIND` line (every review written before this change) still count toward the limit and still stop at the owner checkpoint.
- The owner choices (`scoped-pass`, `scope-change`, `stop`) and the full-review rule for the run right after a recorded choice stay as they are. Design edits beyond the Required Changes still void the verdict and need a full review, whatever `design-step` reports.
- The progress record notes when the latest run was a confirmation, with one optional field; records without it read as before.
- Two existing design-output tests stop asserting elapsed time, and their flood fixture stops sleeping, under the project's rule that tests must not fail on a slow runner.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `design-review-gate`: a reviewer-marked wording-only conditional approval gets one confirmation run before the owner checkpoint.
- `review-routes`: design review output may carry one `CHANGES_KIND:` line, validated on every route.

## Impact

`cli/lib/src/review/design_progress.dart` (checkpoint status, progress record, `design-step` output), `_validateDesign` in `cli/lib/src/review/run.dart`, `evals/review-routes/test_design_review.py` and `test_review_run.py`, the review instruction in `schemas/specwright/schema.yaml`, the review template, the three `specwright-reviewer` agent files, the design-review reference of `specwright-review`, `docs/workflow.md`, `openspec/architecture.md` and a new ADR. No new setting, no new owner choice, no new command or option; `design-step` output gains one field. A project is supported when its installed schema and skills come from the same Specwright version as its `sw`.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: One additional counted confirmation instead of a new owner choice

- **Choice:** A wording-only conditional approval at the round limit, or right after a scoped pass, gets one confirmation run instead of the owner checkpoint; the run counts, and a failed confirmation stops at the checkpoint as before.
- **Rejected:** A new owner choice that allows a Required Changes confirmation after a checkpoint (each wording fix would still cost one owner decision, which is the cost #383 reports); not counting confirmation runs (a confirmation that keeps finding new wording points would loop without limit).
- **Reversal cost:** low
- **Important:** yes, changes behaviour users see.
- **Chosen by:** agent (the owner handed the choice back: "Pick the design ... in your design and say why")

### S2: The reviewer marks Required Changes as wording or design

- **Choice:** A new optional `CHANGES_KIND: wording | design` line, set by the reviewer; only `wording` makes a result eligible, and a missing line keeps the checkpoint.
- **Rejected:** Inferring "wording only" from an empty Critical section (a Moderate finding can require a behaviour change, and free-text sections cannot be parsed reliably); a required line for every review (older reviews and reviewers without it would fail validation).
- **Reversal cost:** low
- **Important:** yes, binds the review output format.
- **Chosen by:** agent (handed back as above)

## Release Notes

A conditional design approval whose Required Changes the reviewer marks as wording only can now be confirmed without another owner checkpoint.

### Fixed

- `sw review design-step` no longer stops at the owner checkpoint for an `APPROVE_WITH_CHANGES` result the reviewer marks `CHANGES_KIND: wording`: the next run confirms the Required Changes, and only a failed confirmation stops there (#383).
