# Review

## Metadata

- **Round:** 4
- **Prior round:** 3 — REVISE; owner authorized one scoped repair pass covering five findings.
- **Reviewer:** Cross-model CLI (OMP)
- **Reviewed:** `omp-probe-git-bash` proposal, both spec deltas, FULL design and previous review; ADRs 0007 and 0051; current `review-routes` and `native-cli` specifications; cited launcher, selection, skill and test sources; CLI interface and error-mapping sources.

## Findings

### Critical (blocking)

**C1. The breaking selection change retains an interface number that promises the old behavior.**

The proposal explicitly marks the change from successful `subagent` selection to exit 1 with `reviewer_unavailable` as breaking. Its Impact section nevertheless says “no version bump,” and neither the design nor the native-cli delta accounts for an interface change.

`openspec/specs/native-cli/spec.md:9-14` requires `interface` to change whenever command arguments, JSON output or exit codes change incompatibly. `cli/lib/src/commands/version.dart:8-22` explicitly cites the previous change to selection's handling of an overlong OMP probe as a reason for raising the interface to 3. It also rejects keeping an interface number by listing exceptions.

This matters in both directions. An updated skill accepting an older interface-3 binary can still receive `subagent` after an unusable reviewer and dispatch precisely the same-family review this change is intended to prevent. The existing compatibility check cannot distinguish that binary from one implementing the new contract.

Raise the interface and update its coordinated consumers and checks. This is separate from changing the project's release version.

**C2. D1 and C6 still misstate the existing error mapping for non-length refusals.**

The previous M1 repair correctly preserves the hard stop for unsafe batch arguments, but generalizes its error code to every non-length refusal. D1, C6 and the modified selection requirement all say these refusals propagate as `internal_error`.

The launcher has two distinct mappings:

- `cli/lib/src/process/launch.dart:96-116` throws `Unrepresentable` for a NUL or lone surrogate, including in an argument.
- `cli/lib/src/commands/review.dart:20-35` passes exceptions through `VcsStop.refusal` before considering `internal_error`. `cli/lib/src/vcs/stop.dart:20-35` maps `Unrepresentable` to `not_utf8`.
- `cli/lib/src/process/bounded_run.dart:132-143` explicitly documents the distinction between `Unrepresentable` and `UnsafeBatchArgument`.

The cited eval at `evals/review-routes/test_review_run.py:2083-2092` proves only the unsafe batch character case. It does not establish D1's broader claim.

An implementation following the proposed requirement would turn an existing named input refusal into an internal failure. An implementation preserving the current exception propagation would violate the new requirement. Both cases must stop selection without probing another route, but they must retain their respective error codes.

### Moderate

**M1. The launcher diagnostic scenario promises text that the new display bound can remove.**

The previous C1 repair removes the unreliable stderr-provenance inference. That resolves the original attribution problem. However, the replacement scenario now requires a failed target launch to produce a reason ending in the complete `bounded: cannot start <path>: <error> (<resolved path>)` diagnostic.

`cli/lib/src/process/exec_helper.dart:134-166` constructs that diagnostic by putting the executable path before the error. D5 and C4 truncate the stderr line to 200 characters. With a resolved executable path longer than the remaining allowance, the excerpt contains the prefix and part of the path but none of the start error. The separately appended path does not recover the missing explanation.

The two requirements cannot both hold for that input. This is particularly relevant to a change that explicitly covers long Windows paths.

Specify what survives truncation without inferring who wrote the diagnostic. Cover a long launcher diagnostic as well as the existing short one, and make the scenario's guarantee consistent with the chosen bound.

**M2. The proposal still promises a persisted warning that D3 deliberately excludes.**

The proposal's What Changes section says the skill shows the fallback warning “to the user and in the receipt.” D3 and the modified selection requirement instead assign it to the selection output and the skill's report, explicitly excluding it from the CLI receipt.

`cli/lib/src/review/run.dart:2692-2715` confirms that the saved-selection loader returns only `skipped`. The existing Antigravity warning is independently generated at `:2166` and returned alongside the receipt at `:2212` and `:2231`, not inside it.

The previous M4 repair establishes a workable ownership model in the design and specification, but the proposal still advertises a different contract. A consumer relying on the proposal could look for the warning in a persisted receipt and never find it.

Change the proposal to say “in the skill's receipt report,” and preserve the distinction between the selection fallback warning and the independently generated top-level Antigravity run warning.

**M3. The version display bound can hide the actual below-floor version that the existing specification requires.**

D5 correctly separates comparison of the complete version line from truncation of its displayed text. However, `_extractVersion` searches for a version anywhere in the line (`cli/lib/src/review/run.dart:2604-2610`), while `_ompFloorReason` and `_agyFloorReason` currently display the original line (`:2542-2552`).

A wrapper can print a long prefix followed by `omp/18.18.0`. The complete-line comparison correctly rejects it, but truncating the displayed line to its first 200 characters can omit `18.18.0` entirely.

The unchanged `openspec/specs/review-routes/spec.md:342-344` requires the skip reason to name both the actual version and the required version. The analogous Antigravity scenario at `:432-434` has the same requirement. The new oversized-version scenario covers only a line containing no version.

Use the parsed version in a below-floor diagnostic when one exists, subject to the display bound. Reserve the bounded raw excerpt for an unparseable response. Add a scenario with a recognizable below-floor version beyond the display cutoff.

### Suggestions

None.

## Verdict

VERDICT: REVISE

The longer model deadline, ordered fallback warnings and distinction between absent and unusable routes address the original failure. The proposed partial supersession of ADR 0007 is appropriate, and ADR 0051's native-harness restriction remains intact.

The previous repairs also resolve the stderr-provenance inference, multiple-warning ordering and the unbounded version-line exposure. The remaining interface incompatibility and incorrect refusal mapping prevent approval. The diagnostic and warning-ownership inconsistencies should be resolved before implementation.

## Required Changes

1. Account for the incompatible selection result by raising `interface` from 3 to 4, updating the native-cli requirements, skill compatibility checks, interface pins and affected tests together. Distinguish this from a release-version bump.
2. Correct D1, C6 and the review-routes delta to preserve `not_utf8` for non-length `Unrepresentable` refusals and `internal_error` for unsafe batch arguments. Require that neither case probes a later route, with separate scenarios.
3. Reconcile the failed-target-launch scenario with the 200-character stderr bound. Specify and test the behavior of a diagnostic whose executable path consumes the excerpt.
4. Align the proposal with D3's warning ownership. Preserve the existing independently generated top-level Antigravity run warning.
5. Preserve the recognizable below-floor version in bounded diagnostics and add a scenario where the version appears beyond the raw display cutoff.

CHANGES_APPLIED: n/a

## Rebuttals

None.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NCwic2NvcGVfcm91bmQiOjQsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiQzE6IEFudGlncmF2aXR5IGhvc3QgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gYWJzZW50IHJvdXRlcywgbmV3IHVudXNhYmxlLXJvdXRlIHNjZW5hcmlvOyBNMTogb25lIHJlYXNvbiBmb3JtYXQgaW4gYm90aCBkZWx0YXM7IE0yOiA3MCBzIGRlc2NyaWJlZCBhcyBzdW1tZWQgZGVhZGxpbmVzLCBub3QgYSB3YWxsLWNsb2NrIGJvdW5kOyBNMzogbWFsZm9ybWVkIHByb2JlIGFuc3dlcnMgbmFtZWQgcGVyIHByb2JlIHdpdGggc2NlbmFyaW9zOyBNNDogT01QIG9ic2VydmF0aW9ucyBtb3ZlZCB0byBBMS1BNCwgQzMgcmV3b3JkZWQ7IE01OiBzdGRlcnIgYm91bmQgcmVxdWlyZW1lbnQsIHNjZW5hcmlvcyBhbmQgQzQifSx7InJvdW5kIjozLCJyZXBhaXJzIjoiQzE6IG5ldyBENywgbGF1bmNoZXIgc2V0cyB0YXJnZXRTdGFydEVycm9yIGZyb20gdGhlIGhlbHBlciBvbmUtbGluZSBleGl0IDEyNywgdGVzdGVkIHRocm91Z2ggdGhlIHJlYWwgaGVscGVyOyBzY2VuYXJpb3MgZm9yIGEgZmFpbGVkIHN0YXJ0IGFuZCBhIHJlYWwgZXhpdCAxMjcuIE0xOiBvdXRwdXQtbGltaXQgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gcmV2aWV3IHJ1bnMsIG5ldyBSb3V0ZSBwcm9iZSBvdXRwdXQgaXMgYm91bmRlZCByZXF1aXJlbWVudC4gTTI6IG1hbGZvcm1lZC1hbnN3ZXIgcmVxdWlyZW1lbnQgbmFycm93ZWQgdG8gT01QIHByb2JlcywgYWd5IHJlYWQgYXMgYmVmb3JlLiBNMzogYWd5IEdpdCBsb29rdXAgYWRkZWQgdG8gdGhlIHNlbGVjdGlvbiBib3VuZCBhbmQgZmxvdywgbm8gdG90YWwgYm91bmQgY2xhaW1lZC4gTTQ6IEM1IGNhcnJpZWQgaW52YXJpYW50LCBzdGF0ZWQgaW4gdGhlIG5hdGl2ZS1jbGkgcmVxdWlyZW1lbnQifSx7InJvdW5kIjozLCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyOiBvbmUgbW9yZSBkZXNpZ24gcGFzcyBsaW1pdGVkIHRvIHRoZSA1IHJvdW5kLTMgcmVwYWlycyAoZHJvcCB0aGUgc3RkZXJyLWJhc2VkIHN0YXJ0IGd1ZXNzLCBsZW5ndGggcmVmdXNhbHMgb25seSwgb3JkZXJlZCB3YXJuaW5nIHNjZW5hcmlvLCBib3VuZGVkIHZlcnNpb24gdGV4dCwgd2FybmluZyBvd25lcnNoaXApIn0seyJyb3VuZCI6NCwicmVwYWlycyI6IlNjb3BlZCBwYXNzOiAxIGRyb3BwZWQgRDcsIGEgdGFyZ2V0IHRoZSBoZWxwZXIgY2Fubm90IHN0YXJ0IHJlcG9ydHMgdGhlIGhlbHBlciBleGl0IDEyNyBhbmQgaXRzIGxpbmU7IDIgb25seSBsZW5ndGggcmVmdXNhbHMgbWFrZSBhIHJvdXRlIHVudXNhYmxlLCBvdGhlciByZWZ1c2FscyBzdGF5IGludGVybmFsX2Vycm9yIChDNiwgc2NlbmFyaW8pOyAzIG9yZGVyZWQgd2FybmluZyBjbGF1c2VzLCBhYnNlbnQgcm91dGVzIGFkZCBub25lLCBjb21iaW5lZCBhZ3kgc2NlbmFyaW87IDQgdmVyc2lvbiB0ZXh0IGluIHJlYXNvbnMgYm91bmRlZCB0byAyMDAgY2hhcnMgKHJlcXVpcmVtZW50IHJlbmFtZWQsIHNjZW5hcmlvLCBDNCk7IDUgd2FybmluZyBsaXZlcyBpbiBzZWxlY3Qgb3V0cHV0IG9ubHksIHNhdmVkLXNlbGVjdGlvbiBjbGFpbSBmaXhlZCwgc2NlbmFyaW8uIFMzLCBTNCwgRDMgbm93IG93bmVyLWNob3NlbiJ9XX0= -->

## Review progress

- Validated round: 4 (scope round 4)
- Repairs before round 2: "C1: Antigravity host requirement narrowed to absent routes, new unusable-route scenario; M1: one reason format in both deltas; M2: 70 s described as summed deadlines, not a wall-clock bound; M3: malformed probe answers named per probe with scenarios; M4: OMP observations moved to A1-A4, C3 reworded; M5: stderr bound requirement, scenarios and C4"
- Repairs before round 3: "C1: new D7, launcher sets targetStartError from the helper one-line exit 127, tested through the real helper; scenarios for a failed start and a real exit 127. M1: output-limit requirement narrowed to review runs, new Route probe output is bounded requirement. M2: malformed-answer requirement narrowed to OMP probes, agy read as before. M3: agy Git lookup added to the selection bound and flow, no total bound claimed. M4: C5 carried invariant, stated in the native-cli requirement"
- Owner round 3: `scoped-pass` — "Owner: one more design pass limited to the 5 round-3 repairs (drop the stderr-based start guess, length refusals only, ordered warning scenario, bounded version text, warning ownership)"
- Repairs before round 4: "Scoped pass: 1 dropped D7, a target the helper cannot start reports the helper exit 127 and its line; 2 only length refusals make a route unusable, other refusals stay internal_error (C6, scenario); 3 ordered warning clauses, absent routes add none, combined agy scenario; 4 version text in reasons bounded to 200 chars (requirement renamed, scenario, C4); 5 warning lives in select output only, saved-selection claim fixed, scenario. S3, S4, D3 now owner-chosen"
