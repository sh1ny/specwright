# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| review-routes → The agy route probes version, sign-in, and model | agy older than the verified version | evals/review-routes/test_review_run.py | test_agy_version_below_floor_skipped_and_refused | green |
| review-routes → The agy route probes version, sign-in, and model | agy is not signed in | evals/review-routes/test_review_run.py | test_agy_not_signed_in_skipped | green |
| review-routes → The agy route probes version, sign-in, and model | agy models returns empty stdout | evals/review-routes/test_review_run.py | test_agy_models_empty_stdout_skipped | green |
| review-routes → The agy route probes version, sign-in, and model | Configured agy model is absent | evals/review-routes/test_review_run.py | test_agy_missing_model_skipped | green |
| review-routes → The agy route probes version, sign-in, and model | Configured agy model is present | evals/review-routes/test_review_run.py | test_agy_configured_model_selected | green |
| review-routes → The agy route probes version, sign-in, and model | agy selects a non-Gemini model | evals/review-routes/test_review_run.py | test_agy_non_gemini_model_warns_and_runs | green |
| review-routes → The agy route sends stream-json input and fails closed on denied or empty results | Valid agy design review | evals/review-routes/test_review_run.py | test_agy_design_review_valid_and_receipt | green |
| review-routes → The agy route sends stream-json input and fails closed on denied or empty results | Valid agy pre-ship review with structured output | evals/review-routes/test_review_run.py | test_agy_preship_review_structured_output | green |
| review-routes → The agy route sends stream-json input and fails closed on denied or empty results | Permission-denied tool attempt followed by valid result | evals/review-routes/test_review_run.py | test_agy_permission_denied_tool_attempt_counted | green |
| review-routes → The agy route sends stream-json input and fails closed on denied or empty results | Unblocked non-read-only tool used during review | evals/review-routes/test_review_run.py | test_agy_unblocked_non_readonly_tool_stops_and_fails | green |
| review-routes → The agy route sends stream-json input and fails closed on denied or empty results | agy exits 0 with empty SUCCESS and denied_actions | evals/review-routes/test_review_run.py | test_agy_empty_success_and_denied_actions_invalid | green |
| review-routes → The agy route sends stream-json input and fails closed on denied or empty results | agy stream has no result event | evals/review-routes/test_review_run.py | test_agy_missing_result_event_invalid | green |
| review-routes → Reviewer routes are tried in the configured order | Claude Code with Codex installed | evals/review-routes/test_review_run.py | test_select_skips_runtime_takes_codex | green |
| review-routes → Reviewer routes are tried in the configured order | First route missing | evals/review-routes/test_review_run.py | test_select_missing_first_route_takes_omp | green |
| review-routes → Reviewer routes are tried in the configured order | No route available | evals/review-routes/test_review_run.py | test_select_none_available_is_subagent | green |
| review-routes → Reviewer routes are tried in the configured order | Cross-model reviews turned off | evals/review-routes/test_review_run.py | test_select_cross_model_false_no_probe | green |
| review-routes → Reviewer routes are tried in the configured order | Unknown route name | evals/review-routes/test_review_run.py | test_select_unknown_route_exits_1 | green |
| review-routes → Reviewer routes are tried in the configured order | Unset order does not select agy | evals/review-routes/test_review_run.py | test_select_unset_order_does_not_select_agy | green |
| review-routes → Reviewers run isolated and read-only | OMP review starts a fresh session | evals/review-routes/test_review_run.py | test_omp_fresh_session_dir | green |
| review-routes → Reviewers run isolated and read-only | Reviewer tries to write | evals/review-routes/test_review_run.py | test_agy_reviewer_tries_to_write_checkout_unchanged | green |
| review-routes → Reviewers run isolated and read-only | Codex on Windows with a sandbox setting | evals/review-routes/test_review_run.py | test_codex_windows_sandbox_forwarded | green |
| review-routes → Reviewers run isolated and read-only | Codex on Windows without a usable setting | evals/review-routes/test_review_run.py | test_codex_windows_sandbox_ignored_when_missing_or_unsafe | green |
| review-routes → Reviewers run isolated and read-only | Codex off Windows | evals/review-routes/test_review_run.py | test_codex_off_windows_ignores_sandbox | green |
| review-routes → Reviewers run isolated and read-only | agy isolation flags and deny settings | cli/test/review/agy_route_test.dart | agy command includes fixed isolation flags and deny settings | green |
| review-routes → The size bound applies to the answer | Large OMP event stream with a small answer | evals/review-routes/test_review_run.py | test_omp_large_stream_small_answer | green |
| review-routes → The size bound applies to the answer | OMP answer over the bound | evals/review-routes/test_review_run.py | test_omp_answer_over_bound | green |
| review-routes → The size bound applies to the answer | OMP stream without a final message | evals/review-routes/test_review_run.py | test_omp_stream_without_agent_end | green |
| review-routes → The size bound applies to the answer | Codex answer taken from the event stream | evals/review-routes/test_review_run.py | test_codex_answer_from_event_stream | green |
| review-routes → The size bound applies to the answer | Codex answer over the bound | evals/review-routes/test_review_run.py | test_codex_answer_over_bound | green |
| review-routes → The size bound applies to the answer | Codex stream without an answer | evals/review-routes/test_review_run.py | test_codex_stream_without_agent_message | green |
| review-routes → The size bound applies to the answer | agy answer over the bound | evals/review-routes/test_review_run.py | test_agy_answer_over_bound | green |
| review-routes → Reviewer output is bounded while the CLI runs | Output within the bounds | evals/review-routes/test_review_run.py | test_omp_large_stream_small_answer | green |
| review-routes → Reviewer output is bounded while the CLI runs | Runaway stdout | evals/review-routes/test_review_run.py | test_claude_runaway_stdout_stopped | green |
| review-routes → Reviewer output is bounded while the CLI runs | Runaway stderr | evals/review-routes/test_review_run.py | test_codex_runaway_stderr_stopped | green |
| review-routes → Reviewer output is bounded while the CLI runs | Codex event stream over the bound | evals/review-routes/test_review_run.py | test_codex_stream_over_bound_stopped | green |
| review-routes → Reviewer output is bounded while the CLI runs | Codex answer file over the bound | cli/test/review/routes_test.dart | codex command has --json and no output-last-message | green |
| review-routes → Each route's tools, features and extra flags are settings | OMP tool list from settings | cli/test/review/routes_test.dart | safe OMP replacement retains fixed controls and private policy | green |
| review-routes → Each route's tools, features and extra flags are settings | Extra Codex feature disabled | cli/test/review/routes_test.dart | extra disabling is additive and preserves the safe core | green |
| review-routes → Each route's tools, features and extra flags are settings | Extra flag passed | cli/test/review/routes_test.dart | harmless extra flags follow fixed controls and preserve prompt input | green |
| review-routes → Each route's tools, features and extra flags are settings | Key on the wrong route | cli/test/review/agy_route_test.dart | agy rejects tools and disable route keys | green |
| review-routes → Each route's tools, features and extra flags are settings | Wrong value type | cli/test/review/routes_test.dart | rejects non-list route settings | green |
| review-routes → A route setting that weakens isolation is refused | Shell tool for claude | cli/test/review/routes_test.dart | refuses unsafe claude tools | green |
| review-routes → A route setting that weakens isolation is refused | OMP write and memory tools | cli/test/review/routes_test.dart | refuses unsafe omp tools | green |
| review-routes → A route setting that weakens isolation is refused | Sandbox override in Codex args | cli/test/review/routes_test.dart | refuses unsafe codex args | green |
| review-routes → A route setting that weakens isolation is refused | Protected Codex key set through its parent table or quoting | cli/test/review/routes_test.dart | refuses protected codex -c keys | green |
| review-routes → A route setting that weakens isolation is refused | Flag Specwright sets itself | cli/test/review/routes_test.dart | refuses protected omp args | green |
| review-routes → A route setting that weakens isolation is refused | User-supplied OMP trusted module | cli/test/review/routes_test.dart | refuses omp --trusted-extension | green |
| review-routes → A route setting that weakens isolation is refused | Protected flag in agy args | cli/test/review/agy_route_test.dart | agy refuses all 28 protected flags | green |
| review-routes → Antigravity can select a reviewer as the host | An existing reviewer CLI is available | evals/review-routes/test_review_run.py | test_antigravity_runtime_selects_existing_route | green |
| review-routes → Antigravity can select a reviewer as the host | No reviewer CLI is available to Antigravity | evals/review-routes/test_review_run.py | test_antigravity_runtime_falls_back | green |
| review-routes → Antigravity can select a reviewer as the host | Antigravity opts out of cross-model review | evals/review-routes/test_review_run.py | test_antigravity_runtime_respects_cross_model_opt_out | green |
| review-routes → Antigravity can select a reviewer as the host | Antigravity is configured as a reviewer CLI | evals/review-routes/test_review_run.py | test_antigravity_configured_as_reviewer_route | green |

## 1. Route settings, version floor, and command builder

- [x] 1.1 Write failing Dart tests in `cli/test/review/agy_route_test.dart` for `agy` route settings (`args` only, rejecting `tools`/`disable`), all 28 refused flags, `agyVersionSupported` (`>= 1.5.21`), and `buildReviewCommand` (`--input-format stream-json`, `--output-format stream-json`, `--disable-slash-commands`, `--add-dir`, `--settings <file>` with 6 deny rules, `--json-schema`, `--model`, `--effort`, `<workDir>/agy-prompt.jsonl` stdin). Run `mise exec -- dart test test/review/agy_route_test.dart` from `cli/` and confirm red.
- [x] 1.2 Implement `agy` in `cli/lib/src/review/routes.dart` (adding `agyMinVersion` with C3 doc comment, `agyDefaultDeny`, `_routeNames`, `_routeKeys`, `_unsafeFlags['agy']`, `agyVersionSupported`, and `buildReviewCommand` `agy` case with C4 doc comment). Re-run `mise exec -- dart test test/review/agy_route_test.dart` and `test/review/routes_test.dart` and flip rows green.

## 2. Probing, stream-json execution, read-only tool gate, and receipts

- [x] 2.1 Verify A1 against the captured live `agy 1.5.21` `search_web` and `list_resources` stream (`F:\Temp\agy-net-mcp.out`): confirm `step_type == "tool"` and tool names at `step_update.tool_name` / `step_update.tool_info.name`.
- [x] 2.2 Add failing Dart tests in `cli/test/review/agy_route_test.dart` for `_defaultOrder` vs `_acceptedRoutes`, `_resolveAgyModels`, `_EventScanner` (`init.model`, `result`, `denied_actions`, `denied_attempts` on `Matches user-configured deny rule`, immediate throw on unblocked non-read-only tool step, unrecognised/non-terminal/non-deny-error tool steps), and `runReviewer` wrapping `_runNative` + `scanner.finish()` to exit 3 `invalid_output` with receipt (`process_group: unknown`, `disabled`, `denied_attempts`). Run `mise exec -- dart test test/review/agy_route_test.dart` and confirm red.
- [x] 2.3 Implement `agy` probing (`_agyFloorReason`, `_resolveAgyModels` with C1 doc comment), `_defaultOrder = ['codex', 'claude', 'omp']`, `_acceptedRoutes = ['codex', 'claude', 'omp', 'agy']`, non-Gemini warning, `_EventScanner` agy handling + tool gate, and `_makeReceipt` (`disabled: agyDefaultDeny`, `denied_attempts`) in `cli/lib/src/review/run.dart`. Re-run `mise exec -- dart test test/review/agy_route_test.dart` and confirm green.

## 3. Fake agy and review-routes evals

- [x] 3.1 Extend `evals/fakes/reviewcli.py` to support fake `agy` (`--version`, `models`, `stream-json` stdin/stdout, `FAKE_AGY_EVENTS`, `FAKE_AGY_MODELS`, `FAKE_AGY_MODELS_EXIT`, `FAKE_AGY_INIT_MODEL`, `FAKE_AGY_STRUCTURED`, `FAKE_AGY_DENIED_ACTIONS`, and write-attempt simulation). Rebuild `sw` (`mise run install-sw`).
- [x] 3.2 Add failing tests in `evals/review-routes/test_review_run.py` (updating `clean_path` to hide real `agy`, updating the `agy` runtime/unknown-route tests, and adding tests for all `red` scenarios in the Test map including "Reviewer tries to write" on `agy`, timeout, empty-SUCCESS/`denied_actions`, unblocked tool stop, `denied_attempts: 1`, and non-Gemini warning). Run `python -m unittest evals/review-routes/test_review_run.py` with `SPECWRIGHT_SW` and `SPECWRIGHT_REQUIRE_SW=1` and verify all pass; flip Test map rows green.

## 4. ADR 0048, architecture, skill, templates, README, and suite map

- [ ] 4.1 Write `docs/adr/0048-agy-reviewer-route-and-isolation-limits.md` (C2, amending ADR 0007 and ADR 0035) and update `openspec/architecture.md` (Components diagram, Reviewer routes boundary, ADR 0007/0035 rows, and ADR 0048 index row).
- [ ] 4.2 Update `skills/specwright-review/SKILL.md`, `templates/openspec/specwright.yaml`, `README.md`, `evals/review-routes/test_skill_text.py`, and `evals/suites.json` (for `cli/test/review/agy_route_test.dart` and `docs/adr/0048-agy-reviewer-route-and-isolation-limits.md`). Run `python -m unittest evals/review-routes/test_skill_text.py` and `python -m unittest evals/runner/test_suite_map.py`, and run `ce-noslop` on human-facing docs.
