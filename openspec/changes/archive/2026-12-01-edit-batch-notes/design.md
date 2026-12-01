# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The existing command parser, preparation and notes module keep their roles. |
| T2 State | No | The editable draft is caller-owned input, not a workflow record. |
| T3 Concurrency | No | Preview and preparation are sequential invocations. |
| T4 Boundaries | Yes | Prepare gains CLI options and an editable-file boundary. |
| T5 Volume | No | Drafts use the existing bounded notes format. |
| T6 Risk | No | The change does not add tag or remote writes. |

TIER: FULL

## Context

- Preparation proves main (`cli/lib/src/release/prepare.dart:51-52`), renders notes before writing version files and notes (`cli/lib/src/release/prepare.dart:130-148`, `cli/lib/src/release/prepare.dart:216-224`), and checks the committed path set and blobs (`cli/lib/src/release/prepare.dart:275-295`).
- Ship checks the destination binding and the branch tip against the prepared commit (`cli/lib/src/release/ship.dart:74-96`). Batch status resolves the first commit carrying the version without a merge-shape check and reads that commit's notes (`cli/lib/src/release/status.dart:73-83`, `cli/lib/src/release/status.dart:125-135`). Publish takes the notes and commit from that document (`cli/lib/src/release/publish.dart:61-63`).
- The existing batch format stores a main SHA comment before the body (`cli/lib/src/release/batch_notes.dart:7-15`) and checks the blob size, encoding, comment, and final LF (`cli/lib/src/release/batch_notes.dart:81-105`). Release's `notes --proposal` resolves from the invocation directory (`cli/lib/src/release/commands.dart:171-176`, `cli/lib/src/release/commands.dart:375-384`).
- Threat model: a trusted publisher editing Markdown may pick an old draft, damage its header, save with CRLF, or run the wrong command. This does not add a remote-write trust boundary or attempt to defend against a malicious maintainer.

## Decisions

### D1: Preview and import the same draft format

- **Choice:** `--preview` returns `draft`, the complete batch notes document. `--notes-file` uses that format as input, accepts CRLF, and rejects a different captured main. Both use the same batch-mode invocation options. Run the prior batch to completion before previewing the next one.
- **Rejected:** An override that accepts only the body. It would drop the draft's main evidence and allow ordinary stale-draft mistakes.
- **Reversal cost:** medium
- **Important:** yes — public CLI and file contract.
- **Chosen by:** user

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Where to edit | Before preparing the candidate | Later notes-only commit | medium | yes | user |
| D1 | Draft boundary | Preview document; import with main check and CRLF normalization | Body-only override | medium | yes | user |

## Assumptions

None.

## Carried constraints

- **C1:** Edit before the release commit is made. Neither preview nor an edited draft changes handoff or publication evidence. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: The edited batch draft uses the existing release handoff.
- **C2:** The draft main check binds main only. Keep the existing sequential publication rules. Kind: deliberate gap. Destination: spec: specs/releases/spec.md → Requirement: The edited batch draft uses the existing release handoff.

## Diagrams (FULL)

```mermaid
sequenceDiagram
  participant P as Publisher
  participant S as sw release prepare
  participant G as Git
  P->>S: --preview
  S->>G: Prove main and read archive range
  S-->>P: Draft document, no handoff
  P->>P: Save draft outside checkout and edit body
  P->>S: --notes-file PATH
  S->>G: Prove main again
  S->>S: Validate the draft and compare its main
  S->>G: Commit version files and edited notes
  S-->>P: Normal handoff to ship
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Editable draft | Publisher | Until used or discarded | A different main requires a fresh preview and reapplying edits | Caller-supplied file; not written by `sw` |
| Prepared release | `sw release prepare` | From normal prepare through landing | Existing branch and candidate checks | Version files and notes at the prepared commit |

## Failure & Visibility (FULL)

| Component | Failure | Recovery and retry | Who finds out |
|---|---|---|---|
| Draft import | Path, bytes or header fail validation | Exit with path/reason before branch creation; correct the file and rerun | CLI caller |
| Main check | Captured main differs | Preview against current main and reapply edits | CLI caller |
| Existing commit path | Fails after branch creation | Existing operation and branch diagnostic; no automatic deletion | CLI caller |
| Preview output | Generated document fails the format or size check | Report the validation error; do not emit a draft or create a release branch | CLI caller |

## Resource Bounds (FULL)

The 1 MiB cap covers the whole document for both preview output and raw draft input. Reject symlinks and other non-regular input before opening. Read at most one byte more than the observed in-bound length; reject fewer or more bytes than expected and close the handle even on refusal. No new polling, retries or network calls. At 10x/100x normal draft size the same bound applies; archive reads retain their existing bounds.

## Flow & State Gaps (FULL)

- Run preview through the existing version, destination, credentials, checkout visibility and backend read gates. Read without refreshing or writing the index. Validate the generated document with the committed-notes validator and return immediately before branch creation. Return the preview fields listed in the spec and no candidate commit or handoff. If generated output cannot be imported, report why instead of returning a draft; normal preparation without options stays unchanged.
- Resolve relative paths against the invocation directory and accept absolute paths. Reject a missing or empty value and conflicting flags at command parsing. Report draft read and format errors with the path and reason. Share the strict document validator with the committed-notes reader; only draft intake normalizes CRLF. Use the same `notesFile` bytes for hashing and writing, and the edited `notes` body in prepare's response.
- Main advancing between invocations is handled by the clean/current checkout check and the SHA comparison. A published predecessor or store tracking ref can change without moving code main; this is not a new coordination protocol. Use the same version and options on both calls after the previous batch is published. If either input changes, preview again.

CLI help and publisher instructions: save the decoded `draft` value as UTF-8 (not the JSON wrapper or quoted string) outside the checkout. Preserve the first comment and final LF. Import with the same version and options, substituting `--notes-file` for `--preview`.

## Verification map

| Scenario | Automated check |
|---|---|
| Preview generates an editable draft without preparing a candidate; An unchanged draft round-trips | `evals/release/test_batch_release.py`, `test_preview_round_trips_without_candidate_writes`: snapshot the checkout and index before preview; import its draft and compare the committed bytes. |
| Preview fails a normal pre-branch gate | Same module, `test_preview_checks_skip_worktree_before_returning_draft`: require the ordinary refusal and no branch, draft, or checkout mutation. |
| Edited draft is committed with the bump | Same module, `test_edited_draft_uses_invocation_path_and_normalizes_crlf`: give `--dir` a different draft at the same relative path, then check committed LF bytes and unchanged input. |
| Stale or invalid draft leaves the checkout unchanged | Same module, `test_invalid_or_stale_draft_does_not_prepare` and `test_draft_size_limit_includes_header`: exercise missing paths, directories, symlinks where available, invalid UTF-8, NUL, broken header, empty/bodyless files, wrong final LF, stale main, the inclusive cap and oversized input. |
| Conflicting options or absent paths are refused | Same module, `test_malformed_draft_options_are_usage_errors`: test conflicting flags, an empty path, a missing value and a flag in place of a path. |
| Shipping an edited batch uses the prepared commit | `evals/release/test_batch_handoff.py`, `test_edited_draft_handoff_pins_commit`: check the pushed commit and returned PR head. |
| Publishing an edited batch uses the committed body | `evals/release/test_batch_publish.py`, `test_publish_uses_exact_edited_draft_body`: prepare and land the candidate, then compare status, the first tag's annotation and the new GitHub release body against the edited notes. |

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Revisit when |
|---|---|---|---|
| Main check | Yes | Late arrivals can otherwise be omitted from the old notes without warning | N/A |
| Shared validator | Yes | An accepted draft should not be rejected as malformed later by ship or publish | N/A |
| New handoff or predecessor receipt | No | Existing immutable handoff covers the final edited bytes; cross-release order is separate (#283) | A change designs the predecessor evidence |

## Risks / Trade-offs

- A publisher may save a draft in the checkout. Use a file outside it so the ordinary clean-checkout gate still applies.
- Help text and README must distinguish preview JSON from the decoded draft value; importing the whole JSON response should fail, not create a candidate.

## ADRs

- **In force:** ADR 0047 and ADR 0010. Notes and version files stay in the same commit, and publish keeps the first-main-commit and immutable-tag rules.
- **To record during apply:** none. This extends preparation without changing either ADR's decision.
