# Review

## Metadata

- **Round:** 4
- **Prior round:** REVISE — two Moderate findings concerning Windows test reliability and the deployment citation and recovery advice.
- **Reviewer:** cross-model CLI (OMP)
- **Reviewed:** `wording-only-approval` proposal, both delta specs, design and round-3 review; current `design-review-gate` and relevant `review-routes` requirements; relevant sections of `openspec/architecture.md` and `openspec/roadmap.md`; ADRs 0007, 0021 and 0044; `cli/lib/src/review/design_progress.dart`; cited ranges of `cli/lib/src/review/run.dart`; `evals/review-routes/test_design_review.py` and `OutputBound` in `test_review_run.py`; the schema's review instruction, review template and three named reviewer agents. All cited ranges were read. The available tools did not permit independent Git tracking and symlink verification or execution of `openspec instructions`; the review used the repository's schema instruction directly.

## Findings

### Critical (blocking)

None.

### Moderate

None.

### Suggestions

- The opening paragraph of the added `design-review-gate` requirement could say “followed such a result **without an intervening owner choice**.” D2, C1 and the scoped-pass scenarios already establish that distinction. Making it explicit in the paragraph would help readers understand why a wording-only result from an owner-authorized full review receives a fresh confirmation opportunity.
- When implementing the progress-reader tests, exercise an explicitly stored `confirming: false` as well as an unexpected value type. D3 deliberately distinguishes an absent field from a present field whose value is not `true`. Both malformed cases should preserve the existing report and return `bad_design_progress`.

The full review found no remaining issue that requires a design change. In particular:

- **Checkpoint accounting:** D2 distinguishes a confirmation from an owner-authorized full review, counts every validated run and preserves the scoped-pass handoff through confirmation. A wording-only confirmation that remains unresolved at the limit cannot grant itself another exception.
- **Owner control:** The proposed exception neither grants approval nor changes the available owner choices. `REVISE`, classified design changes and unclassified conditional approvals retain their existing checkpoint behavior. A recorded stop remains effective.
- **Failure and recovery:** Both validation routes reject malformed classifications before publication. Failed or invalid attempts preserve the previous review and its confirmation eligibility. The revised test plan includes successful retries on both routes.
- **Compatibility and bounds:** Omitting the optional progress field preserves existing serialization. D3 explains the older-reader failure and supported deployment combination. The existing answer and record bounds remain applicable.
- **Review coverage:** D4 and C5 preserve the distinction between the requested reviewer coverage and the CLI's round accounting. Edits beyond the Required Changes still require full review, subject to the existing Release Notes exemption.
- **Contracts and tests:** The two delta specs separate output validation from checkpoint eligibility and retain baseline review policy. The proposed tests use isolated fixtures and observable CLI outcomes without introducing prose-document dependencies. The scenario-to-test map belongs to the subsequent tasks artifact.
- **Round-3 suggestions:** The state diagram now identifies `resolved` as a workflow outcome rather than a CLI status. The test plan explicitly covers a failed or invalid confirmation followed by a successful retry on both routes.

## Verdict

VERDICT: APPROVE

## Required Changes

CHANGES_APPLIED: n/a

## Rebuttals

- **Round 3 M1 — rebutted, accepted by reviewer.** The two older deadline-sensitive tests exercise runner timing and process-tree cleanup, not the checkpoint transition or classification logic being changed. Neither test is modified or made more timing-dependent by this design. The planned `OutputBound` repairs remove the elapsed-time assertion and settling sleep from the affected coverage. `openspec/roadmap.md`, M11 item 2, assigns the broader timing-reliability work to `fix-ci-test-reliability` (#348, #352, #357). Accepting this scope distinction does not establish that the two older tests satisfy the timing requirements.
- **Round 3 M2 — fixed, accepted by reviewer.** Context now attributes installed-skill consistency to `openspec/architecture.md:228` and ADR 0021, and separately cites `openspec/architecture.md:91–92` for schema installation and update. D3 and Risks distinguish restoring the project installation from updating or removing a higher-precedence user-level skill. ADR 0021's Consequences supports the latter recovery, including restarting agent sessions.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NCwic2NvcGVfcm91bmQiOjQsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiUmV2aWV3ZXItb3duZWQgQ0hBTkdFU19LSU5EIGxpbmU7IHN0b3JlZCBjb25maXJtaW5nIGZsYWc7IGNvcnJlY3RlZCByZWFkIGJvdW5kczsgdm9pZGluZyBydWxlIGtlcHQgYWJvdmUgY29uZmlybWF0aW9uOyBpbnN0cnVjdGlvbiBmb2xsb3dzIGRlc2lnbi1zdGVwIHN0YXR1cyJ9LHsicm91bmQiOjMsInJlcGFpcnMiOiJDb25maXJtYXRpb24gaW5oZXJpdHMgdGhlIHNjb3BlZC1wYXNzIGhhbmRvZmY7IGxlZ2FjeSBhbmQgZmllbGQtbGVzcyByZWNvcmQgc2NlbmFyaW9zIHNwbGl0OyBzdXBwb3J0ZWQgdmVyc2lvbiBzZXQgc3RhdGVkOyBDSEFOR0VTX0tJTkQgdmFsaWRhdGlvbiBtb3ZlZCB0byByZXZpZXctcm91dGVzOyBlbGFwc2VkLXRpbWUgdGVzdCBhc3NlcnRpb25zIHBsYW5uZWQgb3V0OyBzdGFsZS1kZXNpZ24gYWNjb3VudGluZyBjYXJyaWVkIn0seyJyb3VuZCI6MywiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJPd25lciBjaG9zZSBhIHNjb3BlZCBwYXNzOiBmaXggTTIgKG5hcnJvdyB0aGUgQURSIDAwMjEgY2l0YXRpb24gdG8gc2tpbGxzIGFuZCBzZXBhcmF0ZSB0aGUgdHdvIHJlY292ZXJ5IHN0ZXBzKTsgYW5zd2VyIE0xIHdpdGggYSByZWJ1dHRhbCBwb2ludGluZyBhdCB0aGUgcGxhbm5lZCBNMTEgY2hhbmdlIGZpeC1jaS10ZXN0LXJlbGlhYmlsaXR5ICgjMzQ4LCAjMzUyLCAjMzU3KTsga2VlcCBlZGl0cyB0byB0ZXN0X3Jldmlld19ydW4ucHkgdG8gdGhlIG5ldyBDSEFOR0VTX0tJTkQgdGVzdHMgcGx1cyB0aGUgT3V0cHV0Qm91bmQgZml4LiJ9LHsicm91bmQiOjQsInJlcGFpcnMiOiJPd25lciBzY29wZWQgcGFzczogTTIgY2l0YXRpb24gbmFycm93ZWQgdG8gaW5zdGFsbGVkIHNraWxscyB3aXRoIHNlcGFyYXRlIHNjaGVtYSBhbmQgdXNlci1sZXZlbC1za2lsbCByZWNvdmVyaWVzOyBNMSByZWJ1dHRlZCB0byBmaXgtY2ktdGVzdC1yZWxpYWJpbGl0eTsgZGlhZ3JhbSBvdXRjb21lIG5vZGUgcmVuYW1lZDsgY29uZmlybWF0aW9uIHJldHJ5IHRlc3QgcGxhbm5lZCJ9XX0= -->

## Review progress

- Validated round: 4 (scope round 4)
- Repairs before round 2: "Reviewer-owned CHANGES_KIND line; stored confirming flag; corrected read bounds; voiding rule kept above confirmation; instruction follows design-step status"
- Repairs before round 3: "Confirmation inherits the scoped-pass handoff; legacy and field-less record scenarios split; supported version set stated; CHANGES_KIND validation moved to review-routes; elapsed-time test assertions planned out; stale-design accounting carried"
- Owner round 3: `scoped-pass` — "Owner chose a scoped pass: fix M2 (narrow the ADR 0021 citation to skills and separate the two recovery steps); answer M1 with a rebuttal pointing at the planned M11 change fix-ci-test-reliability (#348, #352, #357); keep edits to test_review_run.py to the new CHANGES_KIND tests plus the OutputBound fix."
- Repairs before round 4: "Owner scoped pass: M2 citation narrowed to installed skills with separate schema and user-level-skill recoveries; M1 rebutted to fix-ci-test-reliability; diagram outcome node renamed; confirmation retry test planned"
