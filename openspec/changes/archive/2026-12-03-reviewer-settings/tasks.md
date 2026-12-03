# Tasks

## Test map

`settings` = `evals/review-routes/test_review_settings.py`; `run` = `evals/review-routes/test_review_run.py`; `skill` = `evals/review-routes/test_skill_text.py`; `roadmap` = `evals/git-workflow/test_instructions.py`; `autonomy` = `evals/git-workflow/test_roadmap_autonomy.py`.

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| Custom registration | Configured route is selected | settings | `test_custom_route_selection_and_design` | green |
| Custom registration | Custom route unavailable or current | settings | `test_custom_route_unavailable_or_current` | green |
| Custom registration | Invalid or untrusted registration | settings | `test_invalid_operator_config_never_probes` | green |
| Custom registration | Project attempts to alter a registered route | settings | `test_project_cannot_control_operator_route` | green |
| Trusted inputs | Registered executable lives inside a reviewed repository | settings | `test_workspace_controlled_operator_paths_refused` | green |
| Trusted inputs | Registered interpreter script lives inside a reviewed repository | settings | `test_workspace_controlled_operator_paths_refused`, `test_symlinked_script_in_workspace_refused` | green |
| Trusted inputs | Workspace controls Codex profile or operator config | settings | `test_workspace_controlled_operator_paths_refused`, `test_workspace_codex_config_or_profile_refused` | green |
| Custom results | Custom reviewer reads the input | settings | `test_custom_preship_result_records_exact_heads` | green |
| Custom results | Custom design reviewer resolves relative paths | settings | `test_custom_route_selection_and_design` | green |
| Custom results | Custom reviewer formats | settings | `test_custom_route_selection_and_design`, `test_custom_preship_result_records_exact_heads` | green |
| Custom results | Custom reviewer returns a broken result | settings | `test_custom_failure_does_not_replace_review` | green |
| Codex config | Configured provider with automation settings | settings | `test_codex_projection_keeps_fixed_flags` | green |
| Codex config | A named profile changes the defaults | settings | `test_codex_projection_keeps_fixed_flags` | green |
| Codex config | Unusable opt-in configuration | settings | `test_codex_projection_refuses_unusable_config` | green |
| Codex config | Selected provider has unsupported fields | settings | `test_codex_projection_refuses_unusable_config` | green |
| Codex config | Opted-in Codex on Windows | settings | `test_codex_projection_keeps_fixed_flags` | green |
| Codex config | Project cannot opt in on its own | settings | `test_project_cannot_control_operator_route` | green |
| Selection | Claude Code with Codex installed | run | `test_select_skips_runtime_takes_codex` | green |
| Selection | First route missing | run | `test_select_missing_first_route_takes_omp` | green |
| Selection | No route available | run | `test_select_unset_order_does_not_select_agy` | green |
| Selection | Cross-model reviews turned off | run | `test_antigravity_runtime_respects_cross_model_opt_out` | green |
| Selection | Unknown route name | run | `test_select_unknown_route_exits_1` | green |
| Selection | Unset order does not select agy | settings | `test_custom_route_unavailable_or_current` | green |
| Selection | No installed fallback agent on Codex | skill | Existing stop rule and documented Codex fallback checked against the route instructions | n/a (agent instruction) |
| Built-in isolation | OMP review starts a fresh session | run | `test_omp_fresh_session_dir_per_run` | green |
| Built-in isolation | Reviewer tries to write | `evals/review-routes/trial.md` | Recorded native denied-write trials; defaults unchanged | green |
| Built-in isolation | Codex on Windows with a sandbox setting | run | `test_codex_windows_forwards_sandbox_only` | green |
| Built-in isolation | Codex on Windows without a usable setting | run | `test_codex_windows_no_usable_sandbox_adds_nothing` | green |
| Built-in isolation | Codex off Windows | run | `test_codex_off_windows_adds_no_sandbox` | green |
| Built-in isolation | agy isolation flags and deny settings | `cli/test/review/agy_route_test.dart` | Existing agy builder tests; no live agy | green |
| Limits command | Round limits unset | settings | `test_round_limits_default_and_custom` | green |
| Limits command | Round limits customized | settings | `test_round_limits_default_and_custom` | green |
| Limits command | Round limit has the wrong type or value | settings | `test_round_limits_refuse_invalid_values` | green |
| Pass per head | Clean review | run | Existing pre-ship record and gate cases | green |
| Pass per head | Blocking finding | skill | `test_escalate_at_configured_cap` | green |
| Pass per head | Fix after a blocking finding | skill | `test_fix_subject_and_preship_round_trailer` | green |
| Pass per head | Pre-ship fixes do not use up PR fix rounds | `evals/pr-pair/test_pr_pair.py` | Existing feedback-round tests | green |
| Pre-ship cap | Blocked after the second round | settings, skill | `test_round_limits_default_and_custom`, `test_escalate_at_configured_cap` | green |
| Pre-ship cap | New session after two rounds | run | `test_rounds_without_records_from_git` | green |
| Pre-ship cap | New session after reaching the configured cap | settings, skill | `test_round_limits_default_and_custom`, `test_escalate_at_configured_cap` | green |
| Pre-ship cap | Spec-only fix round | run, skill | `test_rounds_groups_spec_and_code_commits`, `test_clarification_amend_commit_and_rereview` | green |
| Pre-ship cap | Code and spec commits in the same round | run | `test_rounds_groups_spec_and_code_commits` | green |
| Pre-ship cap | Bad cap configuration | settings | `test_round_limits_refuse_invalid_values` | green |
| Spec clarifications | Contradictory wording | skill | `test_clarification_amend_commit_and_rereview` | green |
| Spec clarifications | Edit would change behaviour | skill | `test_behaviour_change_asks_user` | green |
| Spec clarifications | Approved behaviour change | skill | `test_behaviour_change_follows_drift_rule` | green |
| Baseline cap | Two consecutive revise verdicts | settings, roadmap | `test_round_limits_default_and_custom`, `test_roadmap_review_escalates_at_configured_cap` | green |
| Baseline cap | Configured consecutive revise cap | settings, roadmap | `test_round_limits_default_and_custom`, `test_roadmap_review_escalates_at_configured_cap` | green |
| Baseline cap | Bad baseline cap configuration | settings | `test_round_limits_refuse_invalid_values` | green |
| Baseline cap | Edit after a passing verdict | roadmap | `test_baseline_edit_after_pass_reruns_review` | green |
| Autonomous baseline | Round 1 findings kept when round 2 replaces the file | autonomy | `test_findings_copied_before_next_round` | green |
| Autonomous baseline | Two consecutive revise verdicts in autonomous mode | autonomy | `test_autonomous_escalation_stops` | green |
| Autonomous baseline | Configured cap reached in autonomous mode | settings, autonomy | `test_round_limits_default_and_custom`, `test_autonomous_escalation_stops` | green |

## 1. Native review settings and routes

- [x] 1.1 Verify A1 with the installed Codex CLI against a disposable loopback provider. Record the observed endpoint, model, and synthetic auth match in the reviewer trial.
- [x] 1.2 Add failing executable-fixture tests for trusted custom commands, Codex config reuse and refusal, review limits, and grouping fix/amendment trailers.
- [x] 1.3 Implement custom command registration, path checks, the bounded review adapter, the Codex projection and the CLI round limits. Verify the focused tests pass and OMP still uses `read,grep,glob` on its default route.

## 2. Review workflows and documentation

- [x] 2.1 Update the pre-ship and baseline workflow evals and observe the failure before changing the instructions.
- [x] 2.2 Apply the configurable caps and decision order in the skills and schema. Verify the capability deltas, the matching evals, and the schema.
- [x] 2.3 Record ADR 0049 and update the architecture, README and settings template. Check the suite map and release notes; leave version and release automation unchanged.
