# Review confirmation for `edit-batch-notes`

VERDICT: APPROVE_WITH_CHANGES

CHANGES_APPLIED: yes

Confirmed all five Required Changes from `openspec/changes/edit-batch-notes/review.md` against the revised proposal, design, release spec, and cited tracked source. The design’s Verification map is the proposed test plan. CLI help, publisher instructions, and automated checks are implementation work. The checkout was left untouched.

## Required changes confirmed

1. **Preview return point.** Preview runs the existing pre-branch checks with index-preserving reads and returns immediately before `branch-create`. Import validates the path and draft before branch creation. `openspec/changes/edit-batch-notes/design.md` · `cli/lib/src/release/prepare.dart:96-110` · `cli/lib/src/release/prepare.dart:149-197`
2. **Preview and import use the same format.** Preview applies the committed-notes validator and the 1 MiB limit to the complete document, including the header. If validation fails, preview reports the reason without emitting a draft. Default prepare still generates and commits the notes. `openspec/changes/edit-batch-notes/design.md` · `openspec/changes/edit-batch-notes/specs/releases/spec.md` · `cli/lib/src/release/batch_notes.dart:79-105`
3. **Option and file errors.** The design requires usage errors for conflicting options and missing or empty paths, including a flag supplied as the path. It accepts absolute paths and resolves relative paths from the invocation directory. It rejects symlinks and other non-regular inputs before opening, detects short reads and growth within the bounded read, closes the handle on failure, and reports draft errors with the path and reason. `openspec/changes/edit-batch-notes/design.md` · `openspec/changes/edit-batch-notes/specs/releases/spec.md` · `cli/lib/src/release/commands.dart:82-108`
4. **Preview response and publisher instructions.** The spec defines `ok`, `preview: true`, `version`, `prepared_main`, `draft`, `range`, and `warnings`, with no candidate branch, commit, or handoff. The design plans CLI help and publisher instructions for saving the decoded `draft` as UTF-8 and reusing the same version and options. The header binds main only. `openspec/changes/edit-batch-notes/design.md` · `openspec/changes/edit-batch-notes/specs/releases/spec.md` · `cli/lib/src/release/prepare.dart:305-340`
5. **Source citations and verification.** The corrected citations reach the notes write, committed path and blob comparisons, and publish’s extraction of the selected commit and notes. The Verification map covers the unchanged round trip, skip-worktree refusal, malformed options, path and byte boundaries, and no-write checks. It also checks that fresh publication uses the exact edited body in the first tag annotation and new GitHub release. The release spec preserves the existing ship binding, first-main selection, and tag rules. `openspec/changes/edit-batch-notes/design.md` · `openspec/changes/edit-batch-notes/specs/releases/spec.md` · `cli/lib/src/release/prepare.dart:216-224` · `cli/lib/src/release/prepare.dart:275-295` · `cli/lib/src/release/publish.dart:61-63`

## New nonblocking observations

- The Verification map explicitly tests the import size limit. A generated preview over 1 MiB would directly exercise the separate preview error path and verify that it returns no draft. `openspec/changes/edit-batch-notes/design.md`

Waived under the owner's release fix budget. Follow-up: [#296](https://github.com/sh1ny/specwright/issues/296).

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Miwic2NvcGVfcm91bmQiOjIsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkNsYXJpZmllZCB0aGUgcHJldmlldyByZXR1cm4gcG9pbnQsIHNoYXJlZCB2YWxpZGF0aW9uIGFuZCBsaW1pdHMsIGZpbGUgYW5kIHVzYWdlIGVycm9ycywgSlNPTiBhbmQgZXh0cmFjdGlvbiBjb250cmFjdCwgYW5kIHNjZW5hcmlvIHRlc3QgbWFwOyBjb3JyZWN0ZWQgc291cmNlIGNpdGF0aW9ucy4ifV19 -->

## Review progress

- Validated round: 2 (scope round 2)
- Repairs before round 2: "Clarified the preview return point, shared validation and limits, file and usage errors, JSON and extraction contract, and scenario test map; corrected source citations."
