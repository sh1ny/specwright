# Review

## Metadata

- **Round:** 5
- **Prior round:** 4 — REVISE; owner authorized one scoped repair pass covering all five required changes.
- **Reviewer:** Cross-model CLI (OMP)
- **Reviewed:** `omp-probe-git-bash` proposal, both specification deltas, FULL design and previous review; ADRs 0007, 0042 and 0051; current `review-routes` and `native-cli` specifications; cited selection, launcher, error-mapping, version, skill and test sources; review schema and template.

## Findings

### Critical (blocking)

**C1. The parsed-version repair still permits an oversized diagnostic to escape the 200-character bound.**

D5 now distinguishes a parsed version from an unparseable version line. It applies the middle cut to the latter but requires the former to appear in the reason. The new specification likewise requires both a maximum of 200 characters and the parsed version whenever one parses.

`cli/lib/src/review/run.dart:2604-2610` accepts arbitrarily long prerelease and build identifiers in `_extractVersion`. This is not merely an oversized banner: the identifier is part of the captured version itself. `cli/lib/src/review/routes.dart:468-503` accepts that same syntax when checking both version floors.

For example, `omp/18.18.0+` followed by 5,000 `a` characters parses successfully and fails the OMP floor. D5 would display the parsed version, not the bounded raw excerpt. The result can therefore carry thousands of characters into `skipped`, the fallback warning or stop message, and the receipt. The probe stream limit permits substantially larger examples.

Round 4's M3 repair correctly preserves an ordinary version beyond a long banner. It does not settle this case. An implementation following D5 violates C4; an implementation truncating the parsed value needs an explicit rule for satisfying the version requirement.

Compare the complete parsed version, then bound its displayed representation as well. Preserve the numeric version and the required floor independently of any shortened suffix. Specify the outcome for an oversized parsed version.

### Moderate

**M1. The new refusal scenarios do not establish that the refused character reaches the launcher.**

The revised D1 and C6 correctly distinguish `not_utf8` from `internal_error`. Their respective launcher and error-mapping citations support that distinction. The two new scenarios, however, specify only that the configured OMP model contains the offending character.

`cli/lib/src/review/run.dart:2612-2649` does not pass the complete configured model to the probe:

- A role beginning with `@` invokes `config get modelRoles --json` without the role name.
- A selector without `/` returns a missing-model reason without invoking `models find`.
- For a provider selector, only the portion after `/`, excluding the optional thinking suffix, reaches `models find`.

Consequently, a configured role containing `%` does not necessarily trigger an unsafe batch refusal. A NUL in the provider portion of a selector is likewise absent from the probe argument. Selection can legitimately continue to the next route in these cases, contrary to the scenarios' unconditional THENs.

The existing Windows eval at `evals/review-routes/test_review_run.py:2083-2092` avoids this ambiguity by using `provider/a%b`.

Specify concrete selectors with the offending character in the model ID passed to `models find`, a passing version probe and an eligible later route. Preserve the separate error mappings and the assertion that the later route is not probed.

**M2. The probe-output requirement conflates selection with explicit review runs.**

The added requirement “Route probe output is bounded” says that a probe exceeding its bound makes its route unusable and selection then moves on or stops with `reviewer_unavailable`. It does not restrict that behavior to probes performed by `select`.

The same `_probe` function also runs during explicit review execution (`cli/lib/src/review/run.dart:686-693`). Its oversized-output branch returns a failed probe with no version (`:2507-2515`). D5 says explicit OMP and Antigravity runs retain `omp_too_old` and `agy_too_old` with the probe reason. Moreover, the explicit Codex and Claude paths do not apply either version-floor check.

An explicit run has no selection loop to advance. Applying the new requirement literally would introduce a second route-selection decision during execution, contrary to the distinction between selection and execution in ADR 0007. Preserving D5 instead leaves the requirement inaccurate for the same probe failure.

Scope the move-on and `reviewer_unavailable` outcomes to selection. State the explicit-run behavior separately, including whether the existing Codex and Claude behavior remains unchanged. Add an explicit OMP run scenario for an oversized version probe.

**M3. The carried constraints omit the warning-ownership invariant established by the previous repair.**

D3 now correctly separates the selection warning, the skill's report and the independently generated Antigravity run warning. The proposal and modified selection requirement agree with that decision.

The distinction depends on two separate data paths. `_loadSelection` returns only `skipped` (`cli/lib/src/review/run.dart:2692-2715`), while execution generates its own Antigravity warning at `:2166` and returns it alongside the receipt at `:2212` and `:2231`.

The design's carried constraints cover diagnostic bounds, refusal mappings, fallback eligibility and retries, but not this ownership decision. A future change that forwards selection warnings into receipts, or replaces the independently generated run warning with the selection warning, would alter the contract the round-4 repair deliberately established.

Carry this invariant forward with one destination: the modified selection requirement in `specs/review-routes/spec.md`.

### Suggestions

None.

## Verdict

VERDICT: REVISE

The interface-4 decision resolves round 4's compatibility blocker and correctly leaves the update interface and release version separate. The refusal mappings, middle-cut launcher diagnostic, warning ownership and ordinary below-floor version display are also materially improved. The proposed partial supersession of ADRs 0007 and 0042 is appropriate, and ADR 0051's native-harness restriction remains intact.

The remaining parsed-version case defeats the stated diagnostic bound. The refusal scenarios and explicit-run output requirement also need precise, executable expectations before implementation.

## Required Changes

1. Bound parsed-version display as well as raw version excerpts. Retain the complete value for comparison, preserve the numeric version and required floor in the diagnostic, and add an oversized parsed-version scenario.
2. Give both non-length refusal scenarios concrete selectors whose model ID reaches `models find` with the offending character. Require the respective error codes and no later probe.
3. Restrict probe-output fallback behavior to selection. Define explicit-run behavior separately and add an oversized OMP version-probe scenario.
4. Add a carried constraint for selection-warning ownership, receipt exclusion and preservation of the independent Antigravity run warning, with the modified selection requirement as its sole destination.

CHANGES_APPLIED: n/a

## Rebuttals

None.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NSwic2NvcGVfcm91bmQiOjUsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiQzE6IEFudGlncmF2aXR5IGhvc3QgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gYWJzZW50IHJvdXRlcywgbmV3IHVudXNhYmxlLXJvdXRlIHNjZW5hcmlvOyBNMTogb25lIHJlYXNvbiBmb3JtYXQgaW4gYm90aCBkZWx0YXM7IE0yOiA3MCBzIGRlc2NyaWJlZCBhcyBzdW1tZWQgZGVhZGxpbmVzLCBub3QgYSB3YWxsLWNsb2NrIGJvdW5kOyBNMzogbWFsZm9ybWVkIHByb2JlIGFuc3dlcnMgbmFtZWQgcGVyIHByb2JlIHdpdGggc2NlbmFyaW9zOyBNNDogT01QIG9ic2VydmF0aW9ucyBtb3ZlZCB0byBBMS1BNCwgQzMgcmV3b3JkZWQ7IE01OiBzdGRlcnIgYm91bmQgcmVxdWlyZW1lbnQsIHNjZW5hcmlvcyBhbmQgQzQifSx7InJvdW5kIjozLCJyZXBhaXJzIjoiQzE6IG5ldyBENywgbGF1bmNoZXIgc2V0cyB0YXJnZXRTdGFydEVycm9yIGZyb20gdGhlIGhlbHBlciBvbmUtbGluZSBleGl0IDEyNywgdGVzdGVkIHRocm91Z2ggdGhlIHJlYWwgaGVscGVyOyBzY2VuYXJpb3MgZm9yIGEgZmFpbGVkIHN0YXJ0IGFuZCBhIHJlYWwgZXhpdCAxMjcuIE0xOiBvdXRwdXQtbGltaXQgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gcmV2aWV3IHJ1bnMsIG5ldyBSb3V0ZSBwcm9iZSBvdXRwdXQgaXMgYm91bmRlZCByZXF1aXJlbWVudC4gTTI6IG1hbGZvcm1lZC1hbnN3ZXIgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gT01QIHByb2JlcywgYWd5IHJlYWQgYXMgYmVmb3JlLiBNMzogYWd5IEdpdCBsb29rdXAgYWRkZWQgdG8gdGhlIHNlbGVjdGlvbiBib3VuZCBhbmQgZmxvdywgbm8gdG90YWwgYm91bmQgY2xhaW1lZC4gTTQ6IEM1IGNhcnJpZWQgaW52YXJpYW50LCBzdGF0ZWQgaW4gdGhlIG5hdGl2ZS1jbGkgcmVxdWlyZW1lbnQifSx7InJvdW5kIjozLCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyOiBvbmUgbW9yZSBkZXNpZ24gcGFzcyBsaW1pdGVkIHRvIHRoZSA1IHJvdW5kLTMgcmVwYWlycyAoZHJvcCB0aGUgc3RkZXJyLWJhc2VkIHN0YXJ0IGd1ZXNzLCBsZW5ndGggcmVmdXNhbHMgb25seSwgb3JkZXJlZCB3YXJuaW5nIHNjZW5hcmlvLCBib3VuZGVkIHZlcnNpb24gdGV4dCwgd2FybmluZyBvd25lcnNoaXApIn0seyJyb3VuZCI6NCwicmVwYWlycyI6IlNjb3BlZCBwYXNzOiAxIGRyb3BwZWQgRDcsIGEgdGFyZ2V0IHRoZSBoZWxwZXIgY2Fubm90IHN0YXJ0IHJlcG9ydHMgdGhlIGhlbHBlciBleGl0IDEyNyBhbmQgaXRzIGxpbmU7IDIgb25seSBsZW5ndGggcmVmdXNhbHMgbWFrZSBhIHJvdXRlIHVudXNhYmxlLCBvdGhlciByZWZ1c2FscyBzdGF5IGludGVybmFsX2Vycm9yIChDNiwgc2NlbmFyaW8pOyAzIG9yZGVyZWQgd2FybmluZyBjbGF1c2VzLCBhYnNlbnQgcm91dGVzIGFkZCBub25lLCBjb21iaW5lZCBhZ3kgc2NlbmFyaW87IDQgdmVyc2lvbiB0ZXh0IGluIHJlYXNvbnMgYm91bmRlZCB0byAyMDAgY2hhcnMgKHJlcXVpcmVtZW50IHJlbmFtZWQsIHNjZW5hcmlvLCBDNCk7IDUgd2FybmluZyBsaXZlcyBpbiBzZWxlY3Qgb3V0cHV0IG9ubHksIHNhdmVkLXNlbGVjdGlvbiBjbGFpbSBmaXhlZCwgc2NlbmFyaW8uIFMzLCBTNCwgRDMgbm93IG93bmVyLWNob3NlbiJ9LHsicm91bmQiOjQsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgY2hvc2UgQTogb25lIG1vcmUgc2NvcGVkIHBhc3Mgd2l0aCBhbGwgZml2ZSByb3VuZC00IHJlcGFpcnMsIGluY2x1ZGluZyByYWlzaW5nIHN3IGludGVyZmFjZSAzIHRvIDQgKG5vdCBhIHJlbGVhc2UgYnVtcCkifSx7InJvdW5kIjo1LCJyZXBhaXJzIjoiU2NvcGVkIHBhc3MgMjogMSBuZXcgRDggcmFpc2VzIHN3IGludGVyZmFjZSAzIHRvIDQgKG5hdGl2ZS1jbGkgTU9ESUZJRUQgdmVyc2lvbiBhbmQgc2tpbGwtY2hlY2sgcmVxdWlyZW1lbnRzLCBwcm9wb3NhbCBCUkVBS0lORywgQURSIHBsYW4gc3VwZXJzZWRlcyAwMDQyIG51bWJlciksIHVwZGF0ZUludGVyZmFjZSBzdGF5cyAzOyAyIG5vbi1sZW5ndGggcmVmdXNhbHMga2VlcCBub3RfdXRmOCBhbmQgaW50ZXJuYWxfZXJyb3IsIHNlcGFyYXRlIHNjZW5hcmlvcywgQzY7IDMgbWlkZGxlIGN1dCBrZWVwcyBsYXVuY2hlciBwcmVmaXggYW5kIGVycm9yLCBzY2VuYXJpbzsgNCBwcm9wb3NhbCB3YXJuaW5nIHdvcmRpbmcgbWF0Y2hlcyBEMywgcnVuIGFneSB3YXJuaW5nIGtlcHQ7IDUgdmVyc2lvbi1mbG9vciByZWFzb24gbmFtZXMgdGhlIHBhcnNlZCB2ZXJzaW9uLCBzY2VuYXJpbyJ9XX0= -->

## Review progress

- Validated round: 5 (scope round 5)
- Repairs before round 2: "C1: Antigravity host requirement narrowed to absent routes, new unusable-route scenario; M1: one reason format in both deltas; M2: 70 s described as summed deadlines, not a wall-clock bound; M3: malformed probe answers named per probe with scenarios; M4: OMP observations moved to A1-A4, C3 reworded; M5: stderr bound requirement, scenarios and C4"
- Repairs before round 3: "C1: new D7, launcher sets targetStartError from the helper one-line exit 127, tested through the real helper; scenarios for a failed start and a real exit 127. M1: output-limit requirement narrowed to review runs, new Route probe output is bounded requirement. M2: malformed-answer requirement narrowed to OMP probes, agy read as before. M3: agy Git lookup added to the selection bound and flow, no total bound claimed. M4: C5 carried invariant, stated in the native-cli requirement"
- Owner round 3: `scoped-pass` — "Owner: one more design pass limited to the 5 round-3 repairs (drop the stderr-based start guess, length refusals only, ordered warning scenario, bounded version text, warning ownership)"
- Repairs before round 4: "Scoped pass: 1 dropped D7, a target the helper cannot start reports the helper exit 127 and its line; 2 only length refusals make a route unusable, other refusals stay internal_error (C6, scenario); 3 ordered warning clauses, absent routes add none, combined agy scenario; 4 version text in reasons bounded to 200 chars (requirement renamed, scenario, C4); 5 warning lives in select output only, saved-selection claim fixed, scenario. S3, S4, D3 now owner-chosen"
- Owner round 4: `scoped-pass` — "Owner chose A: one more scoped pass with all five round-4 repairs, including raising sw interface 3 to 4 (not a release bump)"
- Repairs before round 5: "Scoped pass 2: 1 new D8 raises sw interface 3 to 4 (native-cli MODIFIED version and skill-check requirements, proposal BREAKING, ADR plan supersedes 0042 number), updateInterface stays 3; 2 non-length refusals keep not_utf8 and internal_error, separate scenarios, C6; 3 middle cut keeps launcher prefix and error, scenario; 4 proposal warning wording matches D3, run agy warning kept; 5 version-floor reason names the parsed version, scenario"
