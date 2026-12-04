# Review

## Metadata

- **Round:** 8, full review at the owner checkpoint
- **Prior round:** REVISE, one Critical and three Moderate findings
- **Reviewer:** OMP
- **Reviewed:** Proposal, FULL design, all seven deltas against their main specs, cited docs and tests, install fixtures, suite map, CI filters, settings, and relevant in-force ADRs. Applied the checklist in `schemas/specwright/schema.yaml:512-566` and the review template directly. No shell was available to print the instructions, verify Git tracking or tag history independently, or run strict validation.

## Findings

### Critical (blocking)

None under the owner's scope.

### Moderate

1. **The first-text-block test checks structure, not the whole prompt.** `design.md:75` checks the title and eight step headings. A text block containing just those lines, placed above the actual prompt, passes that check even though the bootstrap reader selects the outline (`evals/update/test_bootstrap.py:47-51`). The new failure scenario in `specs/install-update/spec.md:10-12` promises a diagnostic for any preceding text block that is not the prompt. Narrow that scenario to a block without the required title or headings. D7 already checks the actual prompt bytes for this move.
2. **The proposal omits files the design says it will edit.** `proposal.md:41-45` omits `grade.py` and `test_grade.py` from D8 and `openspec/specwright.yaml` from C2. It also says no version file changes, but `README.md` is a configured version file (`openspec/specwright.yaml:131-133`). List the omitted files and say no version *value* changes.

### Suggestions

None.

## Round 7 disposition

| Finding | Disposition |
|---|---|
| The prose check can accept a missing or wrong top-level default | Resolved for this change by the owner-approved scope reduction. The delta only moves the documentation reference and retains both original scenarios. D2 still moves the top-level default prose and tests the uncommented YAML key separately. The existing prose matcher remains unchanged; issue #326 tracks that weakness. |
| The local-run spec names fewer pages than the test plan | Resolved. The proposal and delta now cover the new pages under `docs/`, and D2 and D3 extend the guard and runner selection to all eight. |
| The Stores note says “see below” after the move | Resolved. D7 replaces it with a relative link to `install.md`. D5 copies that target and the settings template into the fixture. |
| The proposal misstates what readers scroll past | Resolved. It distinguishes the full install section at `README.md:54-625` from the fenced prompt at `:64-608` and locates the first steps at `:626`. |

T4 warrants FULL review. The split adds no runtime writer, concurrency, retry, or resource-bound concern. A2 orders any required rebase before D7's inventory and byte comparison. The one-time link check covers moved links and fixture copies; the external README anchor break is disclosed. D1, D6, and C2 preserve the prompt, warning, and badge contracts of ADRs 0039, 0021, and 0047.

The seven deltas retain all 29 existing scenarios in the requirements they modify. No testable scenario is assigned to a user task. The planned map covers all eight pages with existing targets and does not overlap `docs/adr/**` or `docs/assets/**`. The Dart test edit triggers CLI CI for this PR; guide-only edits do not, as with README-only edits today. The old-tag requirement remains unchanged, and its pre-existing mismatch is outside this review's blocking scope.

## Verdict

VERDICT: APPROVE

CHANGES_APPLIED: n/a

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6OCwic2NvcGVfcm91bmQiOjgsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjozLCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyIGRlbGVnYXRlZCB0aGUgY2hvaWNlIHRvIHRoZSBhZ2VudDogb25lIGZ1bGwgcmV2aWV3IG9mIHRoZSBjdXJyZW50IGRlc2lnbjsgb25seSBmYWlsaW5nIHRlc3RzIG9yIHNwZWNzLCBsb3N0IG9yIHdyb25nIGZhY3RzIGFuZCBicm9rZW4gbGlua3MgYmxvY2sifSx7InJvdW5kIjo0LCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyIG9uIE9yY2EgaXRlbSAyODAgKGV2ZW50IGU3NjAwKTogJ1llcywgZmlmdGggcm91bmQgKGJsb2NraW5nIGZpbmRpbmdzIG9ubHkpJyJ9LHsicm91bmQiOjUsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgb24gT3JjYSBpdGVtIDI4MCAoZXZlbnQgZTc2MTQpOiAnWWVzLCByb3VuZCA2IChibG9ja2luZyBmaW5kaW5ncyBvbmx5KScifSx7InJvdW5kIjo2LCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyIG9uIE9yY2EgaXRlbSAyODAgKGV2ZW50IGU3NjI3KTogJ1llcywgcm91bmQgNyAoYmxvY2tpbmcgZmluZGluZ3Mgb25seSknIn0seyJyb3VuZCI6NywiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJPd25lciBvbiBPcmNhIGl0ZW0gMjgwIChldmVudCBlNzYzOSk6ICdZZXMsIHJvdW5kIDggKGJsb2NraW5nIGZpbmRpbmdzIG9ubHkpJyJ9XX0= -->

## Review progress

- Validated round: 8 (scope round 8)
- Owner round 3: `scoped-pass` — "Owner delegated the choice to the agent: one full review of the current design; only failing tests or specs, lost or wrong facts and broken links block"
- Owner round 4: `scoped-pass` — "Owner on Orca item 280 (event e7600): 'Yes, fifth round (blocking findings only)'"
- Owner round 5: `scoped-pass` — "Owner on Orca item 280 (event e7614): 'Yes, round 6 (blocking findings only)'"
- Owner round 6: `scoped-pass` — "Owner on Orca item 280 (event e7627): 'Yes, round 7 (blocking findings only)'"
- Owner round 7: `scoped-pass` — "Owner on Orca item 280 (event e7639): 'Yes, round 8 (blocking findings only)'"
