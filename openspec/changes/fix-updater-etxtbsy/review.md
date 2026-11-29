# Review

## Metadata

- **Round:** 6, Required Changes confirmation
- **Prior round:** FULL review with two required changes.
- **Reviewer:** Codex, direct read-only review
- **Reviewed:** `review.md`, `design.md`, `proposal.md`, the `native-cli` spec delta and original spec, and the cited branches in `file_ops.dart` and `sw_install.dart`.

## Findings

### Critical (blocking)

None.

### Moderate

None outstanding.

### Suggestions

None.

## Verdict

VERDICT: APPROVE_WITH_CHANGES

## Required Changes

1. **Verified D7, the guard scenario, and carried constraint C4.** `copyExecutable` copies in process and returns on non-Linux platforms. The Linux launch passes `source` followed by `target`, where `target` is `destDir` joined with the source basename. The caller creates the private stage and passes it as `destDir`, so the last operand names the staged executable. D7 and the scenario require the guard to fail if the platform gate is removed or the target is redirected to the source, even when the launch count stays the same. C4 carries the site-specific exception into the native-cli launch-site allowlist requirement. [D7](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/openspec/changes/fix-updater-etxtbsy/design.md:76) · [C4](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/openspec/changes/fix-updater-etxtbsy/design.md:109) · [Guard scenario](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/openspec/changes/fix-updater-etxtbsy/specs/native-cli/spec.md:48) · [Copy helper](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/cli/lib/src/update/file_ops.dart:163) · [Staging caller](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/cli/lib/src/update/sw_install.dart:298)
2. **Verified the `native-cli` capability entry and exception scope.** Modified Capabilities names the sole Linux staging launch and its guard. Both repairs keep the exception confined to `/proc/self/exe __copy-executable SOURCE TARGET` at the existing `sw update sw-install --build` staging site. The delta retains the original bounded helper, reviewer deadline, binary checks, and launch prohibitions. [Proposal](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/openspec/changes/fix-updater-etxtbsy/proposal.md:20) · [Spec delta](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/openspec/changes/fix-updater-etxtbsy/specs/native-cli/spec.md:8) · [Original policy](/F:/Dev/Orca/Workspace/specwright/fix-updater-etxtbsy/openspec/specs/native-cli/spec.md:462)

CHANGES_APPLIED: yes

## Rebuttals

Both round 6 findings are resolved in the design artifacts. Scanner implementation is still pending.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Nywic2NvcGVfcm91bmQiOjIsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IlNwZWNpZmllZCBEYXJ0IHRlc3QgaGVscGVyIGluamVjdGlvbiBhbmQgY29tcGlsZWQgQ0xJIGNvdmVyYWdlOyBhZGRlZCBnYXRlZCBzdGFnaW5nIGFuZCBmYWlsdXJlIHRlc3RzLCBob2xkZXIgdGVhcmRvd24sIHJ1bnRpbWUgZXZpZGVuY2UgdmVyaWZpY2F0aW9uLCBhbmQgZml4dHVyZSBpbm9kZSBpbnZhcmlhbnQuIn0seyJyb3VuZCI6MywicmVwYWlycyI6IlBpbm5lZCB0aGUgaGVscGVyIHRvIC9wcm9jL3NlbGYvZXhlIHdpdGggYSBMaW51eCBBUk02NCBkaXNwYXRjaCB0ZXN0OyBzcGVjaWZpZWQgY2hpbGQgY2xlYW51cCBhbmQgdHdvIGdhdGUgZXZlbnRzLCBmYWlsZWQgc3RhcnQgYW5kIG5vbnplcm8gZXhpdCwgY2FwcGVkIGRpYWdub3N0aWMgc3RyZWFtcywgYW5kIHRoZSBhZ2Utb25seSBzd2VlcC4ifSx7InJvdW5kIjozLCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyIGl0ZW0gMTM5IGFwcHJvdmVkIG9uZSBtb3JlIHBhc3MgbGltaXRlZCB0byBvYnNlcnZpbmcgcmVhbCB2ZXJzaW9uIGxhdW5jaGVzIGF0IGJvdGggc3RhZ2luZyBiYXJyaWVycyB2aWEgdGhlIGV4aXN0aW5nIHByb2Nlc3Mtc3RhcnQgc2VhbSBhbmQgYm91bmRpbmcgcmVwb3J0ZWQgY29weSBkaWFnbm9zdGljcyB0byA0IEtpQiwgd2l0aCBhIGZpeGVkIG92ZXJmbG93IGVycm9yLiJ9LHsicm91bmQiOjQsInJlcGFpcnMiOiJSZWNvcmRlZCBvd25lciBkZWNpc2lvbiBEMzsgYXNzZXJ0IHplcm8gcmVhbCB2ZXJzaW9uIHN0YXJ0cyBhdCBib3RoIGJhcnJpZXJzIGFuZCBvbmUgYWZ0ZXIgc3VjY2VzczsgdXNlIGEgZml4ZWQgZXJyb3Igb24gb3ZlcmZsb3cgYW5kIGZvcndhcmQgYXQgbW9zdCA0IEtpQiBvZiB2YWxpZCBVVEYtOCBkaWFnbm9zdGljcy4ifSx7InJvdW5kIjo0LCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyIGl0ZW0gMTM5IGFwcHJvdmVkIG9uZSBtb3JlIHBhc3MgbGltaXRlZCB0byB0cmFuc2xhdGluZyBwcmUtc3RhcnQgVW5yZXByZXNlbnRhYmxlIGludG8gYm91bmRlZCBmaWxlX29wZXJhdGlvbl9mYWlsZWQsIGRvY3VtZW50aW5nIGV4aXN0aW5nIGFnZS1zd2VlcCBvdXRjb21lcywgYW5kIGNhcnJ5aW5nIHRoZSBsaXZlIC9wcm9jL3NlbGYvZXhlIGludmFyaWFudCBpbnRvIEFEUiAwMDQ2LiJ9LHsicm91bmQiOjUsInJlcGFpcnMiOiJSZWNvcmRlZCBvd25lciBkZWNpc2lvbiBENDsgbWFwcGVkIFVucmVwcmVzZW50YWJsZSB0byBib3VuZGVkIGZpbGVfb3BlcmF0aW9uX2ZhaWxlZCwgZG9jdW1lbnRlZCBzdGFnZS1zd2VlcCBmYWlsdXJlcyBkdXJpbmcgY2hlY2sgYW5kIGhhc2ggcmVhZHMsIGFuZCBnYXZlIHRoZSBsaXZlLWltYWdlIHJ1bGUgQURSIDAwNDYgYXMgaXRzIGNhcnJpZWQgZGVzdGluYXRpb24uIn0seyJyb3VuZCI6NSwiY2hvaWNlIjoic2NvcGUtY2hhbmdlIiwiZGV0YWlsIjoiT3duZXIgaXRlbSAxMzkgYXBwcm92ZWQgYWRkaW5nIG9ubHkgL3Byb2Mvc2VsZi9leGUgX19jb3B5LWV4ZWN1dGFibGUgU09VUkNFIFRBUkdFVCBhdCB0aGUgZXhpc3RpbmcgTGludXggdXBkYXRlciBzaXRlLCB3aXRoIGEgZ3VhcmQgdGVzdCBhbmQgbm8gb3RoZXIgY2hhbmdlIGluIGxhdW5jaCBwb2xpY3kuIn0seyJyb3VuZCI6NiwicmVwYWlycyI6IkQ3IGFuZCBuYXRpdmUtY2xpIGRlbHRhIHJlZ2lzdGVyIHRoZSBhbHJlYWR5IGFwcHJvdmVkIExpbnV4IGNvcHkgY2hpbGQgYXQgaXRzIG9uZSBleGlzdGluZyB1cGRhdGVyIGxhdW5jaCBzaXRlOyBhbGwgb3RoZXIgbGF1bmNoIGxpbWl0cyByZW1haW4gdW5jaGFuZ2VkLiJ9LHsicm91bmQiOjcsInJlcGFpcnMiOiJSZXF1aXJlZCBDaGFuZ2VzOiBndWFyZCB0aGUgbm9uLUxpbnV4IHJldHVybiwgb3JkZXJlZCBvcGVyYW5kcyBhbmQgc3RhZ2VkIHRhcmdldDsgbmFtZSBuYXRpdmUtY2xpIGluIHRoZSBwcm9wb3NhbCBhbmQgYXMgdGhlIGNhcnJpZWQgaW52YXJpYW50IGRlc3RpbmF0aW9uLiJ9XX0= -->

## Review progress

- Validated round: 7 (scope round 2)
- Repairs before round 2: "Specified Dart test helper injection and compiled CLI coverage; added gated staging and failure tests, holder teardown, runtime evidence verification, and fixture inode invariant."
- Repairs before round 3: "Pinned the helper to /proc/self/exe with a Linux ARM64 dispatch test; specified child cleanup and two gate events, failed start and nonzero exit, capped diagnostic streams, and the age-only sweep."
- Owner round 3: `scoped-pass` — "Owner item 139 approved one more pass limited to observing real version launches at both staging barriers via the existing process-start seam and bounding reported copy diagnostics to 4 KiB, with a fixed overflow error."
- Repairs before round 4: "Recorded owner decision D3; assert zero real version starts at both barriers and one after success; use a fixed error on overflow and forward at most 4 KiB of valid UTF-8 diagnostics."
- Owner round 4: `scoped-pass` — "Owner item 139 approved one more pass limited to translating pre-start Unrepresentable into bounded file_operation_failed, documenting existing age-sweep outcomes, and carrying the live /proc/self/exe invariant into ADR 0046."
- Repairs before round 5: "Recorded owner decision D4; mapped Unrepresentable to bounded file_operation_failed, documented stage-sweep failures during check and hash reads, and gave the live-image rule ADR 0046 as its carried destination."
- Owner round 5: `scope-change` — "Owner item 139 approved adding only /proc/self/exe __copy-executable SOURCE TARGET at the existing Linux updater site, with a guard test and no other change in launch policy."
- Repairs before round 6: "D7 and native-cli delta register the already approved Linux copy child at its one existing updater launch site; all other launch limits remain unchanged."
- Repairs before round 7: "Required Changes: guard the non-Linux return, ordered operands and staged target; name native-cli in the proposal and as the carried invariant destination."
