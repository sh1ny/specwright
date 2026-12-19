# Review

## Metadata

- **Round:** 1
- **Prior round:** none
- **Reviewer:** Cross-model CLI (OMP)
- **Reviewed:** `omp-probe-git-bash` proposal, both spec deltas and FULL design; ADRs 0007 and 0051; current `review-routes` and `native-cli` specifications; `run.dart`, `bounded_run.dart`, `exec_helper.dart`, `routes.md`, `routes_test.dart`, `test_review_run.py` and `reviewcli.py`.

## Findings

### Critical (blocking)

**C1. D7 cannot reliably distinguish a failed launch from a program that exited 127.**

D7 infers the origin of stderr from its contents. The design explicitly acknowledges that a program printing the helper's diagnostic and exiting 127 will be classified as never started.

`cli/lib/src/process/exec_helper.dart:134-166` writes the diagnostic to the same stderr stream inherited by the target. `cli/lib/src/process/bounded_run.dart:708-715` returns that stream and the exit status without identifying who wrote the diagnostic. Neither supplies the provenance D7 needs.

The consequence is not harmless. Accurate failure attribution is a stated purpose of this change. A reviewer wrapper that reports a nested launch failure using the same diagnostic would be reported as having never started, directing the operator to repair the wrong executable. The two cases have identical observable inputs to D7 but require different answers under the new specification.

Use an unambiguous launcher signal, or explicitly narrow the diagnostic guarantee and document the ambiguity in the specification. The current design promises more than its mechanism can establish.

### Moderate

**M1. D1 and the selection specification disagree about non-length command-line refusals.**

The delta says an installed route whose probe line cannot be represented is skipped. D1 similarly classifies every such route as unusable. However, `_isLengthRefusal` (`run.dart:186-188`) deliberately recognizes only two length failures. Other refusals propagate rather than allowing another route to run.

This distinction is already tested by `evals/review-routes/test_review_run.py:2083-2090`: `provider/a%b` through `omp.cmd` produces `internal_error`, and the next configured Codex route must never be probed. `bounded_run.dart:132-143` also documents that boundary.

Following the new wording literally would change an existing hard stop into an automatic fallback. Following the existing implementation would violate the new wording. Narrow the requirement and D1 to length refusals, and carry the non-length refusal invariant forward explicitly.

**M2. The warning contract has no scenario covering multiple failures or the existing Antigravity warning.**

D3 promises one clause per unusable route and preservation of the non-Gemini warning. The delta tests only one failed route followed by Codex. The existing warning is produced at `run.dart:425-434`, and the current `review-routes` specification independently requires it at lines 460–462.

For example, with `[omp, codex, agy]`, two failed probes and an available non-Gemini Antigravity model, an implementation that overwrites either warning can satisfy the new fallback scenario while concealing an earlier failure or the cross-model warning.

Add a combined scenario asserting both failed routes, their reasons in configured order, the selected route and the retained non-Gemini warning. Also specify that missing or current-runtime entries do not generate fallback warnings.

**M3. C4 does not bound all probe-controlled text newly promoted into warnings and stop messages.**

The resource table accounts for a 200-character stderr excerpt but not the version string. `_probe` returns the complete first stdout line, and `_ompFloorReason` and `_agyFloorReason` interpolate it directly (`run.dart:2535-2552`). A malformed version response just below the 1 MiB stream cap can therefore become an almost 1 MiB reason.

D2 and D3 duplicate that reason into the message or warning alongside `skipped`, and the skill is instructed to show it. A broken CLI can consequently produce a multi-megabyte selection document and flood the user-facing report despite the new diagnostic bound.

Bound and sanitize probe-controlled version text before including it in a reason. Keep the actual version comparison independent of display truncation. Add a malformed, oversized single-line version scenario.

**M4. The design's saved-selection claim is inaccurate, and warning ownership is underspecified.**

The Flow & State Gaps section says a selection saved before this change has no `warning`. Existing selection already emits one for non-Gemini Antigravity models (`run.dart:425-434`). Moreover, `_loadSelection` (`run.dart:2692-2715`) returns only `skipped`; it discards `warning`.

The proposed skill can report the warning from the original selection, but a consumer reconstructing the receipt from `run` output cannot recover it from the saved selection through the existing loader. This matters because the proposal promises visibility in the receipt, while D3 describes a skill-generated receipt report.

State explicitly whether the warning belongs to the persisted CLI receipt or only to the skill's report. If the latter, require the skill to retain and report the original selection warning rather than expecting `run` to reproduce it. Correct the compatibility claim and cover saved selections both with and without an existing warning.

### Suggestions

None.

## Verdict

VERDICT: REVISE

The longer deadlines and the distinction between absent and unusable routes address the reported failure. The proposed partial supersession of ADR 0007 is appropriate, and ADR 0051's native-harness restriction remains intact. The launch diagnostic guarantee and the command-line refusal boundary need resolution before implementation.

## Required Changes

1. Resolve the D7 provenance problem and align the failure specification, launcher design and tests.
2. Preserve the existing hard-stop behavior for non-length probe refusals in D1, the delta and carried constraints.
3. Specify and test ordered warning aggregation, including the existing Antigravity warning.
4. Bound probe-controlled version text in user-facing diagnostics and update the resource accounting.
5. Clarify warning ownership and correct the saved-selection compatibility claim.

CHANGES_APPLIED: n/a

## Rebuttals

None.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Mywic2NvcGVfcm91bmQiOjMsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkMxOiBBbnRpZ3Jhdml0eSBob3N0IHJlcXVpcmVtZW50IG5hcnJvd2VkIHRvIGFic2VudCByb3V0ZXMsIG5ldyB1bnVzYWJsZS1yb3V0ZSBzY2VuYXJpbzsgTTE6IG9uZSByZWFzb24gZm9ybWF0IGluIGJvdGggZGVsdGFzOyBNMjogNzAgcyBkZXNjcmliZWQgYXMgc3VtbWVkIGRlYWRsaW5lcywgbm90IGEgd2FsbC1jbG9jayBib3VuZDsgTTM6IG1hbGZvcm1lZCBwcm9iZSBhbnN3ZXJzIG5hbWVkIHBlciBwcm9iZSB3aXRoIHNjZW5hcmlvczsgTTQ6IE9NUCBvYnNlcnZhdGlvbnMgbW92ZWQgdG8gQTEtQTQsIEMzIHJld29yZGVkOyBNNTogc3RkZXJyIGJvdW5kIHJlcXVpcmVtZW50LCBzY2VuYXJpb3MgYW5kIEM0In0seyJyb3VuZCI6MywicmVwYWlycyI6IkMxOiBuZXcgRDcsIGxhdW5jaGVyIHNldHMgdGFyZ2V0U3RhcnRFcnJvciBmcm9tIHRoZSBoZWxwZXIgb25lLWxpbmUgZXhpdCAxMjcsIHRlc3RlZCB0aHJvdWdoIHRoZSByZWFsIGhlbHBlcjsgc2NlbmFyaW9zIGZvciBhIGZhaWxlZCBzdGFydCBhbmQgYSByZWFsIGV4aXQgMTI3LiBNMTogb3V0cHV0LWxpbWl0IHJlcXVpcmVtZW50IG5hcnJvd2VkIHRvIHJldmlldyBydW5zLCBuZXcgUm91dGUgcHJvYmUgb3V0cHV0IGlzIGJvdW5kZWQgcmVxdWlyZW1lbnQuIE0yOiBtYWxmb3JtZWQtYW5zd2VyIHJlcXVpcmVtZW50IG5hcnJvd2VkIHRvIE9NUCBwcm9iZXMsIGFneSByZWFkIGFzIGJlZm9yZS4gTTM6IGFneSBHaXQgbG9va3VwIGFkZGVkIHRvIHRoZSBzZWxlY3Rpb24gYm91bmQgYW5kIGZsb3csIG5vIHRvdGFsIGJvdW5kIGNsYWltZWQuIE00OiBDNSBjYXJyaWVkIGludmFyaWFudCwgc3RhdGVkIGluIHRoZSBuYXRpdmUtY2xpIHJlcXVpcmVtZW50In1dfQ== -->

## Review progress

- Validated round: 3 (scope round 3)
- Repairs before round 2: "C1: Antigravity host requirement narrowed to absent routes, new unusable-route scenario; M1: one reason format in both deltas; M2: 70 s described as summed deadlines, not a wall-clock bound; M3: malformed probe answers named per probe with scenarios; M4: OMP observations moved to A1-A4, C3 reworded; M5: stderr bound requirement, scenarios and C4"
- Repairs before round 3: "C1: new D7, launcher sets targetStartError from the helper one-line exit 127, tested through the real helper; scenarios for a failed start and a real exit 127. M1: output-limit requirement narrowed to review runs, new Route probe output is bounded requirement. M2: malformed-answer requirement narrowed to OMP probes, agy read as before. M3: agy Git lookup added to the selection bound and flow, no total bound claimed. M4: C5 carried invariant, stated in the native-cli requirement"
