# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| agent-delegation → Apply delegates only within the running harness | Codex has a native implementer | `evals/git-workflow/test_instructions.py` | `test_codex_uses_named_native_implementers` | green |
| agent-delegation → Apply delegates only within the running harness | Codex cannot spawn the full role | `evals/git-workflow/test_instructions.py` | `test_missing_native_full_implementer_runs_inline` | green |
| agent-delegation → Apply delegates only within the running harness | A Codex worker does not finish the group | `evals/git-workflow/test_instructions.py` | `test_codex_does_not_repeat_an_unconfirmed_dispatch` | green |
| agent-delegation → Review subagent fallback is native | A native fallback is available | `evals/git-workflow/test_instructions.py` | `test_reviewer_fallback_requires_the_running_harness` | green |
| agent-delegation → Review subagent fallback is native | Codex has no native fallback | `evals/git-workflow/test_instructions.py` | `test_reviewer_fallback_requires_the_running_harness` | green |
| agent-delegation → Delegated agents can load named skills | Claude implementer loads a named skill | `evals/git-workflow/test_instructions.py` | `test_claude_agents_list_skill_and_load_named_skills` | green |
| agent-delegation → Delegated agents can load named skills | OMP reviewer loads a named skill | `evals/git-workflow/test_instructions.py` | `test_omp_agents_read_the_given_skill_path` | green |
| agent-delegation → Delegated agents can load named skills | Workflow skills stay with the orchestrator | `evals/git-workflow/test_instructions.py` | `test_agents_never_invoke_specwright_skills` | green |
| agent-delegation → Delegated agents can load named skills | Named skill is not installed | `evals/git-workflow/test_instructions.py` | `test_agents_report_unloaded_skills` | green |
| agent-delegation → Delegated agents can load named skills | Packet names no skills | `evals/git-workflow/test_instructions.py` | `test_schema_packets_and_review_requests_name_skills_or_none` | green |
| agent-delegation → Delegated agents can load named skills | Antigravity agents load skills from the supplied paths | `evals/git-workflow/test_instructions.py` | `test_antigravity_agents_read_the_given_skill_path` | green |
| agent-delegation → Delegated agents can load named skills | Codex implementer loads a named skill | `evals/git-workflow/test_instructions.py` | `test_codex_role_reads_only_packet_skills` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | Light implementer matches the implementer | `evals/git-workflow/test_instructions.py` | `test_light_implementer_matches_implementer` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | The instructions drift apart | `evals/git-workflow/test_instructions.py` | `test_light_implementer_drift_names_both_files` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | Antigravity ships distinct full and light model tiers | `evals/git-workflow/test_instructions.py` | `test_light_implementer_matches_implementer` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | An Antigravity definition drifts from the shipped pair | `evals/git-workflow/test_instructions.py` | `test_light_implementer_drift_names_both_files` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | Codex ships distinct tiers | `evals/git-workflow/test_instructions.py` | `test_codex_model_tiers_are_native_twins` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | A Codex definition drifts from the shipped pair | `evals/git-workflow/test_instructions.py` | `test_codex_model_tiers_are_native_twins` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | Upgrade from the old full OMP default | `evals/update/test_update.py`, `evals/git-workflow/test_instructions.py` | `test_omp_migrates_only_exact_previous_full_default`, `test_omp_install_report_explains_migration` | green |
| cost-tiers → The light implementer is a pinned copy of the implementer | Keep a different OMP override | `evals/update/test_update.py` | `test_omp_migrates_only_exact_previous_full_default` | green |
| cost-tiers → A LIGHT change's groups go to the cheap implementer | LIGHT change with the tier on | `evals/git-workflow/test_instructions.py` | `test_delegation_light_tier_on_uses_light_implementer` | green |
| cost-tiers → A LIGHT change's groups go to the cheap implementer | FULL change with the tier on | `evals/git-workflow/test_instructions.py` | `test_delegation_full_keeps_implementer` | green |
| cost-tiers → A LIGHT change's groups go to the cheap implementer | Light implementer not installed | `evals/git-workflow/test_instructions.py` | `test_delegation_light_missing_falls_back` | green |
| cost-tiers → A LIGHT change's groups go to the cheap implementer | Full Antigravity implementer not installed | `evals/git-workflow/test_instructions.py` | `test_antigravity_delegation_uses_native_names` | green |
| install-update → Codex users can install native implementers in either scope | Install Codex and Antigravity into one project | `evals/update/test_update.py`, `evals/git-workflow/test_instructions.py` | `test_codex_roles_stage_and_swap`, `test_codex_install_targets_are_native` | green |
| install-update → Codex users can install native implementers in either scope | Update an edited Codex role at user level | `evals/update/test_update.py` | `test_codex_roles_stage_and_swap` | green |
| install-update → Codex users can install native implementers in either scope | A Codex role is no longer shipped | `evals/update/test_update.py` | `test_codex_roles_stage_and_swap` | green |
| install-update → Codex users can install native implementers in either scope | Selected release predates the Codex agent definitions | `evals/update/test_update.py`, `evals/git-workflow/test_instructions.py` | `test_missing_codex_agent_kind_refuses`, `test_codex_install_targets_are_native` | green |
| install-update → Codex users can install native implementers in either scope | CODEX_HOME moves the user directory | `evals/git-workflow/test_instructions.py` | `test_codex_install_targets_are_native` | green |
| install-update → Codex users can install native implementers in either scope | Codex ignores the project role in an untrusted project | `evals/git-workflow/test_instructions.py` | `test_codex_install_targets_are_native` | green |
| install-update → Codex users can install native implementers in either scope | Installed Codex role is malformed | `evals/update/test_update.py` | `test_malformed_codex_role_stops_before_staging` | green |
| install-update → Setup examples use portable values | A user configures a reviewer | `evals/git-workflow/test_instructions.py` | `test_reviewer_examples_use_placeholders` | green |
| install-update → Setup examples use portable values | A reader wants to know the default order | `evals/git-workflow/test_instructions.py` | `test_reviewer_examples_use_placeholders` | green |
| install-update → Setup examples use portable values | Design triggers are stack-neutral | `evals/git-workflow/test_instructions.py` | `test_design_examples_match_stack_neutral_triggers` | green |

## 1. Confirm native APIs and record the boundary

- [x] 1.1 Verify A1: check Codex's official agent and config guides and the local version's spawn, wait, close or interrupt and status source; check the OMP agent discovery guide and model-role source. Record what each supports before writing the ADR.
- [x] 1.2 Write ADR 0051 (C1) and index it in `openspec/architecture.md`. Verify that the ADR preserves the separate CLI review route and that its index link resolves.

## 2. Define and use native implementers

- [x] 2.1 Add the failing skill-text and native-role checks for delegation, reviewer fallback and model defaults. Run `python -m unittest evals/git-workflow/test_instructions.py` and record the new failures.
- [x] 2.2 Ship the Codex twin roles and OMP full default (C2, C3); update apply, review fallback and the README Agents table. Keep the existing Antigravity instructions; do not invoke Antigravity. Run the instruction module and verify the applicable test-map rows.

## 3. Install and update agent files

- [x] 3.1 Add the failing CLI and prompt cases for Codex targets and model retention, malformed input, missing kind and OMP migration. Run the targeted `test_update.py` test methods and the instruction module. Record the new failures; the existing missing-kind refusal must still pass.
- [x] 3.2 Extend plan and stage (C3, C4), the install prompt and contributor setup. Run the same tests and verify the installed schema and version after updating from this worktree.

## 4. Keep shipped examples portable

- [x] 4.1 Add the failing portable-example checks in `test_instructions.py` and run the module.
- [x] 4.2 Substitute the placeholders and stack-neutral wording from D4. Run the instruction module, `openspec schema validate specwright`, `openspec validate agent-defaults --strict`, the scratch-archive strict-spec test, and the suite-map test.

## Workflow decisions

- **Task evidence repair (owner, 2026-12-03):** Reword the four unpublished group commits, rather than add evidence-only commits. The blank line between task and co-author trailers split the trailer block. All four tree hashes stayed the same, Git parsed all eight task trailers, and `sw commit task-cover` found exactly one covering commit for each task.

## Workflow follow-up

- Run Claude pre-ship review. Ship and watch CI and required reviews. Archive on the PR branch after the code head is green and all review threads are resolved. Leave merge to the owner.
