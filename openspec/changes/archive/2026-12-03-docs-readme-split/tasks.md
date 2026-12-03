# Tasks

## Test map

Retargeted scenarios start `red`: the split removes the README text their test reads, and they turn green when the test reads the new page.

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| agent-delegation → Updated agent definitions need a new session | Update changes agent definitions | evals/git-workflow/test_instructions.py | test_install_report_requires_new_session_for_agents | green |
| agent-delegation → Updated agent definitions need a new session | Old session after update | evals/git-workflow/test_instructions.py | test_readme_probe_rejects_old_session | green |
| decision-making → The setting is documented where it is set | Fresh install | evals/git-workflow/test_decision_making.py | test_template_names_setting_and_values | green |
| decision-making → The setting is documented where it is set | Existing project updated | evals/git-workflow/test_decision_making.py | test_readme_documents_setting_default | green |
| eval-runner → The instructions say which suites to run when | Both files carry the rule | evals/runner/test_agent_instructions.py | test_agents_and_contributing_carry_the_rule | green |
| eval-runner → The instructions say which suites to run when | One file drops the rule | evals/runner/test_agent_instructions.py | test_a_file_without_the_rule_is_named | green |
| eval-runner → The instructions say which suites to run when | A file brings back a local suite run | evals/runner/test_agent_instructions.py | test_a_local_suite_run_is_named | green |
| install-update → The install guide holds the whole prompt | Prompt is the guide's first text block | evals/git-workflow/test_instructions.py | test_install_guide_prompt_is_first_text_block | green |
| install-update → The install guide holds the whole prompt | Another text block above the prompt | evals/git-workflow/test_instructions.py | test_text_block_above_prompt_is_named | green |
| install-update → The install guide holds the whole prompt | Prompt split or cut short | evals/git-workflow/test_instructions.py | test_cut_prompt_is_named | green |
| install-update → Install checks the OpenSpec version against the pin | Pinned version installed | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_step3_compares_with_downloaded_pin_before_step4 | green |
| install-update → Install checks the OpenSpec version against the pin | Newer patch release installed | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_mismatch_stops_before_any_write | green |
| install-update → Install checks the OpenSpec version against the pin | Pre-release of the pinned version installed | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_exact_match_counts_prerelease_as_mismatch | green |
| install-update → Install checks the OpenSpec version against the pin | Build of the pinned version installed | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_exact_match_counts_build_metadata_as_mismatch | green |
| install-update → Install checks the OpenSpec version against the pin | Version output has no version number | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_unreadable_version_stops | green |
| install-update → Install checks the OpenSpec version against the pin | Version token runs into other version characters | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_step3_run_on_token_is_unreadable | green |
| install-update → Install checks the OpenSpec version against the pin | Root check reads a run-on version token | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_step1_run_on_token_is_unreadable | green |
| install-update → Install checks the OpenSpec version against the pin | Downloaded copy has no pin file | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_missing_pin_file_stops | green |
| install-update → Install checks the OpenSpec version against the pin | Root check fails on an unpinned OpenSpec | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_step1_root_failure_on_unpinned_cli_names_pin_not_init | green |
| install-update → Install checks the OpenSpec version against the pin | OpenSpec missing | evals/git-workflow/test_instructions.py | TestOpenSpecPin.test_step1_missing_openspec_names_pinned_install | green |
| install-update → Public install commands name the pinned version | Commands match the pin | evals/git-workflow/test_instructions.py | test_install_commands_and_badge_match_pin | green |
| install-update → Public install commands name the pinned version | Pin bumped in one place only | evals/git-workflow/test_instructions.py | test_pin_drift_names_disagreeing_line | green |
| native-cli → Public guides run no retired script through bash or sh | A docs page runs a retired script | evals/git-workflow/test_skill_sw_calls.py | test_docs_page_bash_retired_script_fails | green |
| native-cli → Public guides run no retired script through bash or sh | A docs page gives a bare vcs command | evals/git-workflow/test_skill_sw_calls.py | test_docs_page_bare_vcs_fails | green |
| native-cli → Public guides run no retired script through bash or sh | A docs page says what replaced a script | evals/git-workflow/test_skill_sw_calls.py | test_docs_page_replacement_mention_passes | green |
| native-cli → Skills run sw directly | A skill step names sw | evals/git-workflow/test_skill_sw_calls.py | test_every_skill_command_starts_with_sw | green |
| native-cli → Skills run sw directly | The binary is not there | evals/git-workflow/test_skill_sw_calls.py | test_missing_binary_says_rerun_install | green |
| pr-evidence → Reviewer settings are read strictly everywhere | Double-quoted escape | evals/pr-pair/test_pr_pair.py | test_double_quoted_escape_stops_context | green |
| pr-evidence → Reviewer settings are read strictly everywhere | Single-quoted pattern | evals/pr-pair/test_pr_pair.py | test_readme_and_template_report_examples_pass_both_readers | red |
| pr-evidence → Reviewer settings are read strictly everywhere | A value problem keeps ship running | evals/pr-pair/test_pr_pair.py | test_value_problem_is_settings_problem_exit_0 | green |
| pr-evidence → Reviewer settings are read strictly everywhere | Settings guide examples pass the reader | evals/pr-pair/test_pr_pair.py | test_readme_and_template_report_examples_pass_both_readers | red |
| pr-script-runtime → Prerequisites are stated and checked at install | All prerequisites present | evals/git-workflow/test_instructions.py | test_install_checks_core_and_pr_prerequisites | green |
| pr-script-runtime → Prerequisites are stated and checked at install | git missing | evals/git-workflow/test_instructions.py | test_install_reports_git_missing | green |
| pr-script-runtime → Prerequisites are stated and checked at install | Python missing | evals/git-workflow/test_instructions.py | test_install_needs_no_python | green |
| pr-script-runtime → Prerequisites are stated and checked at install | gh missing | evals/git-workflow/test_instructions.py | test_install_reports_pr_workflow_not_ready | green |
| pr-script-runtime → Prerequisites are stated and checked at install | No bash or Python prerequisite in the docs | evals/git-workflow/test_instructions.py | test_docs_list_no_bash_or_python_prerequisite | green |

## 1. Split the README and retarget its readers

- [x] 1.1 Verify A2: run `gh pr view 321 --json state,mergedAt`. If #321 has merged, rebase this branch on `main` first and carry its Steps 6-7 and settings edits into the split. Verified by the recorded state.
- [x] 1.2 Write the new failing tests: the three first-text-block tests in `evals/git-workflow/test_instructions.py`; the three docs-page cases in `evals/git-workflow/test_skill_sw_calls.py`; a top-level `decision_making` key test and its failure case in `test_decision_making.py`; and a README install-location warning test (D2). Run each module and see them fail because the pages do not exist yet.
- [x] 1.3 Create `docs/install.md`, `workflow.md`, `settings.md`, `reference.md`, `packs.md`, `stores.md`, `evals.md` and `uninstall.md` and cut the README down to its D6 sections, copying the moved text rather than retyping it. Verified by an inventory showing no unplaced README line, and a byte comparison of the prompt against the base README (D7).
- [x] 1.4 Point every README reader in the D2 table at its new page, with assertions unchanged except the top-level-key fix: `test_instructions.py`, `test_decision_making.py`, `test_roadmap_autonomy.py`, `test_install_prompt_242.py`, `test_install_sw_warning.py`, `test_skill_sw_calls.py` (DOCS), `update/test_bootstrap.py`, `pr-pair/test_pr_pair.py`, `release/test_skill_text.py`, `runner/test_agent_instructions.py` (`LOCAL_RUN_FILES` and the fixture's parent directories) and `cli/test/finish/undo_plan_test.dart`. Verified by the text-only modules passing locally, the rest in PR CI; flip the test-map rows green.
- [x] 1.5 Update the eval fixtures and prompts (D5): `evals/git-workflow/fixtures.py` copies the install, uninstall and Stores pages to `docs/` and copies the settings template. In `evals.json`, the prompts name `docs/install.md` or `docs/uninstall.md`. Verified by the CI run of the git-workflow suite.
- [x] 1.6 Change the stale-tag eval to minimum 0.37.0 (D8) in `evals.json` (expected output and assertion), `grade.py`, `test_grade.py` and the `fixtures.py` docstring. Verified by `evals/git-workflow/test_grade.py` in PR CI (it builds git fixtures, so it does not run locally).
- [x] 1.7 Update `evals/suites.json` (D3) and run `python -m unittest evals/runner/test_suite_map.py`.
- [x] 1.8 Fix the README links in `CONTRIBUTING.md` and `openspec/architecture.md`. Verified by the D7 link check.
- [x] 1.9 C1 and C3: confirm both requirements are present in `specs/install-update/spec.md` (`openspec validate docs-readme-split --strict`). C2: add the doc comment on the `README.md` entry of `release.version_files` in `openspec/specwright.yaml`. C4: add the doc comment on `test_readme_minimum_release_is_0_37_0`. Verified by reading each destination.

## 2. Docs quality and links

- [x] 2.1 Edit the README and every new page in `mode:edit` with ce-noslop, keeping every fact, command, flag, config key, link and identifier, and leaving code blocks and the prompt untouched. Verified by a byte comparison of the prompt and by the step 1.4 tests still passing.
- [x] 2.2 Check that the README and the pages contain no emoji and none of the forbidden names. Resolve every relative link and fragment in the README, the new pages and the changed lines of `CONTRIBUTING.md` and `architecture.md` (D7). Verified by a script that reports zero misses.
- [x] 2.3 Update the proposal's Release Notes with the pull request number. Verified by `<sw> release notes --proposal openspec/changes/docs-readme-split/proposal.md`.

## Workflow follow-up

- Pre-ship review, then open the PR with the section map, and watch CI and reviews.
- Before reporting ready, check #321 again (A2) and rebase if it merged.
- Archive on the PR branch, then run `openspec validate`.
