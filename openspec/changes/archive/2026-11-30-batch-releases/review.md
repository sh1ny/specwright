# Review

## Metadata

- **Round:** 5
- **Prior round:** `APPROVE_WITH_CHANGES`. The owner authorized D5 and D6 and requested a full review.
- **Reviewer:** Codex, read-only CLI review
- **Reviewed:** Proposal, design, four delta specs, round 4 review, tracked checklist and template, cited release, VCS and PR source, affected baseline requirements, and relevant ADRs.
- **Owner decision:** "After that, the design counts as passed WITHOUT another design-review round. Record that as an owner decision: round 5 returned APPROVE_WITH_CHANGES, and the owner accepts the changes as applied." The full pre-ship review still runs.

## Findings

### Critical (blocking)

None.

### Moderate

1. **An inherited tag-conflict requirement still contradicts D5.** The new cut-off delta correctly compares the remote tag to the object verified before the push. The unchanged requirement **A release uses the tag on origin** still tells publish to stop whenever the local and remote tag objects differ at the release commit. In the new moved-ref scenario, that wording requires a stop even after read-back proves that the intended object landed. The existing implementation resolves the local ref again during recovery, so leaving both rules in force gives an implementer conflicting instructions. [Baseline release spec](openspec/specs/releases/spec.md#requirement-a-release-uses-the-tag-on-origin) · [Batch cut-off delta](openspec/changes/batch-releases/specs/releases/spec.md#requirement-a-cut-off-tag-push-or-release-creation-is-decided-by-a-read-back) · [Current read-back](cli/lib/src/release/publish.dart#L292)

2. **The lightweight-tag scenario grants a fallback that D6 reserves for an absent notes file.** The scenario requires preparation to start after the tagged commit based on tag type alone. If that commit contains valid batch notes, flow step 4 and the parent requirement say to use the recorded main. Taking the scenario literally would skip an archive that arrived between preparation and merge. A lightweight tag qualifies as an anchor, and the tree at its commit determines how to select the lower bound. [Batch archive requirement](openspec/changes/batch-releases/specs/releases/spec.md#requirement-a-batch-collects-archives-across-unpublished-versions) · [Design flow](openspec/changes/batch-releases/design.md#flow--state-gaps-full)

3. **The absent-file fallback lacks a failure contract for unreadable evidence.** The design distinguishes a missing path from invalid contents, but it does not say what happens when Git cannot establish whether the path exists or when the history walk is incomplete. This matters because the existing blob helper maps a missing-object response to `null`, and the primary-history walk can complete successfully at a shallow boundary. A missing object at a known notes entry could trigger the legacy fallback, while truncated history could make prepare treat a previously released range as a first batch. Either outcome can silently change which archives ship. [Blob reads](cli/lib/src/release/versions.dart#L100) · [Primary history](cli/lib/src/release/history.dart#L26) · [Design flow](openspec/changes/batch-releases/design.md#flow--state-gaps-full)

4. **The batch notes format leaves a metadata-only file ambiguous at publication.** C9 requires a nonempty blob, and flow step 5 writes a leading comment, a blank line and the body. The publication failure scenario tests an empty file, but a file with a preparation comment and no changelog text can be nonempty and have one terminal LF. The spec does not say whether that file is invalid or produces an empty annotation. The parser also needs a precise rule for which bytes count as the preparation comment so it preserves the reviewed body. [Carried constraints](openspec/changes/batch-releases/design.md#carried-constraints) · [Batch publication requirement](openspec/changes/batch-releases/specs/releases/spec.md#requirement-batch-publication-uses-committed-release-notes)

### Suggestions

None.

## Verdict

VERDICT: APPROVE_WITH_CHANGES

## Required Changes

1. Add a `MODIFIED` delta for **A release uses the tag on origin**. Keep the pre-write local and remote object conflict check and the per-change behavior. For a cut-off batch push, make the verified pre-push object authoritative and tie the moved-local-ref scenario to successful read-back and use of the verified body.
2. Add confirmed absence of the notes path to the lightweight-tag fallback scenario. Cover a qualifying lightweight tag with valid notes and assert that preparation uses the recorded main. Extend the late-archive scenario through publication of the following batch and one more prepare. Assert that the intervening archive appears in the following batch only.
3. Specify that only a successful tree lookup establishing absence permits the tag-commit fallback. Require prepare to report unreadable notes or insufficient history before creating a branch. Cover an existing entry whose blob cannot be read, malformed metadata, and a shallow history that prevents proving the range. Keep these checks in prepare.
4. Define the leading metadata line and its separator in the publication requirement. Require nonempty changelog text after stripping that framing, and add a metadata-only failure scenario. Preserve the body's exact bytes and keep validation of the recorded commit against history in the next prepare.

CHANGES_APPLIED: yes

The owner accepted the changes in this round after the author applied them. No reviewer issued a new verdict. The releases delta aligns the inherited tag-object check, distinguishes lightweight tags with and without batch notes, requires positive absence and complete range evidence, and rejects notes containing only metadata.

## Rebuttals

- Round 4's D5 finding is fixed in the cut-off delta itself. Finding 1 identifies the remaining conflict with the inherited tag rule.
- D6 fixes round 4's repo-local archive loss for the intended sequential flow. If preparation captures A and archive B lands before the release commit, the published body stays as reviewed. The next batch compares its captured main against A and includes B. After that batch publishes, its recorded main already contains B, so the next range excludes it.
- The round 4 resolutions for PR handoff verification, candidate file modes, per-change tag resume, archive warnings, version-check guidance and autonomous roadmap rows still hold. C1 through C15 each name one destination. The findings above concern how the release requirements express C9, C14 and C15.
- D4 still permits a trusted maintainer to publish a locally merged batch or use a non-GitHub destination. Publication retains the destination and immutable-tag checks. The recorded main supplies the next preparation range.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NSwic2NvcGVfcm91bmQiOjUsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiQWRvcHQgb3duZXItYXBwcm92ZWQgaG9zdC1uZXV0cmFsIHB1Ymxpc2ggdmFsaWRhdGlvbiwgc3BlY2lmeSBleGFjdCBjb21taXR0ZWQgbm90ZXMsIHZlcmlmeSBiYWNrZW5kIGNvbW1pdCwgYW5kIGRvY3VtZW50IHByZXBhcmF0aW9uIGFuZCB0cmFuc3BvcnQgbGltaXRzIn0seyJyb3VuZCI6MywicmVwYWlycyI6IkNoZWNrIGxvY2FsIGFuZCByZW1vdGUgYW5ub3RhdGlvbnMgYmVmb3JlIHdyaXRlcywgdmVyaWZ5IGV4YWN0IGNhbmRpZGF0ZSBibG9icywgYmluZCBhbmQgcmV0cnkgdGhlIHJlbGVhc2UgYnJhbmNoIHB1c2gsIGFkZCBhbmNob3IvYm9vdHN0cmFwcGluZy9iYWNrZW5kIHNjZW5hcmlvcywgYW5kIGFsaWduIGluaGVyaXRlZCByZXF1aXJlbWVudHMifSx7InJvdW5kIjozLCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6IlBpbiB2ZXJpZmllZCB0YWcgYW5kIG5vdGVzIHRocm91Z2ggcHVzaCBhbmQgcmVsZWFzZTsgdmVyaWZ5IHJldHVybmVkIFBSIGhlYWQgYW5kIGJhc2U7IHByZXNlcnZlIHZlcnNpb24gZmlsZSBtb2RlcyBhbmQgcmVxdWlyZSByZWd1bGFyIG5vdGVzOyBhbGlnbiB0aGUgZm91ciBpbmhlcml0ZWQgcmVxdWlyZW1lbnRzLiBENCBhbmQgdHJ1c3RlZC1wdWJsaXNoZXIgc2NvcGUgc3RheSB1bmNoYW5nZWQuIn0seyJyb3VuZCI6NCwicmVwYWlycyI6IlBpbiB2ZXJpZmllZCB0YWcgb2JqZWN0IGFuZCBib2R5LCB2ZXJpZnkgdGhlIHJldHVybmVkIFBSIGhlYWQgYW5kIGJhc2UsIHByZXNlcnZlIHZlcnNpb24gZmlsZSBtb2RlcyBhbmQgcmVxdWlyZSByZWd1bGFyIG5vdGVzLCBhbmQgYWxpZ24gZm91ciBpbmhlcml0ZWQgcmVxdWlyZW1lbnRzIn0seyJyb3VuZCI6NCwiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJVc2UgdGhlIHRhZyBvYmplY3QgdmVyaWZpZWQgYmVmb3JlIHRoZSBwdXNoIGZvciBjdXQtb2ZmIHJlYWQtYmFjay4gUmVjb3JkIHRoZSBwcmVwYXJlZCBtYWluIGluIGJhdGNoIG5vdGVzIGFuZCB1c2UgaXQgYXMgdGhlIG5leHQgYmF0Y2ggYXJjaGl2ZSBib3VuZGFyeTsgaWYgdGhlIGVhcmxpZXIgdGFnIGhhcyBubyBub3RlcyBmaWxlIHVzZSBpdHMgY29tbWl0LiBLZWVwIEQ0IGFuZCBhZGQgbm8gcHVibGljYXRpb24gZ2F0ZS4ifSx7InJvdW5kIjo1LCJyZXBhaXJzIjoiQWxpZ24gY3V0LW9mZiByZWFkLWJhY2sgd2l0aCB0aGUgdmVyaWZpZWQgcHJlLXB1c2ggdGFnIG9iamVjdC4gUmVjb3JkIHByZXBhcmF0aW9uIG1haW4gYW5kIHVzZSBpdCBhcyB0aGUgZm9sbG93aW5nIGFyY2hpdmUgYm91bmRhcnksIHdpdGggZmFsbGJhY2sgZm9yIGEgcHJpb3IgdGFnIG1pc3NpbmcgYmF0Y2ggbm90ZXM7IG5vIHB1YmxpY2F0aW9uIGZyZXNobmVzcyBnYXRlIn1dfQ== -->

## Review progress

- Validated round: 5 (scope round 5)
- Repairs before round 2: "Adopt owner-approved host-neutral publish validation, specify exact committed notes, verify backend commit, and document preparation and transport limits"
- Repairs before round 3: "Check local and remote annotations before writes, verify exact candidate blobs, bind and retry the release branch push, add anchor/bootstrapping/backend scenarios, and align inherited requirements"
- Owner round 3: `scoped-pass` — "Pin verified tag and notes through push and release; verify returned PR head and base; preserve version file modes and require regular notes; align the four inherited requirements. D4 and trusted-publisher scope stay unchanged."
- Repairs before round 4: "Pin verified tag object and body, verify the returned PR head and base, preserve version file modes and require regular notes, and align four inherited requirements"
- Owner round 4: `scoped-pass` — "Use the tag object verified before the push for cut-off read-back. Record the prepared main in batch notes and use it as the next batch archive boundary; if the earlier tag has no notes file use its commit. Keep D4 and add no publication gate."
- Repairs before round 5: "Align cut-off read-back with the verified pre-push tag object. Record preparation main and use it as the following archive boundary, with fallback for a prior tag missing batch notes; no publication freshness gate"

## Pre-ship owner decision

**Choice (owner):** The owner approved fixes for F1–F6 and another full pre-ship review. The approval covered later fixes and reruns for in-scope pre-ship, Codex and CI findings. Waivers, changes to the approved design or scope, and findings outside the trusted-publisher and honest-mistakes threat model remained owner decisions.

**Rejected:** The owner declined waivers and broader publication checks. The decision left versions, tags and releases unchanged and called for archiving on the PR branch without merging.
