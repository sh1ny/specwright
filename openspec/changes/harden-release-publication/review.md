# Review

## Metadata

- **Round:** 3, full design re-review after the strict validation repair
- **Prior round:** Round 2 confirmation verified all four required edits.
- **Reviewer:** Codex
- **Reviewed:** Proposal, FULL design, both delta specs, round 2 confirmation, task test map, cited tracked code and baseline specs, and ADRs 0010, 0032, and 0047. I checked the recorded upstream pin evidence. I did not query upstream, run tests, or write files.

## Findings

### Critical (blocking)

None.

### Moderate

None.

The repaired lead paragraph is 409 characters and preserves exact equality with the approved notes at the release commit. The unchanged final-LF scenario still requires refusal when that LF is the only difference. The same published-state and exact-body checks govern the initial lookup, create-conflict read-back, and cutoff read-back. After a cutoff, absence preserves the original cutoff, and malformed or unreadable evidence leaves the outcome unknown. Existing releases remain read-only, and per-change publishing and read-only status retain their existing behavior.

The design assigns authority for the resolved commit, verified artifacts, approved notes, and published bytes. It covers failure reporting, bounded reads, immutable artifact reuse, and the live tag check before attachment. A sealed release is checked against its published bytes and receives zero uploads on success or failure. The tracked references support the design, the decisions fit the three ADRs, and all four carried constraints have a spec destination. The mechanism ledger stays within the four release findings.

The test map covers every delta scenario. The verification plan checks write counts and operation order, injects cutoffs after recording the relevant operation, and uses elapsed time only as a hang guard. That keeps the assertions independent of Windows process timing.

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
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NCwic2NvcGVfcm91bmQiOjQsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkJpbmQgcmV0cnkgYXJ0aWZhY3RzIGFuZCBwdWJsaXNoZWQgZXZlbnRzIHRvIHRoZSBzb3VyY2UgU0hBOyBydW4gb2xkLXRhZyBhdHRhY2htZW50IHdpdGggdGhlIHdvcmtmbG93LXJldmlzaW9uIGhlbHBlcjsgc3BlY2lmeSBleGFjdCByZWFkLWJhY2sgZXZpZGVuY2UsIHBhcnNlciBib3VuZHMsIGNhcnJpZWQgY29uc3RyYWludHMgYW5kIGNvdmVyYWdlIn0seyJyb3VuZCI6MywicmVwYWlycyI6IlJlcXVpcmUgaW1tdXRhYmxlIHZlcmlmaWVkIGluc3RhbmNlcyBhY3Jvc3MgcmV0cmllcywgdmVyaWZ5IHVwc3RyZWFtIHZlcnNpb24tdG8tU0hBIGNvcnJlc3BvbmRlbmNlLCBjb3JyZWN0IHRoZSBUNSBjaXRhdGlvbiBhbmQgcGluIGV4YWN0IHJlY292ZXJ5IG91dGNvbWVzIGFuZCBhc3NlcnRpb24gb3JkZXIifSx7InJvdW5kIjo0LCJyZXBhaXJzIjoiQ29uZGVuc2UgdGhlIGJhdGNoIHJlcXVpcmVtZW50IHRvIHBhc3Mgc3RyaWN0IE9wZW5TcGVjIHZhbGlkYXRpb247IGFsbCBhY2NlcHRhbmNlIGFuZCBmYWlsdXJlIHNjZW5hcmlvcyByZW1haW4gdW5jaGFuZ2VkIn1dfQ== -->

## Review progress

- Validated round: 4 (scope round 4)
- Repairs before round 2: "Bind retry artifacts and published events to the source SHA; run old-tag attachment with the workflow-revision helper; specify exact read-back evidence, parser bounds, carried constraints and coverage"
- Repairs before round 3: "Require immutable verified instances across retries, verify upstream version-to-SHA correspondence, correct the T5 citation and pin exact recovery outcomes and assertion order"
- Repairs before round 4: "Condense the batch requirement to pass strict OpenSpec validation; all acceptance and failure scenarios remain unchanged"
