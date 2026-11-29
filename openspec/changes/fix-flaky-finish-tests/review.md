# Review

## Metadata

- **Round:** 6
- **Prior round:** Round 5 required four edits. The owner authorized one scoped repair pass and a full review of the resulting design.
- **Reviewer:** Codex
- **Reviewed:** `.openspec.yaml`, proposal, design, round 5 review, tasks, tracked schema and review template, cited source, and ADRs 0014, 0043, and 0044. Original fixture citations were checked at `ed76fc06`. I used the recorded A2 verification. This was a read-only design review. The planned checks below describe acceptance criteria for implementation.

## Findings

### Critical (blocking)

None.

### Moderate

None. All four round 5 findings are resolved in the design and tasks.

1. A2 records the completed runner source check, cites the `test_api` 0.7.15 pin, and records the barrier regression’s red result. Task 1.1 references that evidence, and task 1.3 retains verification of the lifetime regression. [Design](openspec/changes/fix-flaky-finish-tests/design.md#L58) · [Tasks](openspec/changes/fix-flaky-finish-tests/tasks.md#L15)
2. The design gives both character and UTF-8 byte counts for the original and proposed components. C3 requires real path creation and staging, a separate component-size check, and byte and character checks on the complete `jj commit` argv. The cited planner code supports the sizing formula and the expected refusal. [Design](openspec/changes/fix-flaky-finish-tests/design.md#L67) · [Planner](cli/lib/src/finish/undo_plan.dart#L1728)
3. C4 specifies NUL-delimited staged paths. The planned negative test checks that setup names the missing archive path and leaves HEAD at its pre-archive tip. [Design](openspec/changes/fix-flaky-finish-tests/design.md#L68) · [Test map](openspec/changes/fix-flaky-finish-tests/tasks.md#L10)
4. D2 and the test map require the regression to release the barrier in `finally` and drain the body and cleanup futures even if an ordering assertion fails. [Design](openspec/changes/fix-flaky-finish-tests/design.md#L37) · [Test map](openspec/changes/fix-flaky-finish-tests/tasks.md#L7)

FULL is warranted by the subprocess chain and teardown ordering. Each fixture owns its root and environment until its full body settles. The design accounts for setup, launch, and output failures, uses no retries, and documents the CI deadline for a true hang. The mechanism ledger supports one isolated CLI child for the affected planner case. That child preserves the real state probe, version check, and staged-index refusal. C5 checks the hidden-diff precondition with a tracked gitlink update. The test-only scope supports `skip_specs: true`, the planned outcomes are directly assertable, and C1–C6 each have one destination and a corresponding task. The existing suite-map rule covers the planned helper. No still-applicable earlier finding remains open.

### Suggestions

None.

## Verdict

VERDICT: APPROVE

## Required Changes

None.

CHANGES_APPLIED: n/a

## Rebuttals

None.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Niwic2NvcGVfcm91bmQiOjYsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiUmV0YWluIHRoZSBjb21wbGV0ZSB0ZXN0IGJvZHkgdGhyb3VnaCB0ZWFyZG93biBhbmQgdmVyaWZ5IGV2ZW50IG9yZGVyOyBpc29sYXRlIHNldHVwIHdpdGhvdXQgY2hhbmdpbmcgcGxhbm5lci9zdGVwIGJlaGF2aW9yOyBkb2N1bWVudCB0aGUgbG9jYWwgaGFuZyBsaW1pdGF0aW9uIGFuZCBwcmVzZXJ2ZSByZWFsIFVURi04IGFuZCBnaXRsaW5rIGNvdmVyYWdlLiJ9LHsicm91bmQiOjMsInJlcGFpcnMiOiJSZWNvcmQgQzQgYW5kIEM1IHdpdGggZXhhY3Qgc3RhZ2VkLWluZGV4IGFuZCBnaXRsaW5rIGNoZWNrcy4gQ2l0ZSBhbmQgc3RhdGUgdGhlIHBsYW5uZXIgUE9TSVggc2l6aW5nIGZvcm11bGEgaW4gQzMuIn0seyJyb3VuZCI6NCwicmVwYWlycyI6Ik93bmVyLWFwcHJvdmVkIEQzOiBwcmVzZXJ2ZSB0aGUgcmVhbCBzdGF0ZSBwcm9iZSB3aXRoIGFuIGlzb2xhdGVkIGV4aXN0aW5nIENMSSBwcm9jZXNzIGZvciB0aGUgYWZmZWN0ZWQgcGxhbm5lciBjYXNlLiJ9LHsicm91bmQiOjQsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiQ29tcGxldGUgc3RhdGUtcHJvYmUgY2l0YXRpb25zOyBleHBsYWluIHRoZSBDTEkgZW52aXJvbm1lbnQgYm91bmRhcnkgYW5kIHF1YWxpZnkgZGlyZWN0IGNvbW1hbmRzOyBkb2N1bWVudCBzdGFydHVwLCBKU09OIGFuZCBzdHJlYW0gZGlhZ25vc3RpY3MgYW5kIGhhbmcgbGltaXRzOyBzZXBhcmF0ZSBwaW5uZWQtcnVubmVyIGV2aWRlbmNlIGZyb20gdGhlIHRlYXJkb3duIGludmFyaWFudC4gVGVzdC1vbmx5LiJ9LHsicm91bmQiOjUsInJlcGFpcnMiOiJDb21wbGV0ZSBzdGF0ZSBlbnZpcm9ubWVudCBjaXRhdGlvbnMsIHJldGFpbiB0aGUgQ0xJIGJvdW5kYXJ5IGluIEM2LCBkb2N1bWVudCBsYXVuY2ggYW5kIHN0cmVhbSBmYWlsdXJlcyBhbmQgaGFuZyBsaW1pdHMsIGFuZCBzZXBhcmF0ZSBwaW5uZWQgcnVubmVyIGV2aWRlbmNlIGZyb20gZGVsZXRpb24gb3JkZXIuIn0seyJyb3VuZCI6NSwiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJSZWZlcmVuY2UgY29tcGxldGVkIEEyIGFuZCByZWQgYmFycmllciBldmlkZW5jZTsgdmVyaWZ5IHN0YWdlZCByZWFsIHBhdGhzIGFuZCBzdGF0ZSAyMDQgdmVyc3VzIDI1MyBVVEYtOCBieXRlczsgYWRkIGEgbmVnYXRpdmUgYXJjaGl2ZS1wcmVjb25kaXRpb24gdGVzdCB3aXRoIE5VTC1kZWxpbWl0ZWQgY29tcGFyaXNvbjsgcmVsZWFzZSBhbmQgZHJhaW4gdGhlIGJhcnJpZXIgaW4gZmluYWxseS4ifSx7InJvdW5kIjo2LCJyZXBhaXJzIjoiUmVjb3JkIEEyIGFuZCByZWQgZXZpZGVuY2UsIGNoZWNrIGJ5dGUgbGltaXRzIGFuZCBzdGFnZWQgcGF0aHMgaW5kZXBlbmRlbnRseSwgdGVzdCBhIG1pc3Npbmcgc3RhZ2VkIGFyY2hpdmUgYWRkaXRpb24gYW5kIGd1YXJhbnRlZSBiYXJyaWVyIHJlbGVhc2UgYW5kIGRyYWluLiJ9XX0= -->

## Review progress

- Validated round: 6 (scope round 6)
- Repairs before round 2: "Retain the complete test body through teardown and verify event order; isolate setup without changing planner/step behavior; document the local hang limitation and preserve real UTF-8 and gitlink coverage."
- Repairs before round 3: "Record C4 and C5 with exact staged-index and gitlink checks. Cite and state the planner POSIX sizing formula in C3."
- Repairs before round 4: "Owner-approved D3: preserve the real state probe with an isolated existing CLI process for the affected planner case."
- Owner round 4: `scoped-pass` — "Complete state-probe citations; explain the CLI environment boundary and qualify direct commands; document startup, JSON and stream diagnostics and hang limits; separate pinned-runner evidence from the teardown invariant. Test-only."
- Repairs before round 5: "Complete state environment citations, retain the CLI boundary in C6, document launch and stream failures and hang limits, and separate pinned runner evidence from deletion order."
- Owner round 5: `scoped-pass` — "Reference completed A2 and red barrier evidence; verify staged real paths and state 204 versus 253 UTF-8 bytes; add a negative archive-precondition test with NUL-delimited comparison; release and drain the barrier in finally."
- Repairs before round 6: "Record A2 and red evidence, check byte limits and staged paths independently, test a missing staged archive addition and guarantee barrier release and drain."
