# Tasks

## Test map

| Requirement | Scenario | Test file or check | Test name | State |
|---|---|---|---|---|
| install-update → Antigravity users can install skills and agents in either scope | Project install with Codex and Antigravity | `evals/git-workflow/test_instructions.py`, `evals/update/test_update.py` | `test_antigravity_install_prompt_targets`, `test_antigravity_targets` | green |
| install-update → Antigravity users can install skills and agents in either scope | User install with a project skill of the same name | `evals/update/test_update.py`, `evidence/native.md` | `test_antigravity_targets`, A2 fresh-session precedence | green |
| install-update → Antigravity users can install skills and agents in either scope | Enabled packs with a user-level Antigravity skills target | `evals/update/test_packs.py` | `test_user_level_skills_refused` | green |
| agent-delegation → Delegated agents can load named skills | Claude implementer loads a named skill | `evals/git-workflow/test_instructions.py` | `test_claude_agents_list_skill_and_load_named_skills` | green |
| agent-delegation → Delegated agents can load named skills | OMP reviewer loads a named skill | `evals/git-workflow/test_instructions.py` | `test_omp_agents_read_the_given_skill_path`, `test_reviewer_agents_have_preship_mode` | green |
| agent-delegation → Delegated agents can load named skills | Workflow skills stay with the orchestrator | `evals/git-workflow/test_instructions.py` | `test_agents_never_invoke_specwright_skills` | green |
| agent-delegation → Delegated agents can load named skills | Named skill is not installed | `evals/git-workflow/test_instructions.py` | `test_agents_report_unloaded_skills` | green |
| agent-delegation → Delegated agents can load named skills | Packet names no skills | `evals/git-workflow/test_instructions.py` | `test_schema_packets_and_review_requests_name_skills_or_none` | green |
| agent-delegation → Delegated agents can load named skills | Antigravity agents load skills from the supplied paths | `evals/git-workflow/test_instructions.py`, `evidence/native.md` | `test_antigravity_agents_read_the_given_skill_path`, native implementer and reviewer smoke | green |
| agent-delegation → Antigravity apply delegates only to native subagents | Antigravity can spawn its implementer | `evals/git-workflow/test_instructions.py`, `evidence/native.md` | `test_antigravity_delegation_uses_native_names`, native named invocation | green |
| agent-delegation → Antigravity apply delegates only to native subagents | Only the full Antigravity implementer is available | `evals/git-workflow/test_instructions.py` | `test_antigravity_delegation_uses_native_names`, `test_delegation_light_missing_falls_back` | green |
| agent-delegation → Antigravity apply delegates only to native subagents | Only another harness has agent definitions | `evals/git-workflow/test_instructions.py` | `test_antigravity_delegation_uses_native_names` | green |
| agent-delegation → Antigravity apply delegates only to native subagents | Only the light Antigravity implementer is available | `evals/git-workflow/test_instructions.py` | `test_antigravity_delegation_uses_native_names` | green |
| agent-delegation → Antigravity apply delegates only to native subagents | A native worker exits after a partial edit | `evals/git-workflow/test_instructions.py`, `evidence/native.md` | `test_antigravity_delegation_stops_after_failed_dispatch`, live partial-edit check | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | Light implementer matches the implementer | `evals/git-workflow/test_instructions.py` | `test_light_implementer_matches_implementer` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | The instructions drift apart | `evals/git-workflow/test_instructions.py` | `test_light_implementer_drift_names_both_files` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | Antigravity ships distinct full and light model tiers | `evals/git-workflow/test_instructions.py`, `evidence/native.md` | `test_light_implementer_matches_implementer`, A1 native model evidence | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | An Antigravity definition drifts from the shipped pair | `evals/git-workflow/test_instructions.py` | `test_light_implementer_matches_implementer`, `test_light_implementer_drift_names_both_files` | green |
| cost-tiers → A LIGHT change's groups go to the cheap implementer | LIGHT change with the tier on | `evals/git-workflow/test_instructions.py` | `test_delegation_light_tier_on_uses_light_implementer` | green |
| cost-tiers → A LIGHT change's groups go to the cheap implementer | FULL change with the tier on | `evals/git-workflow/test_instructions.py` | `test_delegation_full_keeps_implementer` | green |
| cost-tiers → A LIGHT change's groups go to the cheap implementer | Light implementer not installed | `evals/git-workflow/test_instructions.py` | `test_delegation_light_missing_falls_back` | green |
| cost-tiers → A LIGHT change's groups go to the cheap implementer | Full Antigravity implementer not installed | `evals/git-workflow/test_instructions.py` | `test_antigravity_delegation_uses_native_names` | green |
| review-routes → Antigravity can select a reviewer as the host | An existing reviewer CLI is available | `evals/review-routes/test_review_run.py` | `test_antigravity_runtime_selects_existing_route` | green |
| review-routes → Antigravity can select a reviewer as the host | No reviewer CLI is available to Antigravity | `evals/review-routes/test_review_run.py`, `evidence/native.md` | `test_antigravity_runtime_falls_back`, native reviewer smoke | green |
| review-routes → Antigravity can select a reviewer as the host | Antigravity opts out of cross-model review | `evals/review-routes/test_review_run.py` | `test_antigravity_runtime_respects_cross_model_opt_out` | green |
| review-routes → Antigravity can select a reviewer as the host | Antigravity is configured as a reviewer CLI | `evals/review-routes/test_review_run.py` | `test_antigravity_runtime_is_not_a_reviewer_route` | green |
| review-routes → The native Antigravity reviewer follows the fallback output contract | A pre-ship request supplies pinned commits and a report path | `evals/review-routes/test_skill_text.py`, `evals/review-routes/test_review_run.py`, `evidence/native.md` | `test_antigravity_fallback_review_contract`, `test_preflight_pins_both_diff_bases`, native pinned-artifact check | green |
| review-routes → The native Antigravity reviewer follows the fallback output contract | An input asks the reviewer to edit the checkout | `evals/review-routes/test_skill_text.py`, `evidence/native.md` | `test_antigravity_fallback_review_contract`, native named-branch review | green |
| review-routes → The native Antigravity reviewer follows the fallback output contract | The native reviewer does not produce a valid report | `evals/review-routes/test_skill_text.py`, `evals/review-routes/test_review_run.py` | `test_antigravity_fallback_review_contract`, `test_record_design_without_verdict_invalid`, `test_record_preship_invalid_exit_3_no_record`, `test_missing_native_report_is_not_published` | green |

## 1. Verify native contracts

- [x] 1.1 [evidence] Verify A1 and A4 with Antigravity 1.5.19 tool, dispatch, model and cancellation output; verify A2 with fresh project and isolated user discovery; verify A3 with OpenSpec 1.16.0 init and file checks. Record exact outcomes → evidence/native.md.

## 2. Install and agent definitions

- [x] 2.1 Add and run the failing Antigravity install, named-skill and twin checks in `test_update.py` and `test_instructions.py`.
- [x] 2.2 Ship the three native agents and document the install paths, support floor, OpenSpec setup, model defaults and pack restriction. Verify C3–C8 and C10, green install and agent checks, the existing pack refusal, and the suite map.
- [x] 2.3 Exercise the installed agents with a named-skill task and a named-branch pre-ship review in a disposable native session; append the host tool, model, report and checkout evidence to `evidence/native.md`.

## 3. Native apply delegation

- [x] 3.1 Add and run failing native delegation instruction checks for available, missing and unsuccessful implementers.
- [x] 3.2 Make Antigravity apply delegate only to available native names, retain the existing cheap-tier rule and stop after an unconfirmed invocation. Verify C2, cheap-tier checks and `openspec schema validate specwright` against the source schema.

## 4. Select reviews from Antigravity

- [x] 4.1 Add and run failing `agy` selection and in-harness fallback instructions checks, plus the existing invalid-record controls.
- [x] 4.2 Accept the supplied `agy` runtime without enabling a reviewer route; document it in the review skill, README and settings template. Verify C1, C3, C7 and C9, selection and fallback checks, and unchanged record failure behavior.

## 5. Release

- [x] 5.1 Run `<sw> release bump --to 0.42.0`; verify matching versions with `<sw> release check` and validate the proposal's release notes with `<sw> release notes --proposal <proposal.md>`.

## Workflow follow-up

- Run pre-ship review and watch CI and PR reviews. Archive and sync the specs on the PR branch; let the owner merge.
