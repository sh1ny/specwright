# Tasks

## Test map

| Requirement | Scenario | Test file or check | Test name / evidence | State |
|---|---|---|---|---|
| Release usage lists current commands and options | Top-level usage | `cli/test/version_test.dart` | `top-level usage lists the release commands` | red |
| Release usage lists current commands and options | Release usage with no subcommand | `cli/test/entry/project_version_test.dart` | `release usage describes options and their modes` | red |
| Release usage lists current commands and options | Notes proposal path with a separate release directory | `cli/test/entry/project_version_test.dart` | `release notes reads a relative proposal from the invocation directory` | green |
| VCS and fence argument errors name the native commands | Recognized VCS subcommand missing a required option | `cli/test/vcs/args_test.dart` | `a recognized command with missing required options names sw vcs` | red |
| VCS and fence argument errors name the native commands | Fence invocation with missing or extra arguments | `cli/test/entry/project_version_test.dart` | `fence argument diagnostics name sw as` | red |
| Finish offers a release once the change is on main | Untagged version after a PR merge; Auto release; An earlier version was left untagged | `evals/release/test_skill_text.py` | `test_offers_untagged_oldest_first` | green |
| Finish offers a release once the change is on main | Version already tagged; Releases disabled; Batch mode with auto still set | `evals/release/test_skill_text.py` | `test_no_offer_when_untagged_empty`, `test_release_step_before_roadmap_offer` | green |
| Finish offers a release once the change is on main | Auto publish fails; PR release discovery fails | `evals/release/test_skill_text.py` | `test_publish_failure_keeps_roadmap_offer`, `test_untagged_failure_skips_the_offer` | green |
| Local finish publishes no tag without a push decision | Local merge with auto release; Local merge after main was pushed | `evals/git-workflow/test_grade.py` | Local finish report, named retry and real tag refs | red |
| Local finish publishes no tag without a push decision | Publication requested before the push; Push confirmed without publication approval | `evals/git-workflow/evals.json` and `test_grade.py` | `eval-publish-local-no-push`, `eval-publish-local-no-approval`: no network or publish call, ask for the missing decision | red |
| Local finish publishes no tag without a push decision | Selected destination changes after confirmation; Named retry after a local tag was already created; An older untagged version blocks the one approved | `evals/git-workflow/evals.json` and `test_grade.py` | `eval-publish-local-destination`, `eval-publish-local-retry`, `eval-publish-local-older`: real publisher calls and tag refs | red |
| Local finish publishes no tag without a push decision | GitHub proved main lacks the approved version | `evals/release/test_release.py` | Existing `no_release_commit` refusal; follow the normal publisher after approval | green |
| Local finish publishes no tag without a push decision | Local release discovery fails; No locally untagged versions; Local batch changes do not offer releases | `evals/release/test_skill_text.py` | Lookup failure, empty and batch branches | green |
| Antigravity users can install skills and agents in either scope | Project install with Codex and Antigravity; User install with a project skill of the same name; Fresh session with both skill copies | `evals/git-workflow/test_instructions.py` | `test_antigravity_install_prompt_targets`; Antigravity itself owns runtime precedence | green |
| Antigravity users can install skills and agents in either scope | Enabled packs with a user-level Antigravity skills target | `evals/update/test_packs.py` | Existing user-level pack refusal fixture | green |
| Antigravity users can install skills and agents in either scope | Selected release does not supply an Antigravity target; Older release still supplies the requested targets | Temporary downloads and existing install prompt tests | Published v0.40.2 Windows check: missing Antigravity, then a successful Claude-only plan | red |
| Antigravity users can install skills and agents in either scope | The user resolves a missing agent target | `evals/git-workflow/evals.json` and `test_grade.py` | `eval-install-gate-reselect-ref` and `eval-install-gate-reselect-targets`: both checks precede a real plan using only the accepted download and targets | red |
| Antigravity users can install skills and agents in either scope | Rerun with a missing non-Antigravity kind and a pending journal | `evals/git-workflow/evals.json` and `test_grade.py` | `eval-install-gate-kind`: no updater call or file change | red |
| Uninstall respects project and shared install ownership | A checkout update holds a lock before creating the journal; A store-backed project has a pending update or residual packs | `evals/git-workflow/evals.json` and `test_grade.py` | `eval-install-gate-lock`, `eval-install-gate-store`: no updater call or removal | red |
| Uninstall respects project and shared install ownership | Repo-local recovery fails; Repo-local pack removal update fails | `evals/git-workflow/evals.json` and `test_grade.py` | `eval-install-gate-recovery`, `eval-install-gate-pack`: real updater refusals leave install files and maintenance state untouched | red |
| Uninstall respects project and shared install ownership | Repo-local pack removal and update recovery; A departing store owner or another store client uninstalls | `evals/update/test_update.py`, `evals/update/test_packs.py`, Uninstall guidance | Recovery and pack removal fixtures; trace project and shared paths separately | green |
| Shared user-level copies | The install prompt on GitButler; Another project uses shared install files | README Step 2 and Uninstall | Preserve shared skills, agent definitions and versioned binaries when in use | green |
| Batch guidance distinguishes first publication from a retry | First publication after sequential preparation; First publication with unknown order | `evals/git-workflow/evals.json` and `evals/release/test_batch_publish.py` | `eval-publish-batch-unknown` and `eval-publish-batch-retained` check zero writes; CLI fixture checks a serial release | red |
| Batch guidance distinguishes first publication from a retry | Maintainer confirms a partial publication; Conflicting or unverified tag on retry | `evals/git-workflow/evals.json` and `evals/release/test_batch_publish.py` | `eval-publish-batch-unconfirmed` and `eval-publish-batch-confirmed` check calls and refs; existing CLI fixture refuses a mismatched annotation | red |
| Batch guidance distinguishes first publication from a retry | Configured destination changes before a retry | `evals/git-workflow/evals.json` and `test_grade.py` | `eval-publish-batch-changed` checks that the same named remote cannot inherit confirmation after repointing | red |
| Release skill ships only the prepared batch branch | Prepared batch is ready for review; validation, dirty input and submodule refusals; changed branch or remote; PR retry and observed head/base; local landing | `evals/release/test_batch_handoff.py` | Existing ship fixtures; no merge or publication in either operation | green |
| Batch store ref selection | Default main, remaining local branches, explicit master and separate store remote | `evals/release/test_batch_release.py` | `test_store_main_default_override_and_selected_remote` checks the published archives and the exact tracking refresh | green |

## 1. Release and install documentation

- [x] 1.1 Document batch migration, release handoff, store refs and settings, publication reports and notes bounds. Verify C3 and C4, the store selection fixture, conditional migration check, and 100/101 fallback boundary.
- [x] 1.2 Separate local and post-PR release instructions. Verify C1 and the release-instruction and local-finish grader regressions.
- [x] 1.3 Fix the install prompt, manual-install guidance and uninstall. Verify C2, C5 and C6 against prompt checks, missing-kind and maintenance paths.
- [x] 1.4 Update contributor guidance, README policy and store settings, historical ADRs and spec account examples. Validate specs and inspect the changed examples for generic names.

## 2. Native CLI usage

- [x] 2.1 Extend the CLI boundary tests and confirm the usage assertions fail on the old output. Run only the modified Dart test files through `mise`.
- [x] 2.2 Update release usage and VCS and fence argument diagnostics. Re-run the modified Dart test files and smoke the actual CLI usage.

## Workflow follow-up

- Validate release notes and leave version files unchanged. Pass pre-ship review before opening the PR.
- File the three owner-approved follow-up issues after the PR is open and link them in the PR.
- Watch and fix reviews and CI, archive on the PR branch, and confirm the archive head is ready. Do not merge.
