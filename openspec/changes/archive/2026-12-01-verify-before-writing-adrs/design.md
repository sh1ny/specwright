# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The change replaces one rule in `schemas/specwright/schema.yaml:677-682` and adds a case to the existing instruction eval. |
| T2 State | No | The change stores no new data. |
| T3 Concurrency | No | The rule orders tasks during planning. It adds no concurrent work. |
| T4 Boundaries | No | The change leaves the shared task format in `schemas/specwright/schema.yaml:701-709` intact. Only the order of task entries changes. |
| T5 Volume | No | The change adds no pass over files, tasks, or history. |
| T6 Risk | No | The change touches no credentials, money, or user data. |

TIER: LIGHT

## Context

The Tasks artifact requires the first group to write new or superseding ADRs. The next rule puts assumption verification before the first task that relies on the assumption (`schemas/specwright/schema.yaml:677-684`). The general task guideline already orders work by dependency (`schemas/specwright/schema.yaml:708-711`).

ADR 0025 puts verification before dependent work (`docs/adr/0025-design-claims-cite-code-unchecked-claims-are-numbered-assumptions.md:20`). ADR 0026 puts carried constraints in the task that writes their ADR (`docs/adr/0026-design-constraints-are-carried-into-code-specs-or-adrs-during-apply.md:25`). Writing the ADR still happens during apply, after the design review approves (`schemas/specwright/schema.yaml:423-425`).

## Decisions

The approved scope in `proposal.md` covers the ordering rule. Apply it in the Tasks artifact: for an ADR that relies on A1, verify A1, write the ADR, then run tasks that depend on the ADR. If there is no assumption to verify, the ADR task only has to precede its dependents. Independent tasks may appear between these steps.

Test the distributed instruction with the existing `artifact_instruction("tasks")` helper (`evals/git-workflow/test_design_constraints.py:27-32`). Check both directions of the dependency and reject the fixed group position. This checks what the schema tells planners, not what a live planner generates.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Replace the first-group rule with dependency order. Keep the review gate. | Change the assumption or review rules to retain a fixed group. | low | yes, changes task plans | user |

## Assumptions

None

## Carried constraints

None
