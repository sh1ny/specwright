# Review

## Metadata

- **Round:** 2, required-change recheck
- **Prior round:** `APPROVE_WITH_CHANGES`, with one required change remaining.
- **Reviewer:** Codex
- **Reviewed:** The Required Changes section of `review.md` and the revised Verification section of `design.md`, scoped to the honest publisher’s manual commit check and the integrity of release downloads.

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

1. Confirmed. Verification requires stderr to identify the tag, actual commit, and expected commit on a valid mismatch. A matching SHA in either letter case must write exactly `sha=<peeled commit>` to `GITHUB_OUTPUT`. [Design verification](/F:/Dev/Orca/Workspace/specwright/harden-release-publication/openspec/changes/require-dispatch-commit/design.md:98)

CHANGES_APPLIED: yes

## Rebuttals

None.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Mywic2NvcGVfcm91bmQiOjMsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkFsaWduIHRoZSBleGlzdGluZyByZXRyeSBndWFyYW50ZWUgYW5kIHNwZWNpZnkgZGlzcGF0Y2ggYW5kIHJlc29sdmVyIGVycm9yIGV2aWRlbmNlLCBleGFjdCBTSEEgb3V0cHV0LCBhbmQgaW5wdXQgYm91bmRhcmllcyJ9LHsicm91bmQiOjMsInJlcGFpcnMiOiJOYW1lIHN0ZGVyciBhbmQgdGhlIGxpdGVyYWwgR0lUSFVCX09VVFBVVCBsaW5lIGluIHRoZSB2ZXJpZmljYXRpb24gcGxhbiJ9XX0= -->

## Review progress

- Validated round: 3 (scope round 3)
- Repairs before round 2: "Align the existing retry guarantee and specify dispatch and resolver error evidence, exact SHA output, and input boundaries"
- Repairs before round 3: "Name stderr and the literal GITHUB_OUTPUT line in the verification plan"
