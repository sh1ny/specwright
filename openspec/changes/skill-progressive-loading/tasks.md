# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| Workflow modes load their routed references | An agent starts a single workflow mode | `evals/git-workflow/test_skill_loading.py` | `test_modes_route_their_own_procedure` | green |
| Workflow modes load their routed references | An entry names a missing target | `evals/git-workflow/test_skill_loading.py` | `test_missing_target_names_route` | green |
| Workflow modes load their routed references | A reference is not reachable | `evals/git-workflow/test_skill_loading.py` | `test_unrouted_file_is_named` | green |
| Planning store guidance is conditional | A declared or selected store resolves to a separate repository | `evals/git-workflow/test_skill_loading.py` | `test_store_route_uses_one_installed_file` | green |
| Planning store guidance is conditional | A nested planning root is inside the code worktree | `evals/git-workflow/test_skill_loading.py` | `test_local_modes_skip_the_store_reference`; inspect that OpenSpec's nested root supplies the Git-relative planning prefix | green |
| Planning store guidance is conditional | Planning resolves to another worktree of the same repository | Mechanical check | Inspect the five entries for the same-common-dir/different-top stop before any writes; verify the two Git probes on a scratch linked worktree | n/a (agent instruction, not a parsed route) |
| Ordinary task commits stay inline | The project uses repo-local per-task commits without a pending group | `evals/git-workflow/test_skill_loading.py` | `test_commit_uses_conditional_routes`; retain both-mode user tick rule in the entry | green |
| Ordinary task commits stay inline | Group mode can leave uncovered ticks | `evals/git-workflow/test_skill_loading.py` | `test_commit_uses_conditional_routes` | green |
| Ordinary task commits stay inline | Task mode uses a separate planning repository | `evals/git-workflow/test_skill_loading.py` | `test_commit_uses_conditional_routes` | green |
| Ordinary task commits stay inline | Store-backed apply switches to task mode with a pending group | `evals/git-workflow/test_user_tasks.py` | `test_reconcile_compares_agent_ticks_only`; inspect the preserved task-mode split | green |
| Ordinary task commits stay inline | Plain apply would load a conditional commit procedure | `evals/git-workflow/test_skill_loading.py` | `test_plain_apply_rejects_group_and_reconcile` | green |
| Entry hard rules fit their own limit | Hard rules exactly fit | `evals/git-workflow/test_skill_loading.py` | `test_hard_rules_exact_limit` | green |
| Entry hard rules fit their own limit | Hard rules grow past the limit | `evals/git-workflow/test_skill_loading.py` | `test_hard_rules_over_limit` | green |
| Common activations have bounded instruction size | A brief roadmap or PR mode starts | `evals/git-workflow/test_skill_loading.py` | `test_repo_local_activation_budgets` | green |
| Common activations have bounded instruction size | A second file is added to a bounded route | `evals/git-workflow/test_skill_loading.py` | `test_all_applicable_files_count_once` | green |
| Common activations have bounded instruction size | An activation exceeds its byte budget | `evals/git-workflow/test_skill_loading.py` | `test_budget_failure_lists_file_sizes` | green |

## 1. Route and verify shipped workflow skills

- [x] 1.1 Record ADR 0053 and index it in architecture. Carry C1, C5 and C7–C11; read the entry and index together.
- [x] 1.2 Add the routing eval and demonstrate red on the existing shipped entries. Run `python -m unittest evals/git-workflow/test_skill_loading.py` before moving any skill procedures.
- [x] 1.3 Split the six skills and the conditional commit steps as designed. Keep the referenced-store and inline root safeguards (C2) and per-task apply steps (C4). Verify all shipped routes, caps, budgeted phases and the linked-worktree check.
- [x] 1.4 Carry C3 into the shared eval loader. Migrate each mode-specific assertion, keep entry-only assertions on the entries, and keep skill-wide prohibitions covering the full shipped text. Run the changed eval modules and suite map.
- [x] 1.5 Update the skill guide and change Release Notes; check `sw release notes --proposal` and `openspec validate skill-progressive-loading --strict`. Install the changed skills from this checkout and verify the installed routes work without any updater change.

## Workflow follow-up

- Run Claude pre-ship review. Ship and watch the PR; archive on the change branch once code checks and reviews pass. The owner merges.
