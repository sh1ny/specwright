# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The two evidence readers change independently. Both already use the trailer helpers in `cli/lib/src/vcs/workflow_trailers.dart:1-12`. |
| T2 State | No | The review lookup still reads the existing record after checking the parent (`cli/lib/src/review/run.dart:1582-1603`). Release still derives evidence from the existing commit history (`cli/lib/src/release/changes.dart:53-89`). |
| T3 Concurrency | No | Change the predicates, not the Git calls or their order (`cli/lib/src/review/run.dart:1670-1706`, `cli/lib/src/release/changes.dart:53-89`). |
| T4 Boundaries | Yes | Both readers interpret Git commit metadata (`cli/lib/src/review/run.dart:1670-1696`, `cli/lib/src/release/changes.dart:54-99`). |
| T5 Volume | No | Ask the same Git calls for one more named trailer field. There is no additional history walk. |
| T6 Risk | Yes | The archive predicate decides whether a review is reused for another head (`cli/lib/src/review/run.dart:1585-1603`). |

TIER: FULL

## Context

A repository a user clones can contain commit subjects, trailers and paths the repository author chose. A review record still needs to exist on the user's machine for the review to carry over. The gate prefers the current head and checks the archive predicate before reading a record for the parent (`cli/lib/src/review/run.dart:1582-1603`). A one-commit range and one parent are already required (`cli/lib/src/review/run.dart:1648-1669`), and the subsequent path checks still apply (`cli/lib/src/review/run.dart:1734-1757`). The metadata branch rejects a mismatched change trailer but accepts the legacy subject if the archive trailer is absent (`cli/lib/src/review/run.dart:1670-1696`).

Store-backed local releases select candidate archives using first-parent `localMerge` evidence (`cli/lib/src/release/changes.dart:53-88,439-459`). The parser currently guesses from the legacy subject when the merge trailer is absent, even with a matching change trailer (`cli/lib/src/release/changes.dart:92-99`). The role and change fields retain the whole trailer line, so a present empty value is distinguishable from absence. The shared parser rejects empty or repeated values (`cli/lib/src/vcs/workflow_trailers.dart:1-12`).

## Decisions

### D1: Check role evidence before using a legacy subject

- **Choice:** Read `Specwright-Change`, `Specwright-Archive` and `Specwright-Merge` in each existing Git call. Fall back to the legacy subject only when Git reports none of the three. Otherwise require a single trailer for the reader's role, a matching change trailer if present, and the same checks on commit shape and paths. Identity trailers do not affect that choice.
- **Rejected:** Treat any Git trailer as a marker. Default messages can have identity trailers without any role marker (`cli/lib/src/commit/fit_subject.dart:95-128,141-146` writes no role trailer in default mode; `evals/git-workflow/test_fit_subject.py:69-87` shows `Co-authored-by` kept on default task and archive messages). That rule would change what counts as legacy evidence and would require changing the message writers.
- **Reversal cost:** Low.
- **Important:** Yes. Defines which commits qualify for evidence.
- **Chosen by:** user.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Change two evidence readers | Change the message writers | Low | Yes | user |
| D1 | Legacy fallback | Only without a change, archive or merge marker | Treat identity trailers as role markers | Low | Yes | user |

## Assumptions

None.

## Carried constraints

- **C1:** A marked archive needs archive evidence. Identity trailers alone do not mark it. Kind: invariant. Destination: spec: specs/preship-review/spec.md → Requirement: Custom archive evidence does not relax the gate.
- **C2:** A marked merge needs merge evidence. Identity trailers alone do not mark it. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: Store-backed notes use the code-merge proof.

## Diagrams (FULL)

```mermaid
flowchart TD
  A[Git commit metadata] --> B{Change archive or merge marker present?}
  B -->|Yes| C[Require the role trailer]
  B -->|No| D[Check the legacy subject]
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Commit metadata | Git | Commit lifetime | A changed message makes a new commit | Commit object named by each read |
| Prior review | `sw review run` or `record`; `waive` updates waivers (ADR 0007) | Until the local record is removed | Review a new head when no eligible archive carries the prior result | Local review record keyed by head |

## Failure & Visibility (FULL)

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Pre-ship | Invalid or missing role evidence on a marked commit | Review the current head | Yes | `gate` reports `missing` if no current record exists (`cli/lib/src/review/run.dart:1080-1093`). `archive-only` gives the reason. |
| Release | Invalid or missing role evidence on a marked commit | Supply valid merge evidence in the checked range | Yes | The release notes omit the change unless another commit proves its merge. |

## Resource Bounds (FULL)

| Transfer | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Git metadata | Pre-ship reads one candidate commit. Release reads the existing first-parent range. | Keep the same process limits. The new field selects only the other role's trailer lines. | No new process or timeout | One additional selected field per record. The range and number of Git calls do not grow. |

## Flow & State Gaps (FULL)

The readers use the commits they already select, not a separately resolved subject or trailer. A prior review still applies only across a qualifying archive; an exact-head record does not need archive evidence. No write can be left half-done by checking either predicate.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Check all three role-related marker keys | Yes | A subject is not enough to prove a role after a commit switches to marked evidence. | None for this change. |
| Rewrite legacy commits or change the writers | No | Unmarked legacy evidence remains supported. | An approved change to the commit writing contract. |
| Add another Git command or parse the full commit message | No | The existing Git reads already select trailer fields. | None for this change. |

## Risks / Trade-offs

The rule distinguishes evidence forms. It does not authenticate commits or remove legacy subject matching. Keep negative tests for a missing role marker and positive tests for both unmarked and identity-only subjects.

## ADRs

- **In force, constraining this change:** 0003 for Git evidence, 0007 for machine-local review records, and 0050 for trailer evidence. This change reads 0050's "custom marker is absent" as none of `Specwright-Change`, `Specwright-Archive` or `Specwright-Merge` being present, and keeps its range, path and merge-topology checks.
- **To record during apply:** None. The existing readers enforce the change without adding a format or state store.
