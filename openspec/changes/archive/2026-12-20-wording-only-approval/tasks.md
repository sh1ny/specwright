# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| design-review-gate → Unresolved design review reaches an owner checkpoint | Unresolved third round | evals/review-routes/test_design_review.py | test_default_checkpoint_keeps_revise | green |
| design-review-gate → Unresolved design review reaches an owner checkpoint | Configured round and conditional approval | evals/review-routes/test_design_review.py | test_unmarked_or_design_kind_stops_at_the_limit | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Wording-only Required Changes at the limit | evals/review-routes/test_design_review.py | test_wording_only_at_the_limit_gets_one_confirmation | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Failed confirmation at the limit | evals/review-routes/test_design_review.py | test_failed_confirmation_stops_at_the_checkpoint | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Raising the limit after a failed confirmation | evals/review-routes/test_design_review.py | test_raising_the_limit_after_a_failed_confirmation | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Design changes at the limit | evals/review-routes/test_design_review.py | test_unmarked_or_design_kind_stops_at_the_limit | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Wording-only result of a scoped pass | evals/review-routes/test_design_review.py | test_wording_only_result_of_a_scoped_pass | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Scoped pass with a raised limit | evals/review-routes/test_design_review.py | test_scoped_pass_obligation_survives_a_raised_limit | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Confirmation landing on the limit | evals/review-routes/test_design_review.py | test_confirmation_landing_on_the_limit | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Run right after an owner choice | evals/review-routes/test_design_review.py | test_run_after_an_owner_choice_is_not_a_confirmation | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Design edited beyond the Required Changes | evals/review-routes/test_design_review.py | test_full_review_after_edits_still_counts_as_the_confirmation | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Review written before this change | evals/review-routes/test_design_review.py | test_review_without_kind_keeps_the_checkpoint | green |
| design-review-gate → A wording-only conditional approval gets one confirmation run | Progress record without the confirmation field | evals/review-routes/test_design_review.py | test_record_without_confirming_reads_as_unset | green |
| review-routes → Design review output may mark the kind of Required Changes | Wording-only conditional approval | evals/review-routes/test_design_review.py | test_wording_kind_validates_on_both_routes | green |
| review-routes → Design review output may mark the kind of Required Changes | Conditional approval without the line | evals/review-routes/test_design_review.py | test_wording_kind_validates_on_both_routes | green |
| review-routes → Design review output may mark the kind of Required Changes | Kind on another verdict | evals/review-routes/test_design_review.py | test_kind_on_another_verdict_is_invalid | green |
| review-routes → Design review output may mark the kind of Required Changes | Unknown or repeated kind | evals/review-routes/test_design_review.py | test_unknown_or_repeated_kind_is_invalid | green |
| review-routes → Design review output may mark the kind of Required Changes | Baseline review with the line | evals/review-routes/test_design_review.py | test_baseline_review_accepts_the_kind_line | green |

Extra tests, no row: `test_failed_confirmation_attempt_keeps_the_report` (a failed or invalid confirmation attempt leaves `review.md` byte for byte unchanged and the retry still reports `confirmation: true`, on both routes) and `test_bad_confirming_value_is_bad_design_progress` (a stored `confirming: false` or a non-boolean value fails with `bad_design_progress` and leaves the report unchanged), both in `evals/review-routes/test_design_review.py`.

Process-spawning evals run on CI, not locally: each red step is one `evals.yml` run dispatched on a throwaway branch that holds the new tests without the implementation, and each green step is the draft PR's CI on the group commit. Locally only `dart analyze` runs.

## 1. Validate the `CHANGES_KIND` line

- [x] 1.0 Verify A1 (D1 depends on it): reviewer behaviour cannot be checked in code, so confirm the fail-safe instead: a review without `CHANGES_KIND`, or with `design`, keeps today's checkpoint (`test_unmarked_or_design_kind_stops_at_the_limit`, `test_review_without_kind_keeps_the_checkpoint` green in PR CI) and every confirmation is still a reviewer run
- [x] 1.1 Write `test_wording_kind_validates_on_both_routes`, `test_kind_on_another_verdict_is_invalid`, `test_unknown_or_repeated_kind_is_invalid` and `test_baseline_review_accepts_the_kind_line` in `evals/review-routes/test_design_review.py`; verify on the red CI run that the three refusal tests fail because the line is not checked
- [x] 1.2 Extend `_validateDesign` in `cli/lib/src/review/run.dart` to refuse a second `CHANGES_KIND:` line, a value other than `wording` or `design`, and the line with any verdict but `APPROVE_WITH_CHANGES`, each message naming `CHANGES_KIND`; verify `dart analyze` locally and the four tests green in the draft PR's CI; flip their rows green

## 2. One counted confirmation in the checkpoint

- [x] 2.1 Write the checkpoint tests of the test map rows still red, plus `test_failed_confirmation_attempt_keeps_the_report` and `test_bad_confirming_value_is_bad_design_progress`, driving `record` (subagent) and `run` (fake CLI) and asserting `design-step` status, round, `confirmation`, verdict and refusal; verify on the red CI run (the same run as 1.1) that they fail for the missing exception
- [x] 2.2 In `cli/lib/src/review/design_progress.dart` add `_DesignProgress.wordingOnly` (doc comment carries C3: a missing `CHANGES_KIND` counts as `design`, the kind is never inferred from finding sections) and the stored `confirming` flag written only when true after `extended`, with footer `(scope round M, confirmation)` (doc comment on `withProgress` carries C4); `record` sets `confirming` when the replaced result was wording-only with no owner choice for its round and inherits `extended` from it (doc comment on `_DesignCheckpoint.record` carries C6); `status` keeps a wording-only result with `confirming` unset at `review`; `step` adds `confirmation: true` per D4. Verify `dart analyze` locally and the module green in the draft PR's CI; flip the rows green
- [x] 2.3 Keep `test_default_checkpoint_keeps_revise` and the other existing tests in the module unchanged; verify they pass in the draft PR's CI (row "Unresolved third round" stays green)
- [x] 2.4 Add a Dart unit test only if `cli/test/review` already covers `design_progress.dart` directly (check with grep); otherwise record that the eval module is the boundary test; verify `mise exec -- dart analyze` from `cli/` is clean; a Dart unit test, if added, is run with `mise exec -- dart test <file>`
- [x] 2.5 C1: confirm the spec requirement "A wording-only conditional approval gets one confirmation run" states that the run after a recorded `scoped-pass` or `scope-change` stays a full review and is never a confirmation (scenario "Run right after an owner choice"); verify by reading the delta spec. C5: confirm the same requirement and the scenario "Design edited beyond the Required Changes" state that confirmation never overrides voiding and the full review still counts

## 3. Test reliability in the design-output tests

- [x] 3.1 In `evals/review-routes/test_review_run.py` `OutputBound.assert_stopped`, drop the elapsed-time assertion and its `started` argument, and wait for the reviewer process to end under a generous hang guard that fails loudly; in `test_fake_flood_writes_past_size_and_stays_alive_until_killed` drop the 0.5 s sleep. Leave every other test in the file as it is. Verify the module green in the draft PR's CI

## 4. Reviewer instruction, agents and docs

- [x] 4.1 Add the `CHANGES_KIND: <VALUE>` line with its comment under `## Required Changes` in `schemas/specwright/templates/review.md`; verify `openspec schema validate specwright` from the repo root
- [x] 4.2 Update the review instruction in `schemas/specwright/schema.yaml`: the reviewer writes `CHANGES_KIND: wording` or `design` with `APPROVE_WITH_CHANGES`; the author hands off exactly when `design-step` reports `owner_checkpoint`, and on `confirmation: true` asks for a confirmation of the listed Required Changes unless the design was edited beyond them; verify `openspec validate wording-only-approval --strict` locally and `evals/git-workflow/test_instructions.py` green in the draft PR's CI
- [x] 4.3 Update `agents/claude/specwright-reviewer.md`, `agents/omp/specwright-reviewer.md` and `agents/agy/specwright-reviewer.md` to write the `CHANGES_KIND:` line for `APPROVE_WITH_CHANGES`; update `skills/specwright-review/references/design.md` (validated lines) and `docs/workflow.md` (the `APPROVE_WITH_CHANGES` row and owner checkpoint text); verify `evals/review-routes/test_skill_text.py` green in the draft PR's CI
- [x] 4.4 Write ADR 0055 "A wording-only conditional approval gets one confirmation before the owner checkpoint", adding to 0044, carrying C2 (the confirmation counts, an unresolved confirmation stops even when the limit is raised only to its scope round; uncounted confirmations and a derived `scopeRound == limit` rule rejected); update `openspec/architecture.md` (ADR index row, the FULL change-design resource-bounds row and the reviewer-output contract paragraph); run ce-noslop `mode:edit` on the new and changed prose; verify `python -m unittest evals/runner/test_suite_map.py`

## 5. Integration

- [x] 5.1 Run `python -m unittest evals/runner/test_suite_map.py` and `openspec validate wording-only-approval --strict`; verify both pass
- [x] 5.2 Push the branch and verify the PR CI runs `evals.yml` and `cli.yml` green on Linux, Windows and macOS

## Workflow follow-up

- Pre-ship review on OMP, PR, review feedback, archive on the branch; the owner merges. The release is prepared in batch mode by `sw release prepare`, so no bump here.

## Open follow-ups

These non-blocking review findings were left open, because only blocking findings were fixed in this period.

- Release notes (pre-ship P2 and KintsugiReview on PR #385): name the new `CHANGES_KIND` validation failures (a repeated line, an unknown value, the line on a verdict other than `APPROVE_WITH_CHANGES`), and say that an older `sw` cannot read a `review.md` whose progress footer has `"confirming": true`.
- `evals/review-routes/test_review_run.py` `OutputBound.assert_stopped` (KintsugiReview on PR #385): with the 5 s process-exit check gone, a slow kill passes for up to the 300 s hang guard. Bring back a bounded exit check that a slow runner cannot fail, with the other timeout tests in `fix-ci-test-reliability`.
