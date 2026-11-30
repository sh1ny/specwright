# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| review-routes: The review input is built by Specwright, within a bound | Route without a shell | `evals/review-routes/test_review_run.py` | `test_prompt_embeds_code_and_store_diff` | green |
| review-routes: The review input is built by Specwright, within a bound | Diff over the bound | `evals/review-routes/test_review_run.py` | `test_diff_over_bound_stops_before_reviewer` | green |
| review-routes: The review input is built by Specwright, within a bound | External diff configured for an ordinary review | `evals/review-routes/test_review_run.py` | `test_preship_disables_external_diff_drivers` | green |
| review-routes: The review input is built by Specwright, within a bound | External diff configured for a combined diff over the bound | `evals/review-routes/test_review_run.py` | `test_preship_rejects_combined_diff_over_bound_with_external_driver` | green |

## 1. Harden pre-ship diff reads

- [x] 1.1 Add the two regression cases and run them against the checkout's installed baseline `sw`. Confirm they fail on the pre-ship diff reads.
- [x] 1.2 Restore the two historical Git switches for C1 and update the README pre-ship entry. Run both new cases against a build of the fixed `sw` and mark their rows green.
- [x] 1.3 Rerun the two unchanged test-map cases plus `test_preflight_pins_both_diff_bases` and `test_antigravity_runtime_selects_existing_route` against the same build.
