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
| Local finish publishes no tag without a push decision | Local merge with auto release; Local merge after main was pushed; Publication requested before the push; Push confirmed without publication approval | `evals/release/test_skill_text.py` and `evals/git-workflow/test_grade.py` | Local finish report and follow-up approval checks | red |
| Local finish publishes no tag without a push decision | Selected destination changes after confirmation; GitHub proved main lacks the approved version; Named retry after a local tag was already created; An older untagged version blocks the one approved | `evals/release/test_skill_text.py` and release fixtures | Follow-up identity, same-version retry, and refusal checks | red |
| Local finish publishes no tag without a push decision | Local release discovery fails; No locally untagged versions; Local batch changes do not offer releases | `evals/release/test_skill_text.py` | Lookup failure, empty and batch branches | green |
| Antigravity users can install skills and agents in either scope | Project install with Codex and Antigravity; User install with a project skill of the same name; Fresh session with both skill copies | `evals/git-workflow/test_instructions.py` | `test_antigravity_install_prompt_targets`; Antigravity itself owns runtime precedence | green |
| Antigravity users can install skills and agents in either scope | Enabled packs with a user-level Antigravity skills target | `evals/update/test_packs.py` | Existing user-level pack refusal fixture | green |
| Antigravity users can install skills and agents in either scope | Selected release does not supply an Antigravity target; Rerun with a missing non-Antigravity kind and a pending journal; The user resolves a missing agent target; Older release still supplies the requested targets | `evals/git-workflow/test_install_prompt_242.py` and temporary install targets | Check compatibility before any updater action, with accepted and rejected downloads | red |
| Uninstall respects project and shared install ownership | A checkout update holds a lock before creating the journal; Repo-local pack removal and update recovery; Repo-local recovery fails; Repo-local pack removal update fails | `evals/git-workflow/test_install_prompt_242.py` and existing update fixtures | Check maintenance stops precede removal and preserve recovery and pack ownership state | red |
| Uninstall respects project and shared install ownership | A departing store owner or another store client uninstalls; A store-backed project has a pending update or residual packs | `evals/git-workflow/test_install_prompt_242.py` and store fixture | Check project-only removal and no maintenance invocation when uninstall stops | red |
| Batch guidance distinguishes first publication from a retry | First publication after sequential preparation; First publication with unknown order | `evals/release/test_skill_text.py`, `evals/release/test_batch_publish.py` | Serial handoff; no first publication with unknown order or a local-only tag | red |
| Batch guidance distinguishes first publication from a retry | Maintainer confirms a partial publication; Conflicting or unverified tag on retry | `evals/release/test_skill_text.py`, `evals/release/test_batch_publish.py` | Existing named-version retry after confirmation; stop on conflict or unknown state | red |

## 1. Release and install documentation

- [ ] 1.1 Document batch migration, release handoff, store refs and settings, publication reports and notes bounds. Verify C3 and C4, the store selection fixture, conditional migration check, and 100/101 fallback boundary.
- [ ] 1.2 Separate local and post-PR release instructions. Verify C1 and the release-instruction and local-finish grader regressions.
- [ ] 1.3 Fix the install prompt, manual-install guidance and uninstall. Verify C2, C5 and C6 against prompt checks, missing-kind and maintenance paths.
- [ ] 1.4 Update contributor guidance, README policy and store settings, historical ADRs and spec account examples. Validate specs and inspect the changed examples for generic names.

## 2. Native CLI usage

- [ ] 2.1 Extend the CLI boundary tests and confirm the usage assertions fail on the old output. Run only the modified Dart test files through `mise`.
- [ ] 2.2 Update release usage and VCS and fence argument diagnostics. Re-run the modified Dart test files and smoke the actual CLI usage.

## Workflow follow-up

- Validate release notes and leave version files unchanged. Pass pre-ship review before opening the PR.
- File the three owner-approved follow-up issues after the PR is open and link them in the PR.
- Watch and fix reviews and CI, archive on the PR branch, and confirm the archive head is ready. Do not merge.
