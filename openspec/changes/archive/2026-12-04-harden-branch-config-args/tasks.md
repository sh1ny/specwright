# Tasks

## Test map

| Requirement | Scenario | Test file or check | Test name | State |
|---|---|---|---|---|
| The project chooses change branch prefixes | Nested prefix | `evals/update/test_inflight.py` | `test_nested_prefix_selects_paired_branch` | green |
| The project chooses change branch prefixes | Unmatched name | `evals/update/test_inflight.py` | `test_custom_branch_fallback` | green |
| The project chooses change branch prefixes | Ambiguous or invalid map | `evals/update/test_inflight.py` | `test_invalid_branch_map_refuses` | green |
| The project chooses change branch prefixes | Unsupported character in a configured prefix | `evals/update/test_inflight.py` | `test_unsupported_prefix_characters_refuse_both_roles` | green |
| The project chooses change branch prefixes | Configured main and fetched archive | Scratch repo with a quoted path and main, and an archive on the fetched commit only | Exact Bash arguments to Git and `sw`, native `fetch-main`, and archive lookup by object ID | n/a (skill-driven command sequence) |
| The project chooses change branch prefixes | Invalid main branch name | Scratch repo with an invalid main name and a previous-checkout shorthand | `git check-ref-format --branch` refuses the name or returns a different name | n/a (skill-driven command sequence) |
| The project chooses change branch prefixes | Existing conventional branch | `evals/update/test_inflight.py` | `test_custom_prefixes_keep_legacy_and_recorded_branches` | green |
| The project chooses change branch prefixes | Existing recorded branch uses an unsupported configuration character | `evals/update/test_inflight.py` | `test_custom_prefixes_keep_legacy_and_recorded_branches` | green |
| The project chooses change branch prefixes | Branch outside update's configured prefixes | `evals/update/test_inflight.py` | `test_custom_prefixes_keep_legacy_and_recorded_branches` | green |
| The project chooses change branch prefixes | Another prefix already holds the change | `evals/update/test_inflight.py` | `test_change_branch_finds_existing_change_at_another_prefix` | green |
| The project chooses change branch prefixes | Custom branch has no record at archive | `evals/git-workflow/test_instructions.py` | `test_archive_checks_recorded_branch_before_moving` | green |

## 1. Harden branch arguments

- [x] 1.1 Add the rejected-config regression for both roles and confirm red against the original `sw`. Extend the recorded-name case to cover a previously valid prefix outside the new alphabet.
- [x] 1.2 Enforce the configured alphabet and literal branch-gate command handoffs (C1), without changing recorded names (C2). Update the README and settings template. Run the mapped modules, the scratch Git command checks and `openspec validate harden-branch-config-args --strict`.

## Workflow follow-up

- Run pre-ship review, ship, then archive on the PR branch after code CI and PR reviews pass. Leave the merge to the owner.
