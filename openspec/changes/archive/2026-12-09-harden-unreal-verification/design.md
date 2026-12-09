# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | Change guidance in the existing skill; add no component. |
| T2 State | No | Record no persistent permission or engine trust state. |
| T3 Concurrency | No | Add no background work or retries. |
| T4 Boundaries | Yes | Guide the operator's authorization of engine, project and runner execution. |
| T5 Volume | No | Add no data collection or processing. |
| T6 Risk | Yes | Decide when the agent may build or run a checkout. |

TIER: FULL

## Context

The skill reads the descriptor and resolves numeric, registered and in-tree associations (`packs/unreal/skills/unreal-engine/SKILL.md:10-18`). State the execution gates once before “Run the smallest check that proves the change,” and apply them to all runtime routes: version-matched documentation checks (`packs/unreal/skills/unreal-engine/SKILL.md:19`); project commands, builds and Automation (`packs/unreal/skills/unreal-engine/SKILL.md:23-55`); evidence and scripted input (`packs/unreal/skills/unreal-engine/SKILL.md:57-67`); saves, input, audio and editor-backed asset work (`packs/unreal/skills/unreal-engine/SKILL.md:75-80`); and replication (`packs/unreal/skills/unreal-engine/SKILL.md:86`). Update the `unreal` row in `docs/packs.md:19` to summarize the gates and static-only fallback.

## Decisions

### D1: Check the association and source separately

- **Choice:** Resolve the actual engine and tool paths, including redirects. Require a matching independently installed engine or approval of that exact installation from the operator. Treat checkout-provided settings, registration, layout and version metadata as association clues, not approval. Keep unavailable or unconfirmed matches as a stop.
- **Rejected:** Use a version match as evidence of provenance; the two checks answer different questions.
- **Reversal cost:** Low.
- **Important:** Yes, changes the condition for starting an engine tool.
- **Chosen by:** user.

### D2: Gate project execution across all routes

- **Choice:** Ask explicitly before local execution unless the operator has already given permission for the selected checkout and intended operations. Otherwise use a confirmed isolated runner without user credentials or access to the user's files, credentials or sessions. Apply both gates before builds, editor loads, project tools and MCP actions that load or run the checkout. If neither allowed route is available, inspect statically and say which runtime checks did not run.
- **Rejected:** Infer permission from the request to verify or the existence of a configured tool; neither selects an authorized execution route.
- **Reversal cost:** Low.
- **Important:** Yes, changes when the skill acts on the user's behalf.
- **Chosen by:** user.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Unreal guidance only | Other packs or a new service | Low | Yes | user |
| D1 | Engine | Match and confirm independent source or operator approval | Match alone | Low | Yes | user |
| D2 | Run | Explicit local permission or confirmed isolation | General verification as permission | Low | Yes | user |

## Assumptions

None. The skill does not assume an engine or isolated runner is available.

## Carried constraints

- **C1:** Engine provenance and authorization to execute the checkout are separate checks. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: Unreal verification requires an authorized run.
- **C2:** Keep association resolution and stop when it is unconfirmed. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: Unreal verification requires a trusted associated engine.
- **C3:** Missing or incomplete results are not a pass. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: Unreal verification requires an authorized run.

## Diagrams (FULL)

```mermaid
flowchart LR
    Inspect --> Engine{Associated engine trusted?}
    Engine -->|No| Static[Static inspection only]
    Engine -->|Yes| Run{Local permission or confirmed isolated runner?}
    Run -->|No| Static
    Run -->|Yes| Check[Run on the permitted route]
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Local execution permission | Operator | Selected checkout and approved operations | Recheck after switching checkouts, receiving external changes or changing the requested operation | Operator instruction |
| Runner and engine selection | Agent | Intended run | Recheck when the engine, resolved tool or runner changes | Confirmed installation and runner configuration, or operator approval where required |

## Failure & Visibility (FULL)

| Step | Fails → | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Engine or run check | Do not start runtime work | Report the missing prerequisite and continue static inspection | Yes, after reconfirming the prerequisites | Operator |
| Operator declines | Do not start runtime work | Continue static inspection; report the affected checks as not run | Only after a new operator instruction | Operator |
| Isolated runner unavailable or fails | Stop that run | Report the result; do not fall back to local execution without explicit permission | After reconfirming the runner | Operator |

## Resource Bounds (FULL)

No new runtime work. Keep the existing process-tree deadline (`packs/unreal/skills/unreal-engine/SKILL.md:27`).

## Flow & State Gaps (FULL)

A different engine or run route needs a fresh check; an isolated run never authorizes switching to a local one. No approval cache or cross-session state.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| CLI enforcement or runner provisioning | No | This change governs agent instructions; it adds no runner and makes no sandbox claim for local execution. | A separate requirement for managed runner provisioning or CLI enforcement. |

## Risks / Trade-offs

- Some checkouts need an operator response before testing. Report runtime evidence as not run rather than treating inspection as a pass.
- Keep the structured examples and evidence checks intact. Run `sw update pack-check` (includes `relaxes_gate`) and the existing `evals/packs/test_shipped_packs.py` checks `test_unreal_command_and_docs_templates`, `test_unreal_identifiers_do_not_leak` and `test_unreal_guidance_uses_portable_paths`. Add no assertion on skill or guide wording.

## ADRs

- **In force, constraining this change:** 0023 (`docs/adr/0023-packs-are-additive-bundles-in-the-release.md:15-20`): Keep the pack additive; do not change core gates.
- **To record during apply:** None.
