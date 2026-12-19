# Tasks

## Test map

`run` = `evals/review-routes/test_review_run.py`; `probe` = `cli/test/review/route_probe_test.dart` (new; drives `select` through the D6 probe-runner seam and the reason formatter, no sleeping fakes); `routes` = `cli/test/review/routes_test.dart`.

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| review-routes → Reviewer routes are tried in the configured order | Claude Code with Codex installed | run | test_select_skips_runtime_takes_codex | green |
| review-routes → Reviewer routes are tried in the configured order | First route missing | run | test_select_missing_first_route_takes_omp | green |
| review-routes → Reviewer routes are tried in the configured order | No route available | run | test_select_none_available_is_subagent | green |
| review-routes → Reviewer routes are tried in the configured order | Cross-model reviews turned off | run | test_select_cross_model_false_no_probe | green |
| review-routes → Reviewer routes are tried in the configured order | Unknown route name | run | test_select_unknown_route_exits_1 | green |
| review-routes → Reviewer routes are tried in the configured order | Unset order does not select agy | run | test_select_unset_order_does_not_select_agy | green |
| review-routes → Reviewer routes are tried in the configured order | No installed fallback agent on Codex | `evals/review-routes/test_skill_text.py` | test_fail_closed_no_fallthrough | green |
| review-routes → Only absent routes fall back to the subagent | The only other route fails its probe | run | test_select_only_other_route_failing_is_reviewer_unavailable | green |
| review-routes → A route passed over is named in a warning | A failed route falls back to a later ordered route | run | test_select_failed_probe_moves_on_with_warning | green |
| review-routes → A route passed over is named in a warning | Several failed routes ahead of agy with a non-Gemini model | run | test_select_warning_orders_failed_routes_before_agy_warning | green |
| review-routes → Other probe line refusals stop selection | A probe line refused for an unsafe batch character | run | test_unsafe_character_in_a_batch_probe_stays_internal_error | green |
| review-routes → Other probe line refusals stop selection | A probe line that cannot be represented | run | test_nul_in_models_find_argument_is_not_utf8 | green |
| review-routes → A route passed over is named in a warning | A saved selection with a warning | run | test_saved_selection_warning_stays_out_of_run | green |
| review-routes → An OMP model that cannot be resolved makes OMP unavailable | Configured role exists | run | test_omp_role_passed_as_model | green |
| review-routes → An OMP model that cannot be resolved makes OMP unavailable | Unknown role | run | test_omp_unknown_role_falls_to_next | green |
| review-routes → An OMP model that cannot be resolved makes OMP unavailable | Unknown model with no later route | run | test_omp_unknown_model_alone_is_reviewer_unavailable | green |
| review-routes → Antigravity can select a reviewer as the host | An existing reviewer CLI is available | run | test_antigravity_runtime_selects_existing_route | green |
| review-routes → Antigravity can select a reviewer as the host | No reviewer CLI is available to Antigravity | run | test_antigravity_runtime_falls_back | green |
| review-routes → Antigravity can select a reviewer as the host | Antigravity opts out of cross-model review | run | test_antigravity_runtime_respects_cross_model_opt_out | green |
| review-routes → Antigravity can select a reviewer as the host | Antigravity is configured as a reviewer CLI | run | test_agy_configured_model_selected | green |
| review-routes → Antigravity can select a reviewer as the host | The other reviewer CLI is installed but unusable | probe | antigravity host: an unusable omp stops with reviewer_unavailable | green |
| review-routes → Reviewer output is bounded while the CLI runs | Output within the bounds | run | test_omp_stream_within_bounds_passes | green |
| review-routes → Reviewer output is bounded while the CLI runs | Runaway stdout | run | test_claude_stdout_flood_stopped_nothing_written | green |
| review-routes → Reviewer output is bounded while the CLI runs | Runaway stderr | run | test_codex_stderr_flood_stopped_review_unchanged | green |
| review-routes → Reviewer output is bounded while the CLI runs | Codex event stream over the bound | run | test_codex_event_stream_flood_stopped | green |
| review-routes → Reviewer output is bounded while the CLI runs | Codex answer file over the bound | run | test_codex_command_line_has_json_and_no_answer_file | green |
| review-routes → Model probes outlast a model catalog refresh | A slow model catalog refresh | probe | a 12 s models find is waited for and omp selected | green |
| review-routes → Model probes outlast a model catalog refresh | A model probe past its deadline | probe | a models find past 60 s names the deadline, never exited 127 | green |
| review-routes → Probe failures name their cause | A model probe that exits non-zero with stderr | run | test_omp_models_find_failure_names_stderr_and_path | green |
| review-routes → Probe failures name their cause | A launch helper that cannot start | probe | a helper start error reads could not start, no exit code | green |
| review-routes → Probe failures name their cause | A probe target the launch helper cannot start | run | test_omp_target_the_helper_cannot_start_shows_the_start_error | green |
| review-routes → Probe failures name their cause | A launch diagnostic longer than the cut | probe | a 1,000-character path keeps exited 127 and both ends of the helper line | green |
| review-routes → Probe failures name their cause | A probe that exits 127 itself | run | test_omp_probe_exiting_127_itself_names_its_stderr | green |
| review-routes → Probe failures name their cause | A probe exits but a descendant holds its output open | probe | a held pipe after exit 0 rejects the model list | green |
| review-routes → Probes receive the environment sw received | Git Bash temp directory form | run | test_probes_receive_posix_tmpdir_unchanged | green |
| review-routes → Route probe output is bounded | A model probe floods stdout with no later route | run | test_omp_models_find_flood_alone_is_reviewer_unavailable | green |
| review-routes → An explicit run keeps its version-floor stop on a failed probe | An explicit omp run whose version probe floods stdout | run | test_explicit_omp_version_flood_is_omp_too_old | green |
| review-routes → An explicit run keeps its version-floor stop on a failed probe | An explicit omp run whose launch helper cannot start | probe | explicit omp run: a helper start error is omp_too_old with could not start | green |
| review-routes → Every variable field of a skip reason is bounded | A short stderr line | probe | a short stderr line ends the reason | green |
| review-routes → Every variable field of a skip reason is bounded | A long stderr line with control characters | probe | a long stderr line is cut to 200 with control characters replaced | green |
| review-routes → Every variable field of a skip reason is bounded | A long configured role that is not found | run | test_long_role_matching_only_its_display_form_is_not_found | green |
| review-routes → Every variable field of a skip reason is bounded | A long configured role that exists | run | test_long_role_present_in_the_role_map_is_selected | green |
| review-routes → Every variable field of a skip reason is bounded | A long path and a long stderr line | probe | a long path and a long stderr line keep exited 3 | green |
| review-routes → A version-floor reason names the parsed version | A version past the cut | run | test_omp_version_after_a_long_banner_names_the_version | green |
| review-routes → A version-floor reason names the parsed version | An oversized version line | probe | an oversized version line is cut and ends with the floor | green |
| review-routes → A version-floor reason names the parsed version | An oversized parsed version | probe | an oversized parsed version is cut and ends with the floor | green |
| review-routes → Malformed model probe answers are named, not read as a missing model | models find answers with an object instead of a list | run | test_omp_models_find_object_answer_is_named | green |
| review-routes → Malformed model probe answers are named, not read as a missing model | A well-formed role map without the role | run | test_omp_unknown_role_falls_to_next | green |
| review-routes → Malformed model probe answers are named, not read as a missing model | A role answer that is not a role map | run | test_omp_role_answer_without_a_role_map_is_named | green |
| native-cli → sw reports its version and interface version | Version report of a CI build | `evals/cli/test_sw_version.py` | test_version_json_reports_version_and_interface | green |
| native-cli → sw reports its version and interface version | Unknown command or flag | `evals/cli/test_sw_version.py` | test_unknown_command_or_flag_prints_usage_and_exits_2 | green |
| native-cli → Skills check the project version before running sw | VERSION is not a version | `evals/git-workflow/test_skill_sw_calls.py` | test_skills_validate_version_before_building_path | green |
| native-cli → Skills check the project version before running sw | The version probe hangs or floods | `evals/git-workflow/test_skill_sw_calls.py` | test_probe_has_10_second_timeout_and_one_object | green |
| native-cli → Skills check the project version before running sw | An older project with newer skills | `evals/cli/test_skill_probe.py` | test_older_project_with_newer_skills_stops | green |
| native-cli → Long Windows arguments reach native tools whole | A 20,000-character argument on Windows | `evals/pr-pair/test_as_shim.py` | test_long_argument_reaches_fenced_tool_on_windows | green |
| native-cli → Long Windows arguments reach native tools whole | Over the Windows command-line limit | `cli/test/resolved_line_test.dart` | a started line over 32,766 units is refused | green |
| native-cli → Long Windows arguments reach native tools whole | The last accepted and first refused lengths | `cli/test/resolved_line_test.dart` | 32,766 units start, 32,767 are refused | green |
| native-cli → Long Windows arguments reach native tools whole | Under the limit alone, over it behind the helper | `cli/test/bounded_run_test.dart` | windows: a helper line over the limit is a failed helper start | green |
| native-cli → Long Windows arguments reach native tools whole | A batch launch behind the helper | `cli/test/launch_test.dart` | windows: the raw cmd.exe line fits but the helper line does not | green |
| native-cli → Long Windows arguments reach native tools whole | An inherited batch launch through the identity fence | `evals/pr-pair/test_as_shim.py` | test_inherited_batch_line_over_the_limit_exits_2 | green |
| native-cli → Long Windows arguments reach native tools whole | A reviewer run behind the helper | run | test_reviewer_line_over_the_limit_behind_the_helper | green |
| native-cli → Long Windows arguments reach native tools whole | A reviewer line of exactly 32,767 units | run | test_reviewer_line_of_32767_units | green |
| native-cli → Long Windows arguments reach native tools whole | A base-branch read behind the helper | run | test_remote_base_probe_behind_the_helper_is_no_base | green |
| native-cli → Long Windows arguments reach native tools whole | A reviewer argument that cannot be represented | run | test_nul_in_reviewer_argument_is_not_utf8 | green |
| native-cli → Long Windows arguments reach native tools whole | An explicit omp run whose version probe is over the limit | routes | test_omp_version_probe_over_the_limit_is_not_utf8 | green |
| native-cli → Long Windows arguments reach native tools whole | An explicit omp run whose resolved version probe is exactly at the limit | routes | test_omp_version_probe_of_32767_units_is_omp_too_old | green |
| native-cli → Long Windows arguments reach native tools whole | An explicit omp run whose batch version probe is over the limit | routes | test_omp_cmd_version_probe_raw_line_is_omp_too_old | green |
| native-cli → Long Windows arguments reach native tools whole | A line of exactly 32,767 units before lookup | `cli/test/launch_test.dart` | windows: 32,767 units to a .cmd over the batch cap is unsafe | green |
| native-cli → Long Windows arguments reach native tools whole | A line of exactly 32,767 units that resolves shorter | `cli/test/launch_test.dart` | windows: 32,767 units as given, resolving shorter, start | green |
| native-cli → Long Windows arguments reach native tools whole | A review's Git read over the limit | run | test_git_read_over_the_limit_is_not_utf8 | green |
| native-cli → Long Windows arguments reach native tools whole | A review's Git read the old checks admitted | run | test_git_read_of_32767_units_is_a_failed_start | green |
| native-cli → Long Windows arguments reach native tools whole | A review's Git read through a batch shim over the limit | run | test_git_cmd_raw_line_over_the_limit_is_not_a_repo | green |
| native-cli → Long Windows arguments reach native tools whole | A route probe through a batch shim over its limit | routes | windows: omp.cmd probe over the batch cap skips the route | green |
| native-cli → Long Windows arguments reach native tools whole | A route probe behind the helper | routes | windows: models find over the limit falls through | green |

## 1. Settle the assumptions and record the decision

- [x] 1.1 Verify A1, A2 and A3 (they back D4): time `omp models find <configured model> --json` with a warm catalog and a forced catalog fetch (`omp models refresh`, which leaves OMP's cache in place for other agents), and compare with the incident's recorded timings. Record the times in the commit body. A refresh over 60 s, or a retry that clears a stale catalog, is design drift: stop and amend D4 under the drift rule. Verify: the commit body holds both times.
- [x] 1.2 Write ADR 0054 "An unusable reviewer route stops selection" in `docs/adr/`, carrying C2: the D1/D2 rule, D3's warning, D8's interface 4, superseding the part of 0007's first Decision bullet that sends selection on to the subagent after a probe failure and 0042's interface number (not its mechanism). Mark 0007 and 0042 superseded in part, and update the architecture index rows for `specwright-review` + `sw review`, the `sw` native CLI and 0042. Verify: `python -m unittest evals/runner/test_suite_map.py` passes and the ADR index test in PR CI.

## 2. Probe runner, deadlines and failure reasons

- [x] 2.1 Write the failing `probe` tests (rows marked `probe`) and the red `run` rows of "Probe failures name their cause", "Route probe output is bounded", "Every variable field of a skip reason is bounded", "A version-floor reason names the parsed version" and "Malformed model probe answers are named", replacing `test_omp_models_find_failure_reports_only_the_exit_status`. Extend `evals/fakes/reviewcli.py` with `FAKE_OMP_FIND_STDERR`, `FAKE_OMP_FIND_FLOOD_STDOUT`, `FAKE_U_VERSION_FLOOD_STDOUT` and an env-log of `TMPDIR`, documented in its header. Verify: `mise exec -- dart test test/review/route_probe_test.dart` fails for the missing behaviour; the `run` rows fail in PR CI for the right reason.
- [x] 2.2 Add the D6 probe-runner seam and the D4 deadlines (`_versionProbeTimeout` 10 s, `_modelProbeTimeout` 60 s) in `cli/lib/src/review/run.dart`; write C3 as the doc comment on `_modelProbeTimeout`. Verify: the two deadline rows of `probe` pass and C3 reads at its destination.
- [x] 2.3 Add the D5 formatter (`probe failed: <probe> (<path>): <cause>`, path 120 and probe text, start error or model name 200 with middle cut and control characters replaced, cause never cut; thrown refusals untouched), the 1 MiB probe stream bound, the malformed-answer reasons and the version-floor reason; probes inherit the environment `sw` received. Verify: every red row of group 2 turns green (`probe` locally, `run` in PR CI); flip them green. C1 and C4 read in the spec as written.

## 3. Unusable routes stop selection, with a warning on fallback

- [x] 3.1 Write the failing tests for the red rows of "Reviewer routes are tried in the configured order", "Other probe line refusals stop selection", "A route passed over is named in a warning", "Only absent routes fall back to the subagent", "An OMP model that cannot be resolved", "Antigravity can select a reviewer as the host", "An explicit run keeps its version-floor stop" and the red `routes` rows of "Long Windows arguments reach native tools whole". Verify: they fail in PR CI (and the `probe` and `routes` rows locally) for the right reason.
- [x] 3.2 Implement D1–D3 in `_select`: classify absent vs unusable where skipped, stop with `reviewer_unavailable` (exit 1, `skipped`) when no route is left and one was unusable, build the ordered `warning` clauses ahead of the agy non-Gemini warning, keep non-length refusals as `not_utf8` and `internal_error` (C6), keep C5's two Windows outcomes, keep the explicit-run `omp_too_old`/`agy_too_old` stop for every returned failed `--version` result, and leave `run`'s own warning and receipt as before (C7). Verify: the red rows of 3.1 turn green; flip them green. C5, C6 and C7 read in the specs as written.
- [x] 3.3 Update `skills/specwright-review/references/routes.md`: on `reviewer_unavailable` stop and show its message and skipped reasons, never dispatch the subagent; show a selection `warning` to the user and in the report. Update the skill text tests in `evals/review-routes/test_skill_text.py` first (red), then the reference. Verify: the test module passes in PR CI.
- [x] 3.4 Re-run the green rows of the three MODIFIED review-routes requirements. Verify: `evals/review-routes/test_review_run.py` and `test_skill_text.py` pass in PR CI.

## 4. Interface 4

- [x] 4.1 Update `evals/cli/test_sw_version.py`, `evals/cli/test_sw_interface_pin.py`, `evals/cli/test_skill_probe.py` and `evals/git-workflow/test_skill_sw_calls.py` to interface 4 (red), keeping every `update interface 3` assertion unchanged. Verify: they fail in PR CI for the interface number only.
- [x] 4.2 Set `interfaceVersion = 4` in `cli/lib/src/commands/version.dart` (not `updateInterface`) and change the `interface 3` line of every `skills/*/SKILL.md` to `interface 4`, with older projects named as reporting interface 3, 2 or 1. Update `cli/test/version_test.dart` and any fake `sw` that reports the binary interface. Verify: `mise exec -- dart test test/version_test.dart` passes locally; the rows of 4.1 turn green in PR CI; flip them green.
- [x] 4.3 Re-run the green native-cli rows. Verify: the listed tests pass in PR CI on Linux, Windows and macOS.

## 5. Documentation and release notes

- [ ] 5.1 Update the reviewer-route how-to docs: a configured route that fails its check now stops selection with each reason unless a later ordered route passes, which then runs with a warning; model probes wait up to 60 s. Generic how-to only. Verify: `evals/cli/test_documents.py` passes in PR CI.
- [ ] 5.2 Replace the `(#PR)` placeholders in the proposal's `## Release Notes` with the pull request number once it exists. Verify: `<sw> release notes --proposal openspec/changes/omp-probe-git-bash/proposal.md` exits 0.
- [ ] 5.3 Run `python -m unittest evals/runner/test_suite_map.py` after the new test file is tracked, adding `cli/test/review/route_probe_test.dart` to `evals/suites.json` if no rule covers it. Verify: it passes.

## Workflow follow-up

- Pre-ship review on OMP (`--route omp`, Astra), then ship the PR, request `@codex review`, and watch until ready to merge. The owner merges.
- Archive after merge with `opsx:archive`.
