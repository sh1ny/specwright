# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The guard belongs to branch extraction in `cli/lib/src/update/inflight.dart:195-217`. |
| T2 State | No | Scratch is already removed on return (`cli/lib/src/update/inflight.dart:600-607`). |
| T3 Concurrency | No | The extractor already batches blob reads and writes synchronously (`cli/lib/src/update/inflight.dart:218-242`). |
| T4 Boundaries | Yes | Tree paths cross from Git into filesystem writes (`cli/lib/src/update/inflight.dart:195-215,236-241`). |
| T5 Volume | Yes | Recursive tree output and a blob batch grow with the selected branch (`cli/lib/src/update/inflight.dart:195-222`). |
| T6 Risk | Yes | Repository-controlled paths can be unsafe on the host filesystem (`cli/lib/src/update/inflight.dart:210-216,236-241`). |

TIER: FULL

## Context

Treat the planning repository as untrusted: someone can clone it and run Specwright without having checked out the tree that update validates. Local refs are selected by convention or an exact branch record; remote-only matches remain warnings (`cli/lib/src/update/inflight.dart:141-167`). Extraction reads names from `ls-tree` and omits Git links and submodules (`cli/lib/src/update/inflight.dart:195-214`). The current path gate only checks the planning prefix and slash-delimited parent components (`cli/lib/src/update/inflight.dart:215-216`).

Extraction failures already map to `invalid` (`cli/lib/src/update/inflight.dart:589-596`); plan names the affected ref in its refusal (`cli/lib/src/update/plan.dart:406-415`), and swap rechecks on the staged schema before its first rename (`cli/lib/src/update/swap.dart:441-475`).

## Decisions

### D1: Preflight the complete branch file list

- **Choice:** Validate slash-delimited path components before passing any to the host filesystem. On Windows, reject embedded backslashes, colons, trailing periods or spaces, and `<`, `>`, `"`, `|`, `?`, `*` and U+0000–U+001F. Reject reserved device names by matching `CON`, `PRN`, `AUX`, `NUL`, `CONIN$`, `CONOUT$`, `COM0`–`COM9`, `COM¹`–`COM³`, `LPT0`–`LPT9` and `LPT¹`–`LPT³` case-insensitively against the stem before the first period, with trailing spaces removed. Resolve the scratch OpenSpec root once with `resolvePosix` before the listing loop, and resolve each candidate the same way (`cli/lib/src/update/text.dart:38-58`). Require `p.isWithin(resolvedRoot, resolvedCandidate)`; equality is refused. No branch path exists below the root before preflight completes, and existing links below the root are rejected, including dangling links. Keep the approved destinations as the existing blob batch's path fields; no file writes or directory creation for the branch until all candidates pass. Report the first refused path through the existing extraction error.
- **Rejected:** Skip unsafe files. That would validate an incomplete change and can hide why files are missing.
- **Reversal cost:** Low.
- **Important:** Yes; sets the filesystem boundary and refusal behavior.
- **Chosen by:** user

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Change branch extraction only | Narrow branch selection | Low | Yes | User |
| D1 | Write boundary | Preflight every destination against the resolved root and reject Windows device aliases | Skip unsafe files | Low | Yes | User |

## Assumptions

None.

## Carried constraints

- **C1:** Branch extraction checks all candidate paths before extracting any branch file. Kind: invariant. Destination: spec: specs/install-update/spec.md → Requirement: Update confines branch files to its validation directory.
- **C2:** A branch with a rejected path is invalid, not a partially extracted change. Kind: invariant. Destination: doc comment: cli/lib/src/update/inflight.dart extractBranch.

## Diagrams (FULL)

```mermaid
flowchart LR
  G[Git branch tree] --> P[Preflight every file destination]
  P -->|All contained| B[Read blob batch and write scratch files]
  P -->|Unsafe path| E[Report invalid change]
  B --> V[Validate scratch with OpenSpec]
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Branch file list | Extractor | One branch validation | Discard on first rejected path | Git tree |
| Scratch OpenSpec tree | Update invocation | One update check | Existing cleanup removes it; rebuild on the next check | Selected branch and target schema |

## Failure & Visibility (FULL)

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Branch extractor | Unsafe or uncontained destination | Correct the named path on the branch | Yes, after correction | User; the existing update refusal names the change and branch |
| Scratch write | Write fails after preflight | Existing cleanup removes partial scratch output | Yes | User; existing extraction error |

## Resource Bounds (FULL)

| Buffer or work | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Candidate destinations | One record per selected blob, as before | Stop at the first rejection; no partial extraction | No new process or deadline | Path checks scale with path bytes and component count; no extra Git commands or blob copies |

## Flow & State Gaps (FULL)

- A rejected path anywhere in the listing prevents extraction of earlier valid entries as well.
- Preserve the existing cleanup and plan/swap refusal flow. Concurrent local filesystem modification is outside the untrusted-branch threat model.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why |
|---|---|---|
| Component rules and resolved containment | Yes | Windows path interpretation and filesystem aliases are not covered by Git's path delimiters. |
| New archive tool, sandbox or branch discovery rule | No | The existing extractor owns the writes and can reject them before issuing them. |

## Risks / Trade-offs

- Unix-valid names that cannot be represented safely on Windows still work on Unix. On Windows, rename the reported path before retrying.
- Regression tests inject tree listings through the existing Git runner seam. Rejected listings supply no file contents; valid files are covered by the real Git branch test.

## ADRs

- **In force:** ADR 0011 and ADR 0039; preserve validation before swapping installed files, within the native update command.
- **To record during apply:** None.
