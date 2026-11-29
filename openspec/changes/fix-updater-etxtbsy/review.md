# Review

## Metadata

- **Round:** 5
- **Prior round:** Round 4 approved with three required changes.
- **Reviewer:** Codex, direct read-only review
- **Reviewed:** The current proposal, `.openspec.yaml`, `design.md`, and round 4 `review.md` on `bugfix/fix-updater-etxtbsy` at `b1a749b9`. Applied the FULL checklist to the current design and checked the three repairs against local source. No implementation skills applied.

## Findings

### Critical (blocking)

None.

### Moderate

1. The sweep row gives the correct `file_operation_failed` outcome for either post-check hash read, but its citation ends at line 325. The notice hash is on line 326, outside the cited range. The FULL checklist requires the cited source to support both reads. [Failure & Visibility](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/openspec/changes/fix-updater-etxtbsy/design.md:125) · [Notice hash](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/cli/lib/src/update/sw_install.dart:326)

### Suggestions

None.

## Verdict

VERDICT: APPROVE_WITH_CHANGES

## Required Changes

1. Extend the post-check hash citation in the sweep row from `sw_install.dart:315-325` to `sw_install.dart:315-327` so it covers both hash reads before placement.

CHANGES_APPLIED: no

## Rebuttals

- **Round 4 item 1 resolved.** The Linux copy caller catches pre-start `Unrepresentable` and maps it to `FileSystemException` with fixed text within 4 KiB. The command returns `file_operation_failed` and attempts stage cleanup. The generic launcher retains its existing refusal behavior.
- **Round 4 item 2 behavior verified.** Loss of the stage during notice copy returns `file_operation_failed`. A missing executable at version-check entry or a failed launch returns `sw_check_failed`. A missing staged executable or notice at its post-check hash read returns `file_operation_failed` before placement. The citation correction above remains.
- **Round 4 item 3 resolved.** C3 requires Linux production copy to launch the running image through `/proc/self/exe` after pathname replacement and names ADR 0046 as its sole destination.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NSwic2NvcGVfcm91bmQiOjUsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiU3BlY2lmaWVkIERhcnQgdGVzdCBoZWxwZXIgaW5qZWN0aW9uIGFuZCBjb21waWxlZCBDTEkgY292ZXJhZ2U7IGFkZGVkIGdhdGVkIHN0YWdpbmcgYW5kIGZhaWx1cmUgdGVzdHMsIGhvbGRlciB0ZWFyZG93biwgcnVudGltZSBldmlkZW5jZSB2ZXJpZmljYXRpb24sIGFuZCBmaXh0dXJlIGlub2RlIGludmFyaWFudC4ifSx7InJvdW5kIjozLCJyZXBhaXJzIjoiUGlubmVkIHRoZSBoZWxwZXIgdG8gL3Byb2Mvc2VsZi9leGUgd2l0aCBhIExpbnV4IEFSTTY0IGRpc3BhdGNoIHRlc3Q7IHNwZWNpZmllZCBjaGlsZCBjbGVhbnVwIGFuZCB0d28gZ2F0ZSBldmVudHMsIGZhaWxlZCBzdGFydCBhbmQgbm9uemVybyBleGl0LCBjYXBwZWQgZGlhZ25vc3RpYyBzdHJlYW1zLCBhbmQgdGhlIGFnZS1vbmx5IHN3ZWVwLiJ9LHsicm91bmQiOjMsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgaXRlbSAxMzkgYXBwcm92ZWQgb25lIG1vcmUgcGFzcyBsaW1pdGVkIHRvIG9ic2VydmluZyByZWFsIHZlcnNpb24gbGF1bmNoZXMgYXQgYm90aCBzdGFnaW5nIGJhcnJpZXJzIHZpYSB0aGUgZXhpc3RpbmcgcHJvY2Vzcy1zdGFydCBzZWFtIGFuZCBib3VuZGluZyByZXBvcnRlZCBjb3B5IGRpYWdub3N0aWNzIHRvIDQgS2lCLCB3aXRoIGEgZml4ZWQgb3ZlcmZsb3cgZXJyb3IuIn0seyJyb3VuZCI6NCwicmVwYWlycyI6IlJlY29yZGVkIG93bmVyIGRlY2lzaW9uIEQzOyBhc3NlcnQgemVybyByZWFsIHZlcnNpb24gc3RhcnRzIGF0IGJvdGggYmFycmllcnMgYW5kIG9uZSBhZnRlciBzdWNjZXNzOyB1c2UgYSBmaXhlZCBlcnJvciBvbiBvdmVyZmxvdyBhbmQgZm9yd2FyZCBhdCBtb3N0IDQgS2lCIG9mIHZhbGlkIFVURi04IGRpYWdub3N0aWNzLiJ9LHsicm91bmQiOjQsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgaXRlbSAxMzkgYXBwcm92ZWQgb25lIG1vcmUgcGFzcyBsaW1pdGVkIHRvIHRyYW5zbGF0aW5nIHByZS1zdGFydCBVbnJlcHJlc2VudGFibGUgaW50byBib3VuZGVkIGZpbGVfb3BlcmF0aW9uX2ZhaWxlZCwgZG9jdW1lbnRpbmcgZXhpc3RpbmcgYWdlLXN3ZWVwIG91dGNvbWVzLCBhbmQgY2FycnlpbmcgdGhlIGxpdmUgL3Byb2Mvc2VsZi9leGUgaW52YXJpYW50IGludG8gQURSIDAwNDYuIn0seyJyb3VuZCI6NSwicmVwYWlycyI6IlJlY29yZGVkIG93bmVyIGRlY2lzaW9uIEQ0OyBtYXBwZWQgVW5yZXByZXNlbnRhYmxlIHRvIGJvdW5kZWQgZmlsZV9vcGVyYXRpb25fZmFpbGVkLCBkb2N1bWVudGVkIHN0YWdlLXN3ZWVwIGZhaWx1cmVzIGR1cmluZyBjaGVjayBhbmQgaGFzaCByZWFkcywgYW5kIGdhdmUgdGhlIGxpdmUtaW1hZ2UgcnVsZSBBRFIgMDA0NiBhcyBpdHMgY2FycmllZCBkZXN0aW5hdGlvbi4ifV19 -->

## Review progress

- Validated round: 5 (scope round 5)
- Repairs before round 2: "Specified Dart test helper injection and compiled CLI coverage; added gated staging and failure tests, holder teardown, runtime evidence verification, and fixture inode invariant."
- Repairs before round 3: "Pinned the helper to /proc/self/exe with a Linux ARM64 dispatch test; specified child cleanup and two gate events, failed start and nonzero exit, capped diagnostic streams, and the age-only sweep."
- Owner round 3: `scoped-pass` — "Owner item 139 approved one more pass limited to observing real version launches at both staging barriers via the existing process-start seam and bounding reported copy diagnostics to 4 KiB, with a fixed overflow error."
- Repairs before round 4: "Recorded owner decision D3; assert zero real version starts at both barriers and one after success; use a fixed error on overflow and forward at most 4 KiB of valid UTF-8 diagnostics."
- Owner round 4: `scoped-pass` — "Owner item 139 approved one more pass limited to translating pre-start Unrepresentable into bounded file_operation_failed, documenting existing age-sweep outcomes, and carrying the live /proc/self/exe invariant into ADR 0046."
- Repairs before round 5: "Recorded owner decision D4; mapped Unrepresentable to bounded file_operation_failed, documented stage-sweep failures during check and hash reads, and gave the live-image rule ADR 0046 as its carried destination."

## Owner decision

**Item 139: “Fix it and start building”.** The owner closed the design gate at round 5 after the citation was extended to include both hash reads, and authorized apply without another design review. The reviewer’s verdict above remains as issued; pre-ship review still applies.

During apply, the compiled replacement test showed that Dart 3.13.7 could not reopen its unlinked AOT image. The owner chose “Fail cleanly, keep the design”: amend the contract, retain the private same-image copy child, and proceed to pre-ship review once the fail-closed regression passes. This note does not change the reviewer's verdict.
