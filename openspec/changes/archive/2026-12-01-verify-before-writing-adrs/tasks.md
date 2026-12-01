# Tasks

## Test map

| Requirement | Scenario | Test file | Test name | State |
|---|---|---|---|---|
| design-grounding: Tasks verify load-bearing assumptions first | An ADR depends on an assumption, and another task depends on that ADR | `evals/git-workflow/test_design_constraints.py` | `test_adr_task_between_verification_and_dependents` | green |

## 1. Order ADR tasks by dependency

- [x] 1.1 Add the regression eval. Run `python -m unittest evals/git-workflow/test_design_constraints.py` and confirm only the new case fails because the instructions still require the first group.
- [x] 1.2 Replace the first-group rule in the Tasks artifact. Reinstall the schema and run `openspec schema validate specwright`. Run the same eval module and mark its test map row green.

## Workflow follow-up

- Run pre-ship review and watch the PR for #201. Archive on the PR branch after checks and reviews pass. Leave the merge to the owner.
