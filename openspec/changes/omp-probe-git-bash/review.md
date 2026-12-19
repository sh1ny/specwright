# Review

## Metadata

- **Round:** 8
- **Prior round:** 7 — REVISE; owner authorized a scoped pass covering the two outstanding findings.
- **Reviewer:** Cross-model CLI (OMP)
- **Reviewed:** `omp-probe-git-bash` proposal, both specification deltas, FULL design and previous review; ADRs 0007, 0042 and 0051; current `review-routes` and `native-cli` specifications; cited selection, launcher, error-mapping, version, skill and test sources; review schema and template.

## Findings

### Critical (blocking)

None.

### Moderate

**M1. The diagnostic bound does not cover thrown probe refusals.**

D1 preserves thrown launcher refusals. D5 and C4 promise that every variable field of a skip or stop reason is bounded, including paths in explicit-run messages.

Those contracts disagree on an existing, tested execution path.

`cli/test/review/routes_test.dart:630-643` constructs an explicit OMP version probe whose command line has 32,768 units. `_probe` rethrows the resulting `Unrepresentable` exception (`cli/lib/src/review/run.dart:2500-2506`). The command handler delegates to `VcsStop.refusal` (`cli/lib/src/commands/review.dart:20-35`), which interpolates the entire executable path into the message (`cli/lib/src/vcs/stop.dart:20-35`).

That refusal never reaches D5's formatter. Its message can therefore contain over 32,000 characters despite C4's 120-character path limit.

Preserve the existing error classification and exit status, but specify where the review command bounds the displayed path for thrown probe refusals. Alternatively, explicitly exclude independently mapped launcher refusals from the diagnostic-bound requirement and C4 if preserving their complete messages is intentional.

**M2. The oversized missing-role scenario cannot establish that lookup uses the complete model name.**

The new scenario supplies a 5,001-character role and a valid role map without it. It requires the lookup to read the whole role.

`cli/lib/src/review/run.dart:2613-2631` sends fixed arguments to `omp config get modelRoles --json` and performs the role lookup locally. The fake supplies the role map (`evals/fakes/reviewcli.py:89-101`).

With the proposed fixture, an implementation that shortens the configured role before lookup produces exactly the same observable result as a correct implementation: neither the complete nor shortened role exists. Both implementations can emit the expected bounded diagnostic and fallback warning.

This leaves the distinction introduced by the round-7 repair untested. A regression could reject an existing long role or select a different role whose name matches the shortened display value.

Add a discriminating fixture: put the shortened display name in the returned role map but omit the full name. Selection must still reject the configured role. A complementary successful lookup with the complete long role would establish the other direction.

### Suggestions

None.

## Verdict

VERDICT: APPROVE_WITH_CHANGES

Both round-7 findings have been addressed in the design. Configured model names now have an explicit display bound, and explicit runs distinguish returned start failures from thrown refusals.

The ordered fallback, warning ownership, interface-4 transition, planned ADR amendments and native-harness restriction remain consistent. Two localized changes are needed to make the diagnostic contract and its verification precise.

## Required Changes

1. Reconcile D1, D5, C4 and the bounded-fields requirement for thrown probe refusals. Preserve `not_utf8` and `internal_error` classifications. Specify whether their displayed paths are bounded and add an explicit assertion for the existing 32,768-unit OMP version-probe case matching that decision.
2. Strengthen the oversized missing-role scenario with a role map containing the shortened display name but not the complete configured role. Require the missing-model reason and subsequent ordered fallback despite that shortened-name match. Retain the existing diagnostic-bound assertions.

CHANGES_APPLIED: no

## Rebuttals

None.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6OCwic2NvcGVfcm91bmQiOjgsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiQzE6IEFudGlncmF2aXR5IGhvc3QgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gYWJzZW50IHJvdXRlcywgbmV3IHVudXNhYmxlLXJvdXRlIHNjZW5hcmlvOyBNMTogb25lIHJlYXNvbiBmb3JtYXQgaW4gYm90aCBkZWx0YXM7IE0yOiA3MCBzIGRlc2NyaWJlZCBhcyBzdW1tZWQgZGVhZGxpbmVzLCBub3QgYSB3YWxsLWNsb2NrIGJvdW5kOyBNMzogbWFsZm9ybWVkIHByb2JlIGFuc3dlcnMgbmFtZWQgcGVyIHByb2JlIHdpdGggc2NlbmFyaW9zOyBNNDogT01QIG9ic2VydmF0aW9ucyBtb3ZlZCB0byBBMS1BNCwgQzMgcmV3b3JkZWQ7IE01OiBzdGRlcnIgYm91bmQgcmVxdWlyZW1lbnQsIHNjZW5hcmlvcyBhbmQgQzQifSx7InJvdW5kIjozLCJyZXBhaXJzIjoiQzE6IG5ldyBENywgbGF1bmNoZXIgc2V0cyB0YXJnZXRTdGFydEVycm9yIGZyb20gdGhlIGhlbHBlciBvbmUtbGluZSBleGl0IDEyNywgdGVzdGVkIHRocm91Z2ggdGhlIHJlYWwgaGVscGVyOyBzY2VuYXJpb3MgZm9yIGEgZmFpbGVkIHN0YXJ0IGFuZCBhIHJlYWwgZXhpdCAxMjcuIE0xOiBvdXRwdXQtbGltaXQgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gcmV2aWV3IHJ1bnMsIG5ldyBSb3V0ZSBwcm9iZSBvdXRwdXQgaXMgYm91bmRlZCByZXF1aXJlbWVudC4gTTI6IG1hbGZvcm1lZC1hbnN3ZXIgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gT01QIHByb2JlcywgYWd5IHJlYWQgYXMgYmVmb3JlLiBNMzogYWd5IEdpdCBsb29rdXAgYWRkZWQgdG8gdGhlIHNlbGVjdGlvbiBib3VuZCBhbmQgZmxvdywgbm8gdG90YWwgYm91bmQgY2xhaW1lZC4gTTQ6IEM1IGNhcnJpZWQgaW52YXJpYW50LCBzdGF0ZWQgaW4gdGhlIG5hdGl2ZS1jbGkgcmVxdWlyZW1lbnQifSx7InJvdW5kIjozLCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyOiBvbmUgbW9yZSBkZXNpZ24gcGFzcyBsaW1pdGVkIHRvIHRoZSA1IHJvdW5kLTMgcmVwYWlycyAoZHJvcCB0aGUgc3RkZXJyLWJhc2VkIHN0YXJ0IGd1ZXNzLCBsZW5ndGggcmVmdXNhbHMgb25seSwgb3JkZXJlZCB3YXJuaW5nIHNjZW5hcmlvLCBib3VuZGVkIHZlcnNpb24gdGV4dCwgd2FybmluZyBvd25lcnNoaXApIn0seyJyb3VuZCI6NCwicmVwYWlycyI6IlNjb3BlZCBwYXNzOiAxIGRyb3BwZWQgRDcsIGEgdGFyZ2V0IHRoZSBoZWxwZXIgY2Fubm90IHN0YXJ0IHJlcG9ydHMgdGhlIGhlbHBlciBleGl0IDEyNyBhbmQgaXRzIGxpbmU7IDIgb25seSBsZW5ndGggcmVmdXNhbHMgbWFrZSBhIHJvdXRlIHVudXNhYmxlLCBvdGhlciByZWZ1c2FscyBzdGF5IGludGVybmFsX2Vycm9yIChDNiwgc2NlbmFyaW8pOyAzIG9yZGVyZWQgd2FybmluZyBjbGF1c2VzLCBhYnNlbnQgcm91dGVzIGFkZCBub25lLCBjb21iaW5lZCBhZ3kgc2NlbmFyaW87IDQgdmVyc2lvbiB0ZXh0IGluIHJlYXNvbnMgYm91bmRlZCB0byAyMDAgY2hhcnMgKHJlcXVpcmVtZW50IHJlbmFtZWQsIHNjZW5hcmlvLCBDNCk7IDUgd2FybmluZyBsaXZlcyBpbiBzZWxlY3Qgb3V0cHV0IG9ubHksIHNhdmVkLXNlbGVjdGlvbiBjbGFpbSBmaXhlZCwgc2NlbmFyaW8uIFMzLCBTNCwgRDMgbm93IG93bmVyLWNob3NlbiJ9LHsicm91bmQiOjQsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgY2hvc2UgQTogb25lIG1vcmUgc2NvcGVkIHBhc3Mgd2l0aCBhbGwgZml2ZSByb3VuZC00IHJlcGFpcnMsIGluY2x1ZGluZyByYWlzaW5nIHN3IGludGVyZmFjZSAzIHRvIDQgKG5vdCBhIHJlbGVhc2UgYnVtcCkifSx7InJvdW5kIjo1LCJyZXBhaXJzIjoiU2NvcGVkIHBhc3MgMjogMSBuZXcgRDggcmFpc2VzIHN3IGludGVyZmFjZSAzIHRvIDQgKG5hdGl2ZS1jbGkgTU9ESUZJRUQgdmVyc2lvbiBhbmQgc2tpbGwtY2hlY2sgcmVxdWlyZW1lbnRzLCBwcm9wb3NhbCBCUkVBS0lORywgQURSIHBsYW4gc3VwZXJzZWRlcyAwMDQyIG51bWJlciksIHVwZGF0ZUludGVyZmFjZSBzdGF5cyAzOyAyIG5vbi1sZW5ndGggcmVmdXNhbHMga2VlcCBub3RfdXRmOCBhbmQgaW50ZXJuYWxfZXJyb3IsIHNlcGFyYXRlIHNjZW5hcmlvcywgQzY7IDMgbWlkZGxlIGN1dCBrZWVwcyBsYXVuY2hlciBwcmVmaXggYW5kIGVycm9yLCBzY2VuYXJpbzsgNCBwcm9wb3NhbCB3YXJuaW5nIHdvcmRpbmcgbWF0Y2hlcyBEMywgcnVuIGFneSB3YXJuaW5nIGtlcHQ7IDUgdmVyc2lvbi1mbG9vciByZWFzb24gbmFtZXMgdGhlIHBhcnNlZCB2ZXJzaW9uLCBzY2VuYXJpbyJ9LHsicm91bmQiOjUsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgY2hvc2UgQTogc2NvcGVkIHBhc3Mgd2l0aCB0aGUgcm91bmQtNSByZXBhaXJzOiBvbmUgYm91bmQgb24gdGhlIHdob2xlIHNraXAgcmVhc29uLCBjb25jcmV0ZSByZWZ1c2FsIHNjZW5hcmlvcywgc2VsZWN0LW9ubHkgZmFsbGJhY2sgc2NvcGUgd2l0aCBleHBsaWNpdCBvbXAgcnVuIGtlZXBpbmcgb21wX3Rvb19vbGQsIHdhcm5pbmctb3duZXJzaGlwIGNvbnN0cmFpbnQifSx7InJvdW5kIjo2LCJyZXBhaXJzIjoiU2NvcGVkIHBhc3MgMzogMSBvbmUgYm91bmQgb24gZXZlcnkgc2tpcCBvciBzdG9wIHJlYXNvbiB3aGVyZSByZWNvcmRlZCAoY29udHJvbCBjaGFycyB0byBzcGFjZXMsIDUwMCBjaGFycywgbWlkZGxlIGN1dCksIHJlYXNvbiBzaGFwZSBub3cgcHJvYmUgZmFpbGVkOiA8cHJvYmU-ICg8cGF0aD4pOiA8Y2F1c2U-IHNvIHRoZSBjYXVzZSBzdGF5cyBhdCB0aGUgZW5kLCBvdmVyc2l6ZWQgcGFyc2VkLXZlcnNpb24gc2NlbmFyaW87IDIgcmVmdXNhbCBzY2VuYXJpb3MgdXNlIHByb3ZpZGVyL2ElYiBhbmQgYSBOVUwgaW5zaWRlIHRoZSBtb2RlbHMgZmluZCBhcmd1bWVudDsgMyBzZWxlY3Qtb25seSBmYWxsYmFjaywgbmV3IHJlcXVpcmVtZW50IGZvciBleHBsaWNpdCBvbXAvYWd5IHJ1bnMga2VlcGluZyBvbXBfdG9vX29sZC9hZ3lfdG9vX29sZCB3aXRoIHRoZSBib3VuZGVkIHJlYXNvbiwgY29kZXgvY2xhdWRlIHVuY2hhbmdlZCwgc2NlbmFyaW87IDQgQzcgd2FybmluZyBvd25lcnNoaXAifSx7InJvdW5kIjo2LCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyIGNob3NlIEE6IHNjb3BlZCBwYXNzIHdpdGggdGhlIHRocmVlIHJvdW5kLTYgcmVwYWlyczogcGVyLWZpZWxkIGJvdW5kcyAocGF0aCAxMjAsIHN0ZGVyciBvciB2ZXJzaW9uIHRleHQgMjAwLCBtaWRkbGUgY3V0LCBwcm9iZSBuYW1lIGFuZCBjYXVzZSBjbGFzcyBuZXZlciBjdXQpIHdpdGggdHdvIGxvbmctcGF0aCBzY2VuYXJpb3M7IGV4cGxpY2l0LXJ1biBydWxlIG9ubHkgZm9yIGEgcHJvYmUgdGhhdCByYW4gYW5kIGZhaWxlZDsgZnVsbCB3YXJuaW5nLW93bmVyc2hpcCBzdGF0ZW1lbnQgd2l0aCBpdHMgc2F2ZWQtc2VsZWN0aW9uIHNjZW5hcmlvIn0seyJyb3VuZCI6NywicmVwYWlycyI6IlNjb3BlZCBwYXNzIDQ6IDEgZWFjaCB2YXJpYWJsZSBmaWVsZCBib3VuZGVkIG9uIGl0cyBvd24gKHBhdGggMTIwLCBwcm9iZSB0ZXh0IG9yIHN0YXJ0IGVycm9yIDIwMCwgbWlkZGxlIGN1dCwgY29udHJvbCBjaGFycyB0byBzcGFjZXMpLCBwcm9iZSBuYW1lIGFuZCBjYXVzZSBjbGFzcyBuZXZlciBjdXQsIGxvbmcgcGF0aCBwbHVzIGxvbmcgc3RkZXJyIHNjZW5hcmlvLCBsYXVuY2hlciBsb25nLXBhdGggc2NlbmFyaW8ga2VlcHMgZXhpdCAxMjcgYW5kIHRoZSBoZWxwZXIgbGluZSBlbmRzOyB2ZXJzaW9uLWZsb29yIHJ1bGUgc3BsaXQgb3V0OyAyIGV4cGxpY2l0LXJ1biBydWxlIG9ubHkgZm9yIGEgcHJvYmUgdGhhdCByYW4gYW5kIGZhaWxlZCwgcmVmdXNhbHMgYmVmb3JlIHN0YXJ0IGtlZXAgbm90X3V0Zjg7IDMgcnVuIG1ha2VzIGl0cyBvd24gYWd5IHdhcm5pbmcgYW5kIG5ldmVyIGZvcndhcmRzIHNlbGVjdCBmYWxsYmFjayBjbGF1c2VzLCBzYXZlZC1zZWxlY3Rpb24gc2NlbmFyaW8gY2hlY2tzIGJvdGgsIEM3IGNpdGVzIHJ1bi5kYXJ0In0seyJyb3VuZCI6NywiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJPd25lciBjaG9zZSBBOiByb3VuZCA4IHdpdGggdGhlIHR3byByb3VuZC03IHJlcGFpcnM6IGRpc3BsYXllZCBtb2RlbCBuYW1lIGJvdW5kZWQgdG8gMjAwIHdpdGggYSBtaWRkbGUgY3V0IHBsdXMgYSBzY2VuYXJpbzsgZXhwbGljaXQtcnVuIHJ1bGUgY292ZXJzIGV2ZXJ5IGZhaWxlZCBwcm9iZSByZXN1bHQgdGhlIGxhdW5jaGVyIHJldHVybnMsIHN0YXJ0IGVycm9ycyBpbmNsdWRlZCwgcGx1cyBhIHNjZW5hcmlvIn0seyJyb3VuZCI6OCwicmVwYWlycyI6IlNjb3BlZCBwYXNzIDU6IDEgY29uZmlndXJlZCBtb2RlbCBuYW1lIGlzIGEgYm91bmRlZCBkaXNwbGF5IGZpZWxkICgyMDAsIG1pZGRsZSBjdXQsIGxvb2t1cCB1c2VzIHRoZSB3aG9sZSBuYW1lKSBpbiB0aGUgcmVxdWlyZW1lbnQsIEQ1IGFuZCBDNCwgd2l0aCBhIGxvbmcgbWlzc2luZy1yb2xlIHNjZW5hcmlvIGNoZWNraW5nIHNraXBwZWQgYW5kIHRoZSB3YXJuaW5nOyAyIGV4cGxpY2l0LXJ1biBydWxlIGNvdmVycyBldmVyeSBmYWlsZWQgcmVzdWx0IHRoZSBsYXVuY2hlciByZXR1cm5zLCBzdGFydCBlcnJvcnMgaW5jbHVkZWQsIHRocm93biByZWZ1c2FscyBrZWVwIHRoZWlyIGVycm9ycywgRDEgYWxpZ25lZCwgbmV3IGhlbHBlci1zdGFydCBzY2VuYXJpbyJ9XX0= -->

## Review progress

- Validated round: 8 (scope round 8)
- Repairs before round 2: "C1: Antigravity host requirement narrowed to absent routes, new unusable-route scenario; M1: one reason format in both deltas; M2: 70 s described as summed deadlines, not a wall-clock bound; M3: malformed probe answers named per probe with scenarios; M4: OMP observations moved to A1-A4, C3 reworded; M5: stderr bound requirement, scenarios and C4"
- Repairs before round 3: "C1: new D7, launcher sets targetStartError from the helper one-line exit 127, tested through the real helper; scenarios for a failed start and a real exit 127. M1: output-limit requirement narrowed to review runs, new Route probe output is bounded requirement. M2: malformed-answer requirement narrowed to OMP probes, agy read as before. M3: agy Git lookup added to the selection bound and flow, no total bound claimed. M4: C5 carried invariant, stated in the native-cli requirement"
- Owner round 3: `scoped-pass` — "Owner: one more design pass limited to the 5 round-3 repairs (drop the stderr-based start guess, length refusals only, ordered warning scenario, bounded version text, warning ownership)"
- Repairs before round 4: "Scoped pass: 1 dropped D7, a target the helper cannot start reports the helper exit 127 and its line; 2 only length refusals make a route unusable, other refusals stay internal_error (C6, scenario); 3 ordered warning clauses, absent routes add none, combined agy scenario; 4 version text in reasons bounded to 200 chars (requirement renamed, scenario, C4); 5 warning lives in select output only, saved-selection claim fixed, scenario. S3, S4, D3 now owner-chosen"
- Owner round 4: `scoped-pass` — "Owner chose A: one more scoped pass with all five round-4 repairs, including raising sw interface 3 to 4 (not a release bump)"
- Repairs before round 5: "Scoped pass 2: 1 new D8 raises sw interface 3 to 4 (native-cli MODIFIED version and skill-check requirements, proposal BREAKING, ADR plan supersedes 0042 number), updateInterface stays 3; 2 non-length refusals keep not_utf8 and internal_error, separate scenarios, C6; 3 middle cut keeps launcher prefix and error, scenario; 4 proposal warning wording matches D3, run agy warning kept; 5 version-floor reason names the parsed version, scenario"
- Owner round 5: `scoped-pass` — "Owner chose A: scoped pass with the round-5 repairs: one bound on the whole skip reason, concrete refusal scenarios, select-only fallback scope with explicit omp run keeping omp_too_old, warning-ownership constraint"
- Repairs before round 6: "Scoped pass 3: 1 one bound on every skip or stop reason where recorded (control chars to spaces, 500 chars, middle cut), reason shape now probe failed: <probe> (<path>): <cause> so the cause stays at the end, oversized parsed-version scenario; 2 refusal scenarios use provider/a%b and a NUL inside the models find argument; 3 select-only fallback, new requirement for explicit omp/agy runs keeping omp_too_old/agy_too_old with the bounded reason, codex/claude unchanged, scenario; 4 C7 warning ownership"
- Owner round 6: `scoped-pass` — "Owner chose A: scoped pass with the three round-6 repairs: per-field bounds (path 120, stderr or version text 200, middle cut, probe name and cause class never cut) with two long-path scenarios; explicit-run rule only for a probe that ran and failed; full warning-ownership statement with its saved-selection scenario"
- Repairs before round 7: "Scoped pass 4: 1 each variable field bounded on its own (path 120, probe text or start error 200, middle cut, control chars to spaces), probe name and cause class never cut, long path plus long stderr scenario, launcher long-path scenario keeps exit 127 and the helper line ends; version-floor rule split out; 2 explicit-run rule only for a probe that ran and failed, refusals before start keep not_utf8; 3 run makes its own agy warning and never forwards select fallback clauses, saved-selection scenario checks both, C7 cites run.dart"
- Owner round 7: `scoped-pass` — "Owner chose A: round 8 with the two round-7 repairs: displayed model name bounded to 200 with a middle cut plus a scenario; explicit-run rule covers every failed probe result the launcher returns, start errors included, plus a scenario"
- Repairs before round 8: "Scoped pass 5: 1 configured model name is a bounded display field (200, middle cut, lookup uses the whole name) in the requirement, D5 and C4, with a long missing-role scenario checking skipped and the warning; 2 explicit-run rule covers every failed result the launcher returns, start errors included, thrown refusals keep their errors, D1 aligned, new helper-start scenario"
