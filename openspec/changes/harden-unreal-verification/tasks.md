## Test map

The gates are agent instructions, not a CLI decision path. For each scenario, `openspec validate harden-unreal-verification --strict` checks the contract's structure, and pre-ship review checks the instruction path. No test asserts the instruction's wording.

| Requirement | Scenario | Check | State |
|---|---|---|---|
| Trusted associated engine | An independently installed engine matches | Strict change validation | n/a — agent instruction |
| Trusted associated engine | Matching metadata does not establish engine provenance | Strict change validation | n/a — agent instruction |
| Trusted associated engine | A checkout-supplied engine needs operator approval | Strict change validation | n/a — agent instruction |
| Authorized run | An authorized local run can proceed | Strict change validation | n/a — agent instruction |
| Authorized run | A general verification request is not permission to run the checkout | Strict change validation | n/a — agent instruction |
| Authorized run | A credential-free runner can verify without local execution | Strict change validation | n/a — agent instruction |
| Authorized run | A configured engine tool is not permission to run the checkout | Strict change validation | n/a — agent instruction |
| Authorized run | An isolated run fails | Strict change validation | n/a — agent instruction |

## 1. Tighten Unreal verification

- [x] 1.1 Apply both prerequisites to all Unreal runtime routes, update the pack guide, and verify constraints C1–C3 with strict change validation, `sw update pack-check`, and the three targeted Unreal pack checks named in the design.

## Workflow follow-up

- After review and CI pass, archive the change on the PR branch and leave the merge to the owner.
