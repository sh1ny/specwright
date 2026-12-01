# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | Plan classifies targets, stage records them, and swap and recover use the journal. `cli/lib/src/update/plan.dart:94-103`, `cli/lib/src/update/stage.dart:369-380`, `cli/lib/src/update/swap.dart:74-88`, and `cli/lib/src/update/recover.dart:58-82`. |
| T2 State | Yes | The classification changes the journal's `installed` value for dangling symlinks. `cli/lib/src/update/stage.dart:369-380`. |
| T3 Concurrency | No | The fix uses the existing synchronous swap loop. It adds no workers, retries or new lock acquisition. `cli/lib/src/update/swap.dart:74-89,122-140`. |
| T4 Boundaries | Yes | The plan reports `installed` for each replacement target. Its meaning now includes a dangling symlink. `cli/lib/src/update/plan.dart:430-442`. |
| T5 Volume | No | The change adds no target or collection. It changes one lookup per existing plan item and one per swap item. `cli/lib/src/update/plan.dart:94-103`, `cli/lib/src/update/swap.dart:122-140`. |
| T6 Risk | Yes | Skipping the backup can lose the original link text, because rollback can only rename back a link saved in `old/`. `cli/lib/src/update/swap.dart:122-140`, `cli/lib/src/update/recover.dart:63-82`. |

TIER: FULL

## Context

Issue #180 is limited to managed replacement targets. `makeGroup` currently follows symlinks when classifying a path as installed (`cli/lib/src/update/plan.dart:94-103`). The regular swap branch also follows links when deciding whether to save the previous entry (`cli/lib/src/update/swap.dart:122-130`, `cli/lib/src/update/lifecycle.dart:125-132`). The existing rename wrapper classifies the source without following it and calls `Link.renameSync` for a symlink (`cli/lib/src/update/file_ops.dart:193-204`). Recovery already recognizes a dangling backup and restores it using that wrapper (`cli/lib/src/update/recover.dart:63-76`).

## Decisions

### D1: Check for the installed entry without following the symlink

- **Choice:** In the plan, classify the installed path with `followLinks: false`. In the normal swap branch, use `existsOrLink` to decide whether to move the previous entry aside. Leave staged-copy checks and the remove branch alone.
- **Rejected:** Store the symlink text in the journal and recreate it on rollback. Moving the original entry uses the existing rename and rollback, keeps the journal format, and does not require symlink creation during recovery.
- **Reversal cost:** low
- **Important:** yes, changes the installed entries that a user can recover
- **Chosen by:** user

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Managed replacements | Orphan detection changes | Low | Yes | User |
| D1 | Link handling | Move the previous entry without following links | Record link text and recreate the link | Low | Yes | User |

## Assumptions

None.

## Carried constraints

- **C1:** Swap and rollback move the old link itself and do not write to its destination. Rollback restores the original link text. Kind: invariant. Destination: `spec: specs/install-update/spec.md → Requirement: Swap preserves dangling symlinks for rollback`.

## Diagrams (FULL)

T1 and T4. Plan reports the classification. Stage calls the same planner and records the classification. `cli/lib/src/update/plan.dart:94-103,430-442`, `cli/lib/src/update/stage.dart:225-236,369-380`, `cli/lib/src/update/swap.dart:74-88` and `cli/lib/src/update/recover.dart:58-82`.

```mermaid
flowchart LR
  Entry[Installed path] --> Plan[Classify entry]
  Plan --> Report[Plan installed field]
  Plan --> Stage[Stage classifies and records targets]
  Stage --> Journal[Update journal]
  Journal --> Swap[Swap checks the live path]
  Journal --> Recover[Recover reads the target record]
```

T2. A link's locations before and after the existing renames in `cli/lib/src/update/swap.dart:77-88,122-140` and `cli/lib/src/update/recover.dart:63-76`.

```mermaid
stateDiagram-v2
  AtTarget --> Saved: Move link into old/
  Saved --> Replaced: Move staged copy to target
  Saved --> AtTarget: Roll back
  Replaced --> AtTarget: Remove new copy and restore link
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Target's `installed` field | Stage, `cli/lib/src/update/stage.dart:369-380` | One update | Rebuilt when stage creates a journal | Journal |
| Previous and new entries | The active update command, `cli/lib/src/update/swap.dart:77-88,122-140`, `cli/lib/src/update/recover.dart:63-83` | Through swap, finish or rollback | Move the original entry; discard the backup only at cleanup | Installed path before swap; `old/` once saved |

## Failure & Visibility (FULL)

| Component | Failure | Recovery and retry | Who finds out |
|---|---|---|---|
| Swap | A rename fails or the process stops. `cli/lib/src/update/swap.dart:55-61,77-88,131-140`. | Recovery uses the journal and existing entries to resume or roll back. `cli/lib/src/update/recover.dart:216-243`. | `sw update` reports `rename_failed` or the recovery outcome. |
| Rollback | It cannot restore the saved entry. `cli/lib/src/update/recover.dart:63-76,97-98`. | The failed rename leaves the backup and skips cleanup. Retry after removing the cause. | `sw update recover` reports `rename_failed`. |

## Resource Bounds (FULL)

The fix allocates no new collection, queue or buffer. It changes the lookup of each existing target and saves a link by rename rather than copying the destination. At 10x or 100x the number of targets, work and backup entries remain proportional to that count. `cli/lib/src/update/plan.dart:94-103`, `cli/lib/src/update/swap.dart:74-89,122-140`, `cli/lib/src/update/file_ops.dart:193-204`.

## Flow & State Gaps (FULL)

If interrupted before the old entry moves, rollback leaves it at the installed path because `old/` is absent and the item was installed. If interrupted after the link moves, rollback restores the backup whether or not the new item reached the target. `cli/lib/src/update/swap.dart:77-88,122-140`, `cli/lib/src/update/recover.dart:63-82`. Swap checks the live path even after planning, so a link whose destination disappears before swap is still moved aside. Concurrent edits by other programs to managed paths during swap or recovery are outside #180.

The link guarantee applies to moving the link itself. This fix does not decide whether to refuse an update when a separate managed item installs at the link's destination.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Non-following existence checks | Yes | The normal swap bypasses its backup rename when a link's destination is absent. `cli/lib/src/update/swap.dart:122-140`, `cli/lib/src/update/lifecycle.dart:125-132`. | None within #180. |
| Separate backup or reconstruction path for symlinks | No | The shared rename and rollback already handle a saved dangling symlink. `cli/lib/src/update/file_ops.dart:193-204`, `cli/lib/src/update/recover.dart:63-76`. | An OS that cannot rename the original link would need separate investigation. |

## Risks / Trade-offs

The regression will use relative directory and file symlinks. The test will skip when the filesystem or account denies symlink creation, and fail for other setup errors. The test will stop the swap at a counted rename to check rollback before the staged copy reaches the target. An ordinary install test runs separately so lack of symlink support cannot hide that path.

## ADRs

- **In force, constraining this change:** ADR 0011 requires same-filesystem staging, a two-rename swap and a journal write before each step. ADR 0039 keeps update and recovery in `sw`, with the existing journal format. ADR 0025 governs code citations.
- **To record during apply:** none.
