# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The two Git reads already live in one module (`cli/lib/src/review/run.dart:1173-1213`). |
| T2 State | No | Leave the existing preflight fields and record writes alone (`cli/lib/src/review/run.dart:381-387`, `cli/lib/src/review/run.dart:817-825`). |
| T3 Concurrency | No | The patch reads run one after another; the change adds no work item (`cli/lib/src/review/run.dart:1158-1162`). |
| T4 Boundaries | Yes | The patch and changed-file list use Git subprocesses (`cli/lib/src/review/run.dart:1181-1191`, `cli/lib/src/review/run.dart:1207-1212`). |
| T5 Volume | Yes | Git can emit a patch larger than the retained prefix (`cli/lib/src/review/run.dart:1179-1190`). |
| T6 Risk | Yes | The patch determines whether a reviewer may start (`cli/lib/src/review/run.dart:1158-1169`, `cli/lib/src/review/run.dart:515-535`). |

TIER: FULL

## Context

`preflight` pins the code and optional store bases and returns them with the heads (`cli/lib/src/review/run.dart:349-367`, `cli/lib/src/review/run.dart:381-387`). Both `preflight` and the CLI prompt builder use `_collectDiffs` (`cli/lib/src/review/run.dart:368-372`, `cli/lib/src/review/run.dart:1265-1273`). The prompt builder also reads the changed paths for each range (`cli/lib/src/review/run.dart:1288-1291`, `cli/lib/src/review/run.dart:1324-1337`). The native Antigravity reviewer reads its own diff at the preflight commits; the CLI prompt contract does not apply to that read (`agents/agy/specwright-reviewer.md:18`).

## Decisions

### D1: Keep Git diff policy with each review read

- Choice: Restore `--no-ext-diff` on the two `sw` reads for patches and changed paths. This option does not disable text conversion. Leave native reviewer reads, ref handling, archive lookup and error handling unchanged.
- Rejected: Change the diff policy for all Git reads or disable text conversion. Both go beyond restoring the prior guard.
- Reversal cost: low. Each Git read owns its arguments (`cli/lib/src/review/run.dart:1181-1191`, `cli/lib/src/review/run.dart:1207-1212`).
- Important: yes. It defines which Git driver options `sw` accepts for those reads.
- Chosen by: user. The owner confirmed the two-switch restoration only.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Review input scope | Restore only the two prior guard switches | Expand the diff policy or change other Git read behavior | Low | Yes | User |
| D1 | Git diff policy | Disable external diff drivers for `sw` patch and path reads | Change all Git reads or disable text conversion | Low | Yes | User |

## Assumptions

None.

## Carried constraints

- **C1:** `sw` disables Git external diff drivers for its pre-ship patch and changed-path reads. This also covers the patch preflight measures. Kind: invariant. Destination: `spec: specs/review-routes/spec.md → Requirement: The review input is built by Specwright, within a bound`.

## Diagrams (FULL)

```mermaid
flowchart LR
    Preflight --> Collect[Collect and count patches]
    Run --> Collect
    Collect -->|Drivers disabled| Git[(Code and optional store)]
    Run --> Names[Read changed paths]
    Names -->|Drivers disabled| Git
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Retained patch and byte count | `_gitDiff` | One Git read | Start again for a new read | Patch Git returns for the requested range with external diff drivers disabled |
| Combined size | `_collectDiffs` | One preflight or prompt build | Recount on the next invocation | Sum of the code and optional store patch sizes |

## Failure & Visibility (FULL)

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Patch read | A failed Git read produces `git_error` (`cli/lib/src/review/run.dart:1192-1199`). | Resolve the Git error before rerunning. | Yes. The read writes no review record. | CLI caller |
| Patch collector | The combined size exceeds the bound. The collector reports `diff_too_large` and returns no diff (`cli/lib/src/review/run.dart:1163-1170`). | The owner chooses whether to raise the limit. | Yes, with a new run. | CLI caller |
| Changed-path read | A nonzero Git exit leaves the path list empty (`cli/lib/src/review/run.dart:1207-1212`). | The prompt still contains the patch. No fallback read. | Yes, with a new run. | No separate diagnostic. This behavior is outside the change. |

## Resource Bounds (FULL)

| Queue / buffer / cache / transfer | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Retained patches and byte count | `review.max_diff_kb` for combined patch retention. Git output is counted to completion (`cli/lib/src/review/run.dart:1158-1169`, `cli/lib/src/review/run.dart:1184-1190`). | Keep counting bytes but retain no more. Refuse over-limit input before reviewer dispatch. | None for Git (`cli/lib/src/review/run.dart:2083-2093`, `cli/lib/src/process/limits.dart:24-29`). | More bytes increase Git work and counting time, not retained patch size. |
| Changed-path output | No separate byte limit. Read only after the patch passes (`cli/lib/src/review/run.dart:1273`, `cli/lib/src/review/run.dart:1333-1337`, `cli/lib/src/review/run.dart:2083-2093`, `cli/lib/src/process/limits.dart:31-37`). | No new cap in this change. | Same Git runner. | More names increase this output. |
| Git stderr | No separate byte limit (`cli/lib/src/review/run.dart:2083-2093`, `cli/lib/src/process/limits.dart:24-37`). | No new cap in this change. | Same Git runner. | More stderr increases capture memory. |

## Flow & State Gaps (FULL)

Preflight and run use the same external diff driver policy. They do not share one resolved range. CLI run still passes symbolic base refs to the patch and changed-path reads and resolves the receipt's base IDs separately. A base move can make those reads and the receipt disagree (`cli/lib/src/review/run.dart:483-505`, `cli/lib/src/review/run.dart:1265-1273`, `cli/lib/src/review/run.dart:1333-1337`). Native preflight pins both bases, and record still refuses a head that moved after preflight (`cli/lib/src/review/run.dart:349-367`, `cli/lib/src/review/run.dart:780-803`).

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| External diff guard on the two `sw` reads | Yes | Keep external diff driver settings out of the size check and review input. | None for this change. |
| New diff pipeline or config overlay | No | The existing reads can request the mode directly. | A future Git read cannot request the mode with its own arguments. |

## Risks / Trade-offs

Use real Git in scratch repositories and a nonexistent diff program, not a command or script. Compare preflight's byte count and the ordinary CLI prompt against Git with external diff drivers disabled. The prompt must include both path lists. For the oversized case, make each patch fit on its own and their sum exceed the limit. Check the exact `size_bytes` from preflight and run, and check that the reviewer call log has no entries, including probes. Retain the existing coverage for pinned preflight commits.

Count the real Git changed-path reads for the two fixture ranges using `GIT_TRACE2_EVENT`. Require `--no-ext-diff` on each read. A correct path list alone does not show that `sw` requested the guard.

## ADRs

- In force: ADR 0007 owns review input and the rejection of oversized patches. ADR 0035 keeps reviewer CLI isolation fixed. ADR 0044 governs the FULL design checkpoint.
- To record during apply: none. This restores a Git read option and does not change reviewer routing or stored formats.
