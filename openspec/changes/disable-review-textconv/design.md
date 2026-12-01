# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The same `_collectDiffs` code serves both entry points (`cli/lib/src/review/run.dart:368-372`, `1270-1278`); no new component. |
| T2 State | No | No change to review records or other persisted data. |
| T3 Concurrency | No | The existing per-repo patch reads are awaited in sequence (`cli/lib/src/review/run.dart:1154-1162`); that order stays. |
| T4 Boundaries | Yes | The Git invocations determine which patch bytes users see in the reviewer prompt (`cli/lib/src/review/run.dart:1181-1184`, `1345-1354`). |
| T5 Volume | No | Retain only the permitted bytes and count the full patch as before (`cli/lib/src/review/run.dart:1163-1169`, `1184-1190`). |
| T6 Risk | Yes | The fix prevents a Git-configured program from running while Specwright builds reviewer input, before review invocation (`cli/lib/src/review/run.dart:515-524`). |

TIER: FULL

## Context

Preflight returns the byte count from `_collectDiffs` (`cli/lib/src/review/run.dart:368-385`). The CLI review uses the same collector and builds the prompt from the returned patches (`cli/lib/src/review/run.dart:1270-1278`, `1345-1354`). `_gitDiff` and `_changedFiles` already pass `--no-ext-diff`, but neither passes `--no-textconv` (`cli/lib/src/review/run.dart:1181-1184`, `1207-1213`). `_artifactPaths` has a path-only Git diff for finding archived artifacts when the active directory is absent (`cli/lib/src/review/run.dart:1220-1239`).

## Decisions

### D1: Disable conversion in each pre-ship input diff

- **Choice:** Pass `--no-textconv` in the patch, changed-file and archived-artifact path reads. Keep `--no-ext-diff` alongside it. Use Git's ordinary binary summaries instead of forcing text or embedding binary data.
- **Rejected:** Override local Git config or strip converted lines from the returned patch. Config overrides would affect more than these reads; stripping output cannot prevent process execution or recover omitted changes.
- **Reversal cost:** Low.
- **Important:** yes — changes patches users see and prevents the converter from running.
- **Chosen by:** user.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Specwright's pre-ship input only | Change Git config or native reviewer reads | Low | yes | user |
| D1 | Git diff | Disable conversion per input command | Override config or filter resulting output | Low | yes | user |

## Assumptions

None.

## Carried constraints

- **C1:** Specwright must read pre-ship patches and changed paths without Git external diff drivers or text conversion. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: The review input is built by Specwright, within a bound.

## Diagrams (FULL)

```mermaid
sequenceDiagram
    participant SW as sw preflight or run
    participant Git
    participant Reviewer as CLI reviewer
    SW->>Git: Code and optional store diff, no external diff or textconv
    Git-->>SW: Unconverted patch bytes
    alt Patch exceeds limit
        SW-->>SW: Stop with combined size
    else Within limit
        opt Active artifact directory absent
            SW->>Git: Find added archive paths, no external diff or textconv
            Git-->>SW: Archived artifact paths
        end
        alt Preflight
            SW-->>SW: Report combined size and artifact paths
        else Review run
            SW->>Git: Changed paths, no external diff or textconv
            Git-->>SW: File names
            SW->>Reviewer: Prompt with artifact paths, patches and names
        end
    end
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Authoritative copy |
|---|---|---|---|
| Patch bytes and count | `_collectDiffs` (`cli/lib/src/review/run.dart:1147-1170`) | One command; reread for another command | Git diff for the selected commits |
| CLI prompt | `sw review run` (`cli/lib/src/review/run.dart:515-524`, `577-585`) | One review; temporary directory cleaned at exit | Prompt built from those commits |

## Failure & Visibility (FULL)

| Failure | Recovery | Who finds out |
|---|---|---|
| Git patch read fails | Stop with `git_error`; fix the repository or Git problem and rerun. No fallback to a filtered patch (`cli/lib/src/review/run.dart:1192-1199`). | Caller |
| Combined patch exceeds limit | Report the exact combined size; do not start a reviewer or send a partial patch (`cli/lib/src/review/run.dart:1163-1170`). | Caller |
| Changed-file read fails | Keep the current empty-list fallback (`cli/lib/src/review/run.dart:1207-1217`). | Reviewer gets no names for that repository; the patch is still present. |
| Archive lookup fails | Keep the active artifact paths (`cli/lib/src/review/run.dart:1228-1252`). | Caller or reviewer may see paths that do not resolve. |

## Resource Bounds (FULL)

| Work | Bound | At the bound | At 10×/100× |
|---|---|---|---|
| Combined patch | Same `review.max_diff_kb` retention limit, shared by code and store (`cli/lib/src/review/run.dart:1158-1167`, `1184-1190`) | Count the full stream and reject if over the limit | Streaming work scales with bytes; retained patch stays capped |

## Flow & State Gaps (FULL)

No new state or ordering. Preflight and run each build their input independently (`cli/lib/src/review/run.dart:348-372`, `483-520`); this fix does not make separate invocations share a snapshot.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why |
|---|---|---|
| Disable the converter at the Git boundary | Yes | Patch output cannot tell the caller whether a converter ran. |
| Config mutation or output sanitiser | No | Neither is needed when Git can produce the unconverted patch directly. |

## Risks / Trade-offs

Binary changes lose any text preview offered by local conversion; Git still identifies which binary file changed.

## Verification

- Configure a harmless converter for changed text and binary files in scratch code and store repositories. Check preflight and review independently for zero converter starts, compare preflight's combined byte count and the two prompt patches against unconverted Git output, and check that binary changes have binary diff summaries.
- Run preflight and CLI review on an archived change and check that both resolve the archived artifact paths. Use Git's trace to assert both `--no-ext-diff` and `--no-textconv` on the archive-path lookups and the two repositories' changed-file reads, which may not invoke a converter even without these flags.

## ADRs

- **In force, constraining this change:** ADR 0007 (Specwright builds review input), ADR 0035 (reviewer CLI isolation remains unchanged).
- **To record during apply:** none.
