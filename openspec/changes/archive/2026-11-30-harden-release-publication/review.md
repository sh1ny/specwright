# Review

## Metadata

- **Round:** 4, FULL design re-review after the strict stitched-spec repair.
- **Prior round:** Round 3 approved the full design after the batch release requirement was shortened.
- **Reviewer:** Codex
- **Reviewed:** Prior review, design, proposal, both delta specs, the relevant `native-cli` baseline requirements, the task test map, and the working-tree diff. The strict stitched-spec eval and strict change validation were reported as passing. I did not rerun them or modify files.

## Findings

### Critical (blocking)

None.

### Moderate

None. The repair preserves the four approved release constraints and their testable outcomes.

- **Action pins.** The delta still requires full upstream commit SHAs and verification against the version in each comment. The runner repair checks that the expected artifact actions are present, and the separate pin assertion still checks their refs.
- **Source and retries.** Build, verification, and attachment use one resolved commit. The scenarios retain the five-target checksum, version, and skill interface checks, plus quarantine checks on both macOS targets. They cover event-commit mismatch, moved or missing tags, reuse of verified artifacts on retry, and refusal to replace a retained artifact on a same-SHA rebuild. The older-tag scenario still exercises the helper from the workflow revision.
- **Checksum seal.** The manifest still uploads last, after read-back of every required asset. The baseline retains the notice rule from `0.30.0`. A sealed rerun checks exact manifest names and digests against published bytes and performs zero uploads. The scenarios also retain same-tag serialization and failure when a manual run targets a tag with no release.
- **Batch recovery.** The unchanged `releases` delta applies the published-state and exact-body checks on initial lookup, create conflict, and cutoff read-back. A final-LF difference still triggers refusal. The design retains the distinct cutoff outcomes for absence and unreadable evidence, with no edits to an existing release.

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
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NSwic2NvcGVfcm91bmQiOjUsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkJpbmQgcmV0cnkgYXJ0aWZhY3RzIGFuZCBwdWJsaXNoZWQgZXZlbnRzIHRvIHRoZSBzb3VyY2UgU0hBOyBydW4gb2xkLXRhZyBhdHRhY2htZW50IHdpdGggdGhlIHdvcmtmbG93LXJldmlzaW9uIGhlbHBlcjsgc3BlY2lmeSBleGFjdCByZWFkLWJhY2sgZXZpZGVuY2UsIHBhcnNlciBib3VuZHMsIGNhcnJpZWQgY29uc3RyYWludHMgYW5kIGNvdmVyYWdlIn0seyJyb3VuZCI6MywicmVwYWlycyI6IlJlcXVpcmUgaW1tdXRhYmxlIHZlcmlmaWVkIGluc3RhbmNlcyBhY3Jvc3MgcmV0cmllcywgdmVyaWZ5IHVwc3RyZWFtIHZlcnNpb24tdG8tU0hBIGNvcnJlc3BvbmRlbmNlLCBjb3JyZWN0IHRoZSBUNSBjaXRhdGlvbiBhbmQgcGluIGV4YWN0IHJlY292ZXJ5IG91dGNvbWVzIGFuZCBhc3NlcnRpb24gb3JkZXIifSx7InJvdW5kIjo0LCJyZXBhaXJzIjoiQ29uZGVuc2UgdGhlIGJhdGNoIHJlcXVpcmVtZW50IHRvIHBhc3Mgc3RyaWN0IE9wZW5TcGVjIHZhbGlkYXRpb247IGFsbCBhY2NlcHRhbmNlIGFuZCBmYWlsdXJlIHNjZW5hcmlvcyByZW1haW4gdW5jaGFuZ2VkIn0seyJyb3VuZCI6NSwicmVwYWlycyI6IkNvbmRlbnNlIHRoZSB0d28gbmF0aXZlIENMSSByZXF1aXJlbWVudHMgdG8gcGFzcyBzdGl0Y2hlZC1zcGVjIENJOyBrZWVwIHJlamVjdC9yZXRyeSBhbmQgcGxhdGZvcm0gY2hlY2tzIGluIHRoZSBzY2VuYXJpb3MifV19 -->

## Review progress

- Validated round: 5 (scope round 5)
- Repairs before round 2: "Bind retry artifacts and published events to the source SHA; run old-tag attachment with the workflow-revision helper; specify exact read-back evidence, parser bounds, carried constraints and coverage"
- Repairs before round 3: "Require immutable verified instances across retries, verify upstream version-to-SHA correspondence, correct the T5 citation and pin exact recovery outcomes and assertion order"
- Repairs before round 4: "Condense the batch requirement to pass strict OpenSpec validation; all acceptance and failure scenarios remain unchanged"
- Repairs before round 5: "Condense the two native CLI requirements to pass stitched-spec CI; keep reject/retry and platform checks in the scenarios"
