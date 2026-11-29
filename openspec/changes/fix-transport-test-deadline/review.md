# Review

## Metadata

- **Round:** 5, full owner-checkpoint review
- **Prior round:** Round 4 returned `REVISE` on POSIX driver-loss cleanup, independent Git and jj assertions, and the credential evidence invariant.
- **Reviewer:** Codex, independent read-only review
- **Reviewed:** The full proposal and design, the validated round-4 review, the architecture index, accepted ADRs 0031 and 0045, every cited tracked source range at `HEAD`, and the full architecture checklist. The proposal opts out of spec deltas, so the spec-scenario and test-map checks do not apply. No installed project skills apply. No files were modified and no tests were run.

## Findings

### Critical (blocking)

None.

### Moderate

1. **The driver guard leaves a race with late readiness.** The guard releases connected fixtures and then waits for the dispatcher. The design does not say what happens to the listener or to a connection accepted after that release step. If the guard fires before a local Git or jj peer connects, the peer can connect afterward and wait for release while the dispatcher waits for the peer. Those local calls deliberately have no deadline. The outer Python timeout eventually breaks the hang, but the driver's stated recovery cannot finish. [Failure handling](/F:/Dev/Orca/Workspace/specwright/fix-transport-test-deadline/openspec/changes/fix-transport-test-deadline/design.md:94) · [Connection lifecycle](/F:/Dev/Orca/Workspace/specwright/fix-transport-test-deadline/openspec/changes/fix-transport-test-deadline/design.md:108)

2. **The marker-independent cleanup rule has no carried destination.** The repaired design relies on every deliberately held fixture exiting when the driver disappears, and on the fake Git parent waiting for its descendant. C2 preserves exclusive socket ownership and the evidence required for a passing assertion, but it does not preserve the fixture's behavior on driver loss. A later fixture edit could keep the normal deadline cases passing while reintroducing a leaked process on POSIX when the spawn marker is missing. [Carried constraints](/F:/Dev/Orca/Workspace/specwright/fix-transport-test-deadline/openspec/changes/fix-transport-test-deadline/design.md:49) · [Driver-loss cleanup](/F:/Dev/Orca/Workspace/specwright/fix-transport-test-deadline/openspec/changes/fix-transport-test-deadline/design.md:112) · [Best-effort marker write](/F:/Dev/Orca/Workspace/specwright/fix-transport-test-deadline/cli/lib/src/process/posix_tree.dart:39)

3. **The timer selection rule needs to exclude the hang guard explicitly.** D1 requires exactly one active timer at bounded readiness and none at local readiness. The local acceptance paragraph counts active *deadline* timers. The independent guard is still live at either readiness event. If its timer is registered through the same zone hook, the literal all-active count rejects both cases. Keep the guard outside the probe's registry and specify how the driver limits the check to dispatcher timers. The cited precedent filters a known lookup duration and does not establish this driver's registration boundary. [D1](/F:/Dev/Orca/Workspace/specwright/fix-transport-test-deadline/openspec/changes/fix-transport-test-deadline/design.md:29) · [Timer-hook precedent](/F:/Dev/Orca/Workspace/specwright/fix-transport-test-deadline/cli/test/fence/fenced_text_test.dart:207)

### Suggestions

None.

## Verdict

VERDICT: APPROVE_WITH_CHANGES

## Required Changes

1. In **Failure & Visibility** and **Flow & State Gaps**, specify that the guard latches failure and closes the listener before awaiting the dispatcher. Close any peer accepted after the failure latch, including a connection already queued for delivery. Keep all guard-initiated closure out of the passing EOF check.
2. Add one carried invariant for marker-independent driver-loss cleanup. Name one fixture documentation destination and record that a deliberately held peer must exit if the driver disappears before or after readiness, and that the fake Git parent waits for the descendant to exit.
3. In D1 and **State & Ownership**, define the timer registry as belonging to the dispatcher zone. Create the independent guard outside that zone and use the same registry for the one-active-deadline and zero-active-deadline checks. Keep the guard and its stopwatch active through result validation.

CHANGES_APPLIED: no

## Rebuttals

- **Round 4, POSIX marker failure.** The original blocking claim is fixed. The design now allows `go` after a failed marker write and uses the fixture's connection to release deliberately held work after driver loss. Sweeps remain best effort. The open findings cover the live driver's guard race and preservation of the driver-loss invariant.
- **Round 4, independent Git and jj checks.** Fixed. Each invocation must reach its own selected operation, observe zero active deadlines before release, and succeed.
- **Round 4, credential evidence.** Fixed. C5 gives the per-dispatch log, readiness-time snapshot, call order, cwd, and token checks one driver documentation destination. The prior credential and launch citations still support the ordering.
- **Earlier guard and termination findings.** The design retains the earlier monotonic guard, sticky failure, readiness-triggered manual expiry, and exclusive peer-initiated EOF for both bounded cases. The open timer finding concerns which registrations the probe counts.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NSwic2NvcGVfcm91bmQiOjUsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiU3RhcnQgdGhlIHRlc3QgZ3VhcmQgYmVmb3JlIGRpc3BhdGNoIGFuZCBjbGVhciBvdmVycmlkZXM7IG9ic2VydmUgYWxsIHRpbWVycyBhdCB0aGUgc2VsZWN0ZWQgb3BlcmF0aW9uLCBhc3NlcnQgcHJpb3IgY3JlZGVudGlhbCBjYWxscyBhbmQgZXhhY3QgcmVzdWx0cywgZGlzdGluZ3Vpc2ggcGVlciBFT0YgZnJvbSBndWFyZCBjbGVhbnVwLCBhbmQgcmVjb3JkIHRoZSB0aHJlZSBjb25zdHJhaW50cy4ifSx7InJvdW5kIjozLCJyZXBhaXJzIjoiUmVxdWlyZSBleGNsdXNpdmUgcGVlciBFT0YgZm9yIGJvdGggYm91bmRlZCBjYXNlczsgc2NvcGUgYW5kIHZlcmlmeSBvcmRlcmVkIGNyZWRlbnRpYWxzOyBhc3NpZ24gc2NvcGVkIGVtZXJnZW5jeSBjbGVhbnVwIHRvIHRoZSBQeXRob24gZml4dHVyZSBmb3Igc3VpdGUgYW5kIGRpcmVjdCBydW5zOyBncm91bmQgYW5kIGNoZWNrIHRoZSBlYXJsaWVyIGd1YXJkIGFuZCB0aGUgcmVhZGluZXNzLXRyaWdnZXJlZCBtYW51YWwgZXhwaXJ5LiJ9LHsicm91bmQiOjMsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgYXV0aG9yaXplZCBvbmUgcGFzcyBsaW1pdGVkIHRvIFBPU0lYIGNsZWFudXAgb3duZXJzaGlwIGFuZCByZWFwaW5nLCBleGFjdCBjcmVkZW50aWFsIGFuZCBsYXVuY2ggY2l0YXRpb25zLCBhbmQgdGhlIGNhcnJpZWQgZ3VhcmQgaW52YXJpYW50LiJ9LHsicm91bmQiOjQsInJlcGFpcnMiOiJLZWVwIHRoZSBQT1NJWCBkcml2ZXIgaW4gdGhlIHN1aXRlIGdyb3VwIGFuZCBzY29wZSB0aGUgZGV0YWNoZWQtaGVscGVyIHN3ZWVwLCBjaXRlIHRoZSBjb21wbGV0ZSBpZGVudGl0eSBhbmQgbGF1bmNoIGxpbmVzLCBhbmQgY2FycnkgZm9yd2FyZCBlYXJsaWVyIG1vbm90b25pYyBndWFyZCBhbmQgc3RpY2t5IGZhaWx1cmUgcnVsZXMuIn0seyJyb3VuZCI6NCwiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJPd25lciBhdXRob3JpemVkIHJlcGFpcnMgb25seSBmb3IgZHJpdmVyLWxvc3MgY2xlYW51cCB3aXRoIGJlc3QtZWZmb3J0IHN3ZWVwcywgaW5kZXBlbmRlbnQgR2l0IGFuZCBqaiBhc3NlcnRpb25zLCBhbmQgdGhlIGNyZWRlbnRpYWwgZXZpZGVuY2UgaW52YXJpYW50LiJ9LHsicm91bmQiOjUsInJlcGFpcnMiOiJDb3JyZWN0IG1pc3NpbmctbWFya2VyIHNlbWFudGljcyBhbmQgcmVxdWlyZSB3YWl0aW5nIGZpeHR1cmVzIHRvIHVud2luZCBvbiBkcml2ZXIgbG9zczsgcmVxdWlyZSBHaXQgYW5kIGpqIGluZGVwZW5kZW50bHk7IHJlY29yZCB0aGUgcGVyLWRpc3BhdGNoIGNyZWRlbnRpYWwgZXZpZGVuY2UgaW52YXJpYW50LiJ9XX0= -->

## Review progress

- Validated round: 5 (scope round 5)
- Repairs before round 2: "Start the test guard before dispatch and clear overrides; observe all timers at the selected operation, assert prior credential calls and exact results, distinguish peer EOF from guard cleanup, and record the three constraints."
- Repairs before round 3: "Require exclusive peer EOF for both bounded cases; scope and verify ordered credentials; assign scoped emergency cleanup to the Python fixture for suite and direct runs; ground and check the earlier guard and the readiness-triggered manual expiry."
- Owner round 3: `scoped-pass` — "Owner authorized one pass limited to POSIX cleanup ownership and reaping, exact credential and launch citations, and the carried guard invariant."
- Repairs before round 4: "Keep the POSIX driver in the suite group and scope the detached-helper sweep, cite the complete identity and launch lines, and carry forward earlier monotonic guard and sticky failure rules."
- Owner round 4: `scoped-pass` — "Owner authorized repairs only for driver-loss cleanup with best-effort sweeps, independent Git and jj assertions, and the credential evidence invariant."
- Repairs before round 5: "Correct missing-marker semantics and require waiting fixtures to unwind on driver loss; require Git and jj independently; record the per-dispatch credential evidence invariant."
