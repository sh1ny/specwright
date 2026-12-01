## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| The review input is built by Specwright, within a bound | Route without a shell | `evals/review-routes/test_review_run.py` | `test_prompt_embeds_code_and_store_diff` | green |
| The review input is built by Specwright, within a bound | Diff over the bound | `evals/review-routes/test_review_run.py` | `test_diff_over_bound_stops_before_reviewer` | green |
| The review input is built by Specwright, within a bound | External diff configured for an ordinary review | `evals/review-routes/test_review_run.py` | `test_preship_disables_external_diff_drivers` | green |
| The review input is built by Specwright, within a bound | External diff configured for a combined diff over the bound | `evals/review-routes/test_review_run.py` | `test_preship_rejects_combined_diff_over_bound_with_external_driver` | green |
| The review input is built by Specwright, within a bound | Text conversion configured for text and binary files | `evals/review-routes/test_review_run.py` | `test_archived_preship_disables_textconv` | green |

## 1. Guard pre-ship Git diff reads

- [x] 1.1 Add the code and store regression for text conversion and archived paths. Run it against the original `sw` and confirm preflight and review start the fixture converter.
- [x] 1.2 Disable Git text conversion in patch and path reads, including archive lookup. Run the new test against the rebuilt CLI and rerun the four existing test-map cases.
- [x] 1.3 Document the guard and binary behavior in the README and release notes. Verify C1 in the `review-routes` spec delta, validate the change with `openspec validate --strict`, and check the proposal with `sw release notes`.

## Workflow follow-up

- Archive on the PR branch after reviews and code CI pass. Verify the archive syncs the `review-routes` spec, then validate with OpenSpec.
