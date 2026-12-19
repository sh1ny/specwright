# Review

## Metadata

- **Round:** 6
- **Prior round:** 5 — REVISE; owner authorized one scoped repair pass covering the four outstanding findings.
- **Reviewer:** Cross-model CLI (OMP)
- **Reviewed:** `omp-probe-git-bash` proposal, both specification deltas, FULL design and previous review; ADRs 0007, 0042 and 0051; current `review-routes` and `native-cli` specifications; cited selection, launcher, error-mapping, version, skill and test sources; review schema and template.

## Findings

### Critical (blocking)

**C1. The whole-reason cut can remove the failure cause that D5 promises to preserve.**

D5 constructs `probe failed: <label> (<path>): <cause>` and then retains the first 250 and last 247 characters around `...`. It explicitly claims that the end retains the cause.

That claim fails when both the executable path and stderr are long. Consider `omp models find` with a 300-character resolved path, exit status 3 and a 5,000-character final stderr line. The first 250 characters end inside the path. The last 247 contain only stderr. The resulting diagnostic contains neither `exited 3` nor any indication that the probe exited non-zero.

The design's own 1,000-character launcher-path scenario exposes the same problem. `cli/lib/src/process/exec_helper.dart:134-166` includes the executable path again in the helper's diagnostic. The proposed cut removes both `exited 127` and `bounded: cannot start`, retaining only the beginning of the first path and the end of the second path and error.

These are permitted inputs, not hypothetical changes to the launcher. `cli/lib/src/review/run.dart:47` allows up to 1 MiB of stderr, and the proposed scenarios expressly require long paths and long diagnostics.

The round-5 repair fixes the oversized parsed-version finding, but the replacement bound contradicts the proposal's requirement that every failed probe name its real cause. It also makes the general target-start scenario and its long-path variant demand different information without specifying an exception.

Keep the 500-character total bound, but reserve space for the probe label and failure classification independently of variable-length path and diagnostic text. Shorten those variable fields within the remaining budget. Require the long-path scenarios to retain the exit status and, where supplied, the launcher diagnostic prefix and final error.

### Moderate

**M1. The explicit-run requirement contradicts the preserved Windows refusal contract.**

The new requirement “An explicit run keeps its version-floor stop on a failed probe” states that an explicit OMP or Antigravity run whose version probe fails must stop with `omp_too_old` or `agy_too_old`. It does not distinguish a failed probe result from a launcher refusal thrown before a result exists.

The modified `native-cli` requirement expressly preserves `not_utf8` for an explicit OMP version line exceeding 32,767 visible units. Its exact-boundary scenario instead requires `omp_too_old`.

The distinction is observable in `cli/lib/src/review/run.dart:2489-2506`: `_probe` rethrows refusals during explicit execution. Only a returned probe result reaches the version-floor checks at `:686-693`. `cli/lib/src/process/bounded_run.dart:131-143` documents why newer length checks return failed starts while older checks continue throwing.

D1 and C5 preserve this distinction, but the new normative requirement does not. An implementation that catches all launcher refusals to satisfy that requirement would change an existing Windows error code.

Restrict the version-floor stop requirement to failures returned as probe results. Explicitly preserve the existing mappings for thrown launcher refusals, including the older Windows length check.

**M2. The carried warning invariant has no complete destination in the modified requirement.**

C7 now correctly records that the fallback warning belongs to selection and the skill's report, while the independent Antigravity run warning remains beside the receipt. Its sole destination is the modified selection requirement.

That requirement specifies receipt exclusion but does not state that execution retains its independently generated Antigravity warning beside the receipt. The new saved-selection scenario checks only that neither receipt contains a warning.

The existing main specification at `openspec/specs/review-routes/spec.md:458-462` requires a non-Gemini warning from both commands, but does not distinguish a newly generated run warning from a forwarded selection warning. The distinction matters when the saved selection contains both fallback clauses and an Antigravity warning.

`cli/lib/src/review/run.dart:2692-2715` loads only `skipped`; `:2166`, `:2212` and `:2231` independently generate and return the run warning. Forwarding the combined selection warning alongside the receipt could satisfy the current scenarios while violating C7.

Complete C7's destination by stating that `run` generates its own Antigravity warning independently of the saved selection. Extend the saved-selection scenario to assert that the run's top-level warning contains the non-Gemini warning but not the earlier fallback clauses.

### Suggestions

None.

## Verdict

VERDICT: REVISE

The round-5 repairs resolve the oversized parsed-version case, establish concrete launcher-refusal inputs and distinguish selection fallback from explicit execution. The interface-4 decision and planned partial supersession of ADRs 0007 and 0042 remain appropriate. ADR 0051's native-harness restriction is preserved.

The remaining blocker is the diagnostic bound: it can erase the failure classification that this change exists to expose. The explicit-run exception and warning-ownership contract also need precise wording before implementation.

## Required Changes

1. Preserve the probe label and failure classification within the 500-character total bound. Specify how variable-length path and diagnostic fields are shortened. Add a combined long-path/long-stderr scenario and strengthen the long launcher-diagnostic scenario.
2. Scope the explicit version-floor stop requirement to returned probe failures, preserving thrown launcher refusals and their existing error mappings.
3. Complete C7's specification destination and saved-selection scenario by requiring the independently generated Antigravity run warning beside the receipt, without selection fallback clauses.

CHANGES_APPLIED: n/a

## Rebuttals

None.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Niwic2NvcGVfcm91bmQiOjYsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiQzE6IEFudGlncmF2aXR5IGhvc3QgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gYWJzZW50IHJvdXRlcywgbmV3IHVudXNhYmxlLXJvdXRlIHNjZW5hcmlvOyBNMTogb25lIHJlYXNvbiBmb3JtYXQgaW4gYm90aCBkZWx0YXM7IE0yOiA3MCBzIGRlc2NyaWJlZCBhcyBzdW1tZWQgZGVhZGxpbmVzLCBub3QgYSB3YWxsLWNsb2NrIGJvdW5kOyBNMzogbWFsZm9ybWVkIHByb2JlIGFuc3dlcnMgbmFtZWQgcGVyIHByb2JlIHdpdGggc2NlbmFyaW9zOyBNNDogT01QIG9ic2VydmF0aW9ucyBtb3ZlZCB0byBBMS1BNCwgQzMgcmV3b3JkZWQ7IE01OiBzdGRlcnIgYm91bmQgcmVxdWlyZW1lbnQsIHNjZW5hcmlvcyBhbmQgQzQifSx7InJvdW5kIjozLCJyZXBhaXJzIjoiQzE6IG5ldyBENywgbGF1bmNoZXIgc2V0cyB0YXJnZXRTdGFydEVycm9yIGZyb20gdGhlIGhlbHBlciBvbmUtbGluZSBleGl0IDEyNywgdGVzdGVkIHRocm91Z2ggdGhlIHJlYWwgaGVscGVyOyBzY2VuYXJpb3MgZm9yIGEgZmFpbGVkIHN0YXJ0IGFuZCBhIHJlYWwgZXhpdCAxMjcuIE0xOiBvdXRwdXQtbGltaXQgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gcmV2aWV3IHJ1bnMsIG5ldyBSb3V0ZSBwcm9iZSBvdXRwdXQgaXMgYm91bmRlZCByZXF1aXJlbWVudC4gTTI6IG1hbGZvcm1lZC1hbnN3ZXIgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gT01QIHByb2JlcywgYWd5IHJlYWQgYXMgYmVmb3JlLiBNMzogYWd5IEdpdCBsb29rdXAgYWRkZWQgdG8gdGhlIHNlbGVjdGlvbiBib3VuZCBhbmQgZmxvdywgbm8gdG90YWwgYm91bmQgY2xhaW1lZC4gTTQ6IEM1IGNhcnJpZWQgaW52YXJpYW50LCBzdGF0ZWQgaW4gdGhlIG5hdGl2ZS1jbGkgcmVxdWlyZW1lbnQifSx7InJvdW5kIjozLCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyOiBvbmUgbW9yZSBkZXNpZ24gcGFzcyBsaW1pdGVkIHRvIHRoZSA1IHJvdW5kLTMgcmVwYWlycyAoZHJvcCB0aGUgc3RkZXJyLWJhc2VkIHN0YXJ0IGd1ZXNzLCBsZW5ndGggcmVmdXNhbHMgb25seSwgb3JkZXJlZCB3YXJuaW5nIHNjZW5hcmlvLCBib3VuZGVkIHZlcnNpb24gdGV4dCwgd2FybmluZyBvd25lcnNoaXApIn0seyJyb3VuZCI6NCwicmVwYWlycyI6IlNjb3BlZCBwYXNzOiAxIGRyb3BwZWQgRDcsIGEgdGFyZ2V0IHRoZSBoZWxwZXIgY2Fubm90IHN0YXJ0IHJlcG9ydHMgdGhlIGhlbHBlciBleGl0IDEyNyBhbmQgaXRzIGxpbmU7IDIgb25seSBsZW5ndGggcmVmdXNhbHMgbWFrZSBhIHJvdXRlIHVudXNhYmxlLCBvdGhlciByZWZ1c2FscyBzdGF5IGludGVybmFsX2Vycm9yIChDNiwgc2NlbmFyaW8pOyAzIG9yZGVyZWQgd2FybmluZyBjbGF1c2VzLCBhYnNlbnQgcm91dGVzIGFkZCBub25lLCBjb21iaW5lZCBhZ3kgc2NlbmFyaW87IDQgdmVyc2lvbiB0ZXh0IGluIHJlYXNvbnMgYm91bmRlZCB0byAyMDAgY2hhcnMgKHJlcXVpcmVtZW50IHJlbmFtZWQsIHNjZW5hcmlvLCBDNCk7IDUgd2FybmluZyBsaXZlcyBpbiBzZWxlY3Qgb3V0cHV0IG9ubHksIHNhdmVkLXNlbGVjdGlvbiBjbGFpbSBmaXhlZCwgc2NlbmFyaW8uIFMzLCBTNCwgRDMgbm93IG93bmVyLWNob3NlbiJ9LHsicm91bmQiOjQsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgY2hvc2UgQTogb25lIG1vcmUgc2NvcGVkIHBhc3Mgd2l0aCBhbGwgZml2ZSByb3VuZC00IHJlcGFpcnMsIGluY2x1ZGluZyByYWlzaW5nIHN3IGludGVyZmFjZSAzIHRvIDQgKG5vdCBhIHJlbGVhc2UgYnVtcCkifSx7InJvdW5kIjo1LCJyZXBhaXJzIjoiU2NvcGVkIHBhc3MgMjogMSBuZXcgRDggcmFpc2VzIHN3IGludGVyZmFjZSAzIHRvIDQgKG5hdGl2ZS1jbGkgTU9ESUZJRUQgdmVyc2lvbiBhbmQgc2tpbGwtY2hlY2sgcmVxdWlyZW1lbnRzLCBwcm9wb3NhbCBCUkVBS0lORywgQURSIHBsYW4gc3VwZXJzZWRlcyAwMDQyIG51bWJlciksIHVwZGF0ZUludGVyZmFjZSBzdGF5cyAzOyAyIG5vbi1sZW5ndGggcmVmdXNhbHMga2VlcCBub3RfdXRmOCBhbmQgaW50ZXJuYWxfZXJyb3IsIHNlcGFyYXRlIHNjZW5hcmlvcywgQzY7IDMgbWlkZGxlIGN1dCBrZWVwcyBsYXVuY2hlciBwcmVmaXggYW5kIGVycm9yLCBzY2VuYXJpbzsgNCBwcm9wb3NhbCB3YXJuaW5nIHdvcmRpbmcgbWF0Y2hlcyBEMywgcnVuIGFneSB3YXJuaW5nIGtlcHQ7IDUgdmVyc2lvbi1mbG9vciByZWFzb24gbmFtZXMgdGhlIHBhcnNlZCB2ZXJzaW9uLCBzY2VuYXJpbyJ9LHsicm91bmQiOjUsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgY2hvc2UgQTogc2NvcGVkIHBhc3Mgd2l0aCB0aGUgcm91bmQtNSByZXBhaXJzOiBvbmUgYm91bmQgb24gdGhlIHdob2xlIHNraXAgcmVhc29uLCBjb25jcmV0ZSByZWZ1c2FsIHNjZW5hcmlvcywgc2VsZWN0LW9ubHkgZmFsbGJhY2sgc2NvcGUgd2l0aCBleHBsaWNpdCBvbXAgcnVuIGtlZXBpbmcgb21wX3Rvb19vbGQsIHdhcm5pbmctb3duZXJzaGlwIGNvbnN0cmFpbnQifSx7InJvdW5kIjo2LCJyZXBhaXJzIjoiU2NvcGVkIHBhc3MgMzogMSBvbmUgYm91bmQgb24gZXZlcnkgc2tpcCBvciBzdG9wIHJlYXNvbiB3aGVyZSByZWNvcmRlZCAoY29udHJvbCBjaGFycyB0byBzcGFjZXMsIDUwMCBjaGFycywgbWlkZGxlIGN1dCksIHJlYXNvbiBzaGFwZSBub3cgcHJvYmUgZmFpbGVkOiA8cHJvYmU-ICg8cGF0aD4pOiA8Y2F1c2U-IHNvIHRoZSBjYXVzZSBzdGF5cyBhdCB0aGUgZW5kLCBvdmVyc2l6ZWQgcGFyc2VkLXZlcnNpb24gc2NlbmFyaW87IDIgcmVmdXNhbCBzY2VuYXJpb3MgdXNlIHByb3ZpZGVyL2ElYiBhbmQgYSBOVUwgaW5zaWRlIHRoZSBtb2RlbHMgZmluZCBhcmd1bWVudDsgMyBzZWxlY3Qtb25seSBmYWxsYmFjaywgbmV3IHJlcXVpcmVtZW50IGZvciBleHBsaWNpdCBvbXAvYWd5IHJ1bnMga2VlcGluZyBvbXBfdG9vX29sZC9hZ3lfdG9vX29sZCB3aXRoIHRoZSBib3VuZGVkIHJlYXNvbiwgY29kZXgvY2xhdWRlIHVuY2hhbmdlZCwgc2NlbmFyaW87IDQgQzcgd2FybmluZyBvd25lcnNoaXAifV19 -->

## Review progress

- Validated round: 6 (scope round 6)
- Repairs before round 2: "C1: Antigravity host requirement narrowed to absent routes, new unusable-route scenario; M1: one reason format in both deltas; M2: 70 s described as summed deadlines, not a wall-clock bound; M3: malformed probe answers named per probe with scenarios; M4: OMP observations moved to A1-A4, C3 reworded; M5: stderr bound requirement, scenarios and C4"
- Repairs before round 3: "C1: new D7, launcher sets targetStartError from the helper one-line exit 127, tested through the real helper; scenarios for a failed start and a real exit 127. M1: output-limit requirement narrowed to review runs, new Route probe output is bounded requirement. M2: malformed-answer requirement narrowed to OMP probes, agy read as before. M3: agy Git lookup added to the selection bound and flow, no total bound claimed. M4: C5 carried invariant, stated in the native-cli requirement"
- Owner round 3: `scoped-pass` — "Owner: one more design pass limited to the 5 round-3 repairs (drop the stderr-based start guess, length refusals only, ordered warning scenario, bounded version text, warning ownership)"
- Repairs before round 4: "Scoped pass: 1 dropped D7, a target the helper cannot start reports the helper exit 127 and its line; 2 only length refusals make a route unusable, other refusals stay internal_error (C6, scenario); 3 ordered warning clauses, absent routes add none, combined agy scenario; 4 version text in reasons bounded to 200 chars (requirement renamed, scenario, C4); 5 warning lives in select output only, saved-selection claim fixed, scenario. S3, S4, D3 now owner-chosen"
- Owner round 4: `scoped-pass` — "Owner chose A: one more scoped pass with all five round-4 repairs, including raising sw interface 3 to 4 (not a release bump)"
- Repairs before round 5: "Scoped pass 2: 1 new D8 raises sw interface 3 to 4 (native-cli MODIFIED version and skill-check requirements, proposal BREAKING, ADR plan supersedes 0042 number), updateInterface stays 3; 2 non-length refusals keep not_utf8 and internal_error, separate scenarios, C6; 3 middle cut keeps launcher prefix and error, scenario; 4 proposal warning wording matches D3, run agy warning kept; 5 version-floor reason names the parsed version, scenario"
- Owner round 5: `scoped-pass` — "Owner chose A: scoped pass with the round-5 repairs: one bound on the whole skip reason, concrete refusal scenarios, select-only fallback scope with explicit omp run keeping omp_too_old, warning-ownership constraint"
- Repairs before round 6: "Scoped pass 3: 1 one bound on every skip or stop reason where recorded (control chars to spaces, 500 chars, middle cut), reason shape now probe failed: <probe> (<path>): <cause> so the cause stays at the end, oversized parsed-version scenario; 2 refusal scenarios use provider/a%b and a NUL inside the models find argument; 3 select-only fallback, new requirement for explicit omp/agy runs keeping omp_too_old/agy_too_old with the bounded reason, codex/claude unchanged, scenario; 4 C7 warning ownership"
