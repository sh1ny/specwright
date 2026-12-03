# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| Operators approve the Antigravity reviewer executable | The project orders agy without operator approval | `evals/review-routes/test_review_run.py` | `test_agy_without_approval_does_not_probe` | green |
| Operators approve the Antigravity reviewer executable | Project settings cannot approve agy | `evals/review-routes/test_review_run.py` | `test_project_executable_setting_does_not_approve_agy` | green |
| Antigravity launches the resolved executable outside reviewed workspaces | Approved agy runs without PATH lookup | `evals/review-routes/test_review_run.py` | `test_agy_uses_pinned_executable_with_alternative_on_path`, `test_agy_launches_resolved_symlink_target` | green |
| Antigravity launches the resolved executable outside reviewed workspaces | The approved path is invalid or inside a reviewed workspace | `evals/review-routes/test_review_run.py` | `test_bad_agy_executable_stops_other_routes`, `test_agy_executable_inside_workspace_never_probed`, `test_agy_executable_link_into_workspace_refused`, `test_agy_batch_executable_refused` | green |
| Antigravity launches the resolved executable outside reviewed workspaces | The approved executable is missing | `evals/review-routes/test_review_run.py` | `test_agy_missing_approved_executable_does_not_fall_back_to_path` | green |
| Antigravity can select a reviewer as the host | An existing reviewer CLI is available | `evals/review-routes/test_review_run.py` | `test_antigravity_runtime_selects_existing_route` | green |
| Antigravity can select a reviewer as the host | No reviewer CLI is available to Antigravity | `evals/review-routes/test_review_run.py` | `test_antigravity_runtime_falls_back` | green |
| Antigravity can select a reviewer as the host | Antigravity opts out of cross-model review | `evals/review-routes/test_review_run.py` | `test_antigravity_runtime_respects_cross_model_opt_out` | green |
| Antigravity can select a reviewer as the host | Antigravity is configured as a reviewer CLI | `evals/review-routes/test_review_run.py` | `test_agy_configured_model_selected` | green |
| Operators register custom reviewer commands outside the checkout | Configured route is selected | `evals/review-routes/test_review_settings.py` | `test_custom_route_selection_and_design` | green |
| Operators register custom reviewer commands outside the checkout | Custom route unavailable or current | `evals/review-routes/test_review_settings.py` | `test_custom_route_unavailable_or_current` | green |
| Operators register custom reviewer commands outside the checkout | Invalid or untrusted registration | `evals/review-routes/test_review_settings.py` | `test_invalid_operator_config_never_probes` | green |
| Operators register custom reviewer commands outside the checkout | Project attempts to alter a registered route | `evals/review-routes/test_review_settings.py` | `test_project_cannot_control_operator_route` | green |

## 1. Gate Antigravity review execution

- [x] 1.1 Record ADR 0052 (C1) and index the operator-approval boundary in the architecture.
- [x] 1.2 Add the operator approval and pinning route regressions. Confirm the new gate checks fail on the base binary.
- [x] 1.3 Check the pinned operator executable against the workspace roots (C2) and use it in both selection and run. Run the affected reviewer-route evals with the rebuilt binary and mark the test map green.
- [x] 1.4 Document the operator-only setting and how to locate Antigravity on Windows, macOS and Linux. Run the review skill checks, schema and change validation, and release-notes validation.

## Workflow follow-up

- After review and CI pass, archive and sync the spec on the PR branch. Do not merge.
