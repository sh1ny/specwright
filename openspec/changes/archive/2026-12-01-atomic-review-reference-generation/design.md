# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The existing build calls the existing generator (`cli/tool/build.dart:79-81`). No component is added. |
| T2 State | Yes | The generator currently writes a tracked file in place (`cli/tool/references.dart:46-55`). The change adds a private staging file and changes how the permanent file is published. |
| T3 Concurrency | Yes | Each eval test process can build its own binary from the same checkout (`evals/update/fixtures.py:129-131`, `evals/update/fixtures.py:137-141`). |
| T4 Boundaries | No | Rendering and the generated Dart format stay unchanged (`cli/tool/references.dart:17-29`). No interface or format is added. |
| T5 Volume | Yes | Each generation handles two fixed source paths, but their contents are read without a size limit (`cli/tool/references.dart:40-51`). |
| T6 Risk | No | The generated file is reproducible from its two inputs (`cli/tool/references.dart:47-54`). |

TIER: FULL

## Context

See `proposal.md` for the failure in #238. The build calls `writeReferences` before starting the compiler (`cli/tool/build.dart:79-81`). The generator folds CRLF to LF in its inputs and truncates its output as part of the current write (`cli/tool/references.dart:40-54`). The existing drift test already treats CRLF and LF as equivalent (`cli/test/review/references_test.dart:17-27`). The repository has an exclusive, adjacent temp-file and rename pattern (`cli/lib/src/review/records.dart:67-84`). Its feedback record test documents Windows replacement refusals with an open reader (`cli/test/pr/feedback_record_test.dart:568-576`).

## Decisions

### D1: Publish a complete file with an adjacent rename

- **Choice:** Compare the existing file bytes against the rendered UTF-8 bytes, allowing CRLF in place of LF. If they differ, create any missing parent directories, write the rendered bytes to an exclusively created sibling temp file, and rename it over the destination. Do not truncate or remove the destination first. The initial comparison, comparisons after a refused rename, and the rename share the Windows retry budget below.
- **Rejected:** Serialize generators with a checkout lock. It adds shared lock state and does not protect compiler reads against an in-place write.
- **Reversal cost:** low
- **Important:** no. This is local to the build tool and preserves the generated format.
- **Chosen by:** user

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Fix the generator; test it directly | Skip generation for a single caller | low | no | user |
| D1 | Publication | Byte comparison and adjacent temp-file rename | Checkout lock and in-place write | low | no | user |

## Assumptions

None

## Carried constraints

- **C1:** A matching file stays untouched, including CRLF checkouts. Publish changes by renaming a complete sibling file, never by truncating or unlinking the destination first. Kind: invariant. Destination: doc comment: cli/tool/references.dart writeReferences
- **C2:** The two source reads are not a joint snapshot. Do not assume a consistent source pair when edits overlap a build. Kind: deliberate gap. Destination: doc comment: cli/tool/references.dart writeReferences

## Diagrams (FULL)

```mermaid
stateDiagram-v2
  [*] --> Compared
  Compared --> Done: matching file
  Compared --> Staged: missing or different file
  Staged --> Done: replace destination
  Staged --> Failed: remove owned temp, report error
```

```mermaid
sequenceDiagram
  participant A as Generator A
  participant B as Generator B
  participant D as Destination
  A->>D: Compare current content
  B->>D: Compare current content
  A->>A: Write private temp A
  B->>B: Write private temp B
  A->>D: Rename complete file A
  B->>D: Rename complete file B if still needed
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Review brief and schema | Source files maintained in the checkout | Checkout | Source edits | The two skill reference files |
| Staged output | The generator that exclusively creates its sibling temp file | One generation | Rename or clean up on failure | Its rendered bytes |
| Published output | Any generator may replace it atomically; builds of the same checkout inputs render the same bytes | Checkout | The next generation replaces a mismatch | The two skill reference files |

## Failure & Visibility (FULL)

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Reference generator | Read, write, or rename fails | Retry only the Windows errors listed below. Report other or persistent I/O errors. Remove only the temp file this writer created, without masking the error that ended the operation. | Yes. A rerun compares the current file again. | The build process and its caller |
| Reference generator | Process dies before rename | The destination stays unchanged. A killed writer may leave its private temp; another run does not use it. | Yes | The build caller sees the failed process. |

## Resource Bounds (FULL)

| Queue / buffer / cache / transfer | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Generation | Per writer: two source strings, the rendered string, its UTF-8 bytes, and at most one read of the current file in memory at a time. One temp file on disk per writer with changed content. | No shared queue. Input sizes have no fixed cap because these are checkout source files. A forced kill can leave one orphan per killed writer. | No added deadline for normal I/O. | Larger inputs take proportionally more I/O and memory. Concurrent writers do not share staging files. Repeated kills can leave a proportionate number of private files. |
| Windows sharing retry | Retry error 32 (`ERROR_SHARING_VIOLATION`) for an initial or later output read or for rename. Retry error 5 (`ERROR_ACCESS_DENIED`) only on rename. After a refused rename, stop if a peer published matching bytes. | Report persistent refusal, preserving the destination. Compare failures other than error 32 are reported without retry. | One retry budget per writer, five seconds from its first refusal, with a 20 ms pause between attempts. | At most one read per comparison. Each refusing writer can reread stale output once per pause within its budget, so contention work scales with the file size and number of refusing writers. |

## Flow & State Gaps (FULL)

A writer closes its staged file before renaming it. Successful opens see the previous complete file or the new complete file. If two writers both see stale output, either may publish first; with the same source files the results match. A kill before publication cannot expose the staged bytes at the destination. See C2 for source edits.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Adjacent staging and atomic rename | Yes | #238 shows that a compiler can read an incomplete output before the build reports a write problem. | Replacing the shared generated file with per-build output would remove the shared destination. |
| Windows sharing retry | Yes | The existing reader test handles Win32 error 32 during replacement (`cli/test/pr/feedback_record_test.dart:109-119`). A local probe on Dart 3.13.7 held the destination with `File.openSync()` and `File.renameSync()` returned Win32 error 5; a persistent access denial still fails within the budget. | A replacement API proven to succeed with the pinned compiler's open files would remove the retry. |
| Shared lock and stale-temp sweep | No | Each writer owns its own temporary file. Another writer can publish without taking it over, and unchanged builds write nothing. | Repeated killed builds leaving enough temp files to affect checkouts. |

## Risks / Trade-offs

The Windows runner must replace an existing file without clearing its destination first. The pinned Windows, Linux and macOS CI jobs run the Dart tests (`.github/workflows/sw-build.yml:26-40`, `.github/workflows/sw-build.yml:63-66`). Test an existing stale file, an absent output directory, and concurrent generators with a start barrier. A hard link to the stale file detects an in-place write; inspection of the publisher confirms it never unlinks the destination before rename. On Windows, inject one error 32 into the first output read and verify the next read succeeds without rewriting matching bytes. No test launches the compiler or asserts elapsed time.

## ADRs

- **In force, constraining this change:** 0025, 0026, 0027.
- **To record during apply:** none.
