I'm recommending **APPROVE**. There are no Critical or Moderate findings. The round-6 fix is in the design, and I did not reopen any item you skipped. There are three Suggestions, and none of them blocks.

# Review

## Metadata

- **Round:** 7 (owner checkpoint review after the round-6 `scoped-pass`)
- **Prior round:** Round 6 gave `APPROVE_WITH_CHANGES` with one Moderate finding, M1: the scanner's tool-gate error would escape `runReviewer` and come out as `internal_error` with exit 1. The fix is now in D4 (design.md:118) and in the THEN clause of the spec delta (spec delta:49).
- **Reviewer:** fresh-context subagent (Claude Code, claude-opus-5-5)
- **Reviewed:**
  - **Change files:** `openspec/changes/add-agy-reviewer-route/{proposal.md,design.md,review.md,specs/review-routes/spec.md}`
  - **Specs, architecture and ADRs:** `openspec/specs/review-routes/spec.md`, `openspec/architecture.md`, `docs/adr/0007-…md`, `docs/adr/0035-…md`, `openspec/schemas/specwright/templates/review.md`
  - **Code:**
    - `cli/lib/src/review/routes.dart` (whole file)
    - `cli/lib/src/review/run.dart` lines 1-650, 1620-2260 and 2420-2540
    - `cli/lib/src/process/bounded_run.dart` lines 255-294, 430-474 and 630-734
    - `cli/lib/src/commands/review.dart` (whole file)

## Findings

### Critical (blocking)

None.

### Moderate

None.

### Suggestions

**S1. Fail at the first `step_update` for tools that no deny rule covers, whatever its state or message.**
- **What D4 does now:** for any tool outside the read-only set, it waits for a final state before deciding (design.md:117-118). It treats an `ERROR` whose message contains `Matches user-configured deny rule` as a denial.
- **Why that is weaker than needed for some tools:** the design already lists the tools that no deny rule can block (design.md:75): `search_web`, `list_resources`, `read_resource`, `invoke_subagent`, `schedule`, and others. For these tools, that denial message can never be real.
- **The consequences:**
  - `invoke_subagent` only reaches `DONE` after the whole subagent run, and the subagent's own tool calls never appear in the stream (design.md:144). So the gate fires only after all of that work is finished.
  - An `ERROR` from `read_resource` whose text happens to contain the deny phrase would be counted as a denial and the review would pass. That text can come from an MCP server's error message.
- **The fix:** for a tool on the "not covered" list, stop at its first `step_update`. Count denials only for tools in the namespaces the deny rules cover. The `denied_attempts: 1` scenario (`run_command`) is unaffected.
- This repeats the round-6 S1 suggestion with the second consequence added.

**S2. Cover `scanner.finish()` with the same tool-gate handler.**
- **The gap:** the handler wraps only `_runNative` (run.dart:1674-1684, design.md:118). `scanner?.finish()` runs after that call, at run.dart:1685.
- **How it is reached:** suppose the last stdout line has no trailing newline and is a tool step that trips the gate. Then `finish()` throws outside the handler. Placing D4's "non-terminal tool step at EOF" check in `finish()` has the same effect.
- **The consequence:** the run comes out as exit 1 `internal_error` with no receipt and no tool name (commands/review.dart:22-35). That is the round-6 M1 problem again, on a narrower path. It still fails safe, because nothing is written.
- **The fix:** either extend the handler to cover `finish()`, or have `finish()` set a flag that the agy validation branch checks inside the `try` block (run.dart:1736).

**S3. Earlier suggestions that still stand.**
- **Round-6 S2:** a line over 16 MiB is thrown away and only sets `tooLarge` (run.dart:2464-2470), so a `step_update` on that line is never checked until after `agy` exits. For `agy`, the scanner could stop the run as soon as `tooLarge` is set.
- **Round-6 S3:** neither the main receipt requirement (spec.md:113-114) nor ADR 0035:15 mentions:
  - `denied_attempts`
  - that `disabled` holds the six deny rules for `agy`
  - that `tools` is `null` for `agy` (run.dart:1980-1988)

**Citations checked:**
- **routes.dart:** 36-43, 58-144, 176-251, 494-659, 600-610.
- **run.dart:** 31-35, 36-39, 68-70, 234-305, 535-576, 578-584, 1667-1832, 1674-1684, 1683, 1963-2010, 2436-2520.
- **bounded_run.dart:** 450-456, 716-725.
- **commands/review.dart:** 22-35.

All of them match what the design says about them. The deltas for the MODIFIED requirements keep every scenario from the main spec. The design records a destination for each carried constraint (C1-C4).

## Verdict

VERDICT: APPROVE

## Required Changes

CHANGES_APPLIED: n/a

## Rebuttals

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Nywic2NvcGVfcm91bmQiOjcsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiUmVjb3JkZWQgYWd5IDEuNS4yMSBDMTEgdG9vbCBpbnZlbnRvcnkgYW5kIGxpdmUgZGVuaWFsIHRyaWFsczsgcmFpc2VkIGZsb29yIHRvIDEuNS4yMTsgZG9jdW1lbnRlZCBob29rcy93b3Jrc3BhY2Uvc2VhcmNoX3dlYi9saXN0X3Jlc291cmNlcyBsaW1pdHMgYW5kIERlbnk-QXNrPkFsbG93IHByZWNlZGVuY2U7IHNjb3BlZCBBRFIgMDA0OCB0byBhbWVuZCBBRFIgMDAwNyBhbmQgcmFpc2VkIFMyIHJldmVyc2FsIGNvc3Q7IGFkZGVkIHJlY2VpcHQuZGlzYWJsZWQsIEM0LCBhbmQgdGlnaHRlbmVkIGFneV90b29fb2xkIHNwZWMgVEhFTi4ifSx7InJvdW5kIjozLCJyZXBhaXJzIjoiS2VwdCBkZWZhdWx0IHJldmlldy5vcmRlciBhcyBbY29kZXgsIGNsYXVkZSwgb21wXSBzbyBhZ3kgaXMgb3B0LWluOyByZWNvcmRlZCBsaXZlIHdvcmtzcGFjZS1ob29rIGFuZCBzZXR0aW5ncy5qc29uIG5vbi1wZXJzaXN0ZW5jZSB0cmlhbCBvbiBhZ3kgMS41LjIxOyBzY29wZWQgQURSIDAwNDggdG8gYW1lbmQgYm90aCBBRFIgMDAwNyBhbmQgQURSIDAwMzUgd2l0aCBvbmUgY29uc2lzdGVudCBmaWxlbmFtZTsgZG9jdW1lbnRlZCBhbGwgMjggZmxhZ3Mgb2YgYWd5IDEuNS4yMSAtLWhlbHA7IGFkZGVkIHJlY2VpcHQuZGVuaWVkX2F0dGVtcHRzIGZvciBUT09MX0VSUk9SIGRlbmlhbHM7IG1hZGUgbm9uLUdlbWluaSB3YXJuaW5nIGNoZWNrIHJldmlldy5tb2RlbHMuYWd5IGNvbnNpc3RlbnRseTsgYWRkZWQgZW1wdHkgYWd5IG1vZGVscyBzdGRvdXQgdG8gc3BlYy4ifSx7InJvdW5kIjozLCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyIGRlY2lzaW9uOiBjbG9zZSB3ZWIvTUNQIGdhcCBieSBmYWlsaW5nIGNsb3NlZCAoc3RhdHVzOiBpbnZhbGlkKSB3aGVuIHRoZSBhZ3kgc3RyZWFtIGV4ZWN1dGVzIGFueSB0b29sIG91dHNpZGUgdGhlIHJlYWQtb25seSBsb2NhbCBzZXQgd2hpbGUga2VlcGluZyBvbmx5IGRvY3VtZW50ZWQgcGVybWlzc2lvbnMuZGVueSBydWxlczsga2VlcCBNNCBkZW5pZWRfYXR0ZW1wdHM6IDEgc2NlbmFyaW8gYW5kIE0yL00zIG9uZS1saW5lcnMgaW4gQURSIDAwNDg7IHNraXAgaW5pdC50b29scyBleGFjdC1pbnZlbnRvcnkgY2hlY2ssIGV4dHJhIGxpdmUgaW52b2tlX3N1YmFnZW50L3NjaGVkdWxlIHRyaWFscywgTTEgZW1wdHkgYXJncyBhbGxvd2xpc3QsIGFuZCBNNSB0cnVzdGVkLWRpciBob29rIHRlc3RzLiJ9LHsicm91bmQiOjQsInJlcGFpcnMiOiJBcHBsaWVkIG93bmVyIHNjb3BlZC1wYXNzIGRlY2lzaW9uOiBhZGRlZCBmYWlsLWNsb3NlZCBzdGVwX3VwZGF0ZSByZWFkLW9ubHkgdG9vbCBnYXRlIGZvciBub24tcmVhZC1vbmx5IHRvb2xzIHJ1bm5pbmcgd2l0aG91dCBwZXJtaXNzaW9uIGRlbmlhbCwgYWRkZWQgTTQgZGVuaWVkX2F0dGVtcHRzOiAxIHNwZWMgc2NlbmFyaW8sIGFkZGVkIE0yIGhlYWRsZXNzIGhpc3RvcnkgYW5kIE0zIHVuc2V0LW1vZGVsIG9uZS1saW5lcnMgdG8gRDcvQzIvQURSIDAwNDgsIG1vdmVkIG5vbi1HZW1pbmkgc2NlbmFyaW8gdW5kZXIgcHJvYmUgcmVxdWlyZW1lbnQuIn0seyJyb3VuZCI6NCwiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJDb25maXJtIHJvdW5kLTQgQVBQUk9WRV9XSVRIX0NIQU5HRVMgUmVxdWlyZWQgQ2hhbmdlcyAxLTMgYXBwbGllZCB1bmRlciBvd25lci1hcHByb3ZlZCBzY29wZWQtcGFzcyJ9LHsicm91bmQiOjUsInJlcGFpcnMiOiJBcHBsaWVkIGFsbCB0aHJlZSBSZXF1aXJlZCBDaGFuZ2VzIGZyb20gcm91bmQgNCBBUFBST1ZFX1dJVEhfQ0hBTkdFUzogTTEgYWxpZ25lZCByZWFkLW9ubHkgc2V0IChyZWFkX2ZpbGUsIHZpZXdfZmlsZSwgZ3JlcF9zZWFyY2gsIGZpbmRfYnlfbmFtZSwgbGlzdF9kaXIsIGxpc3RfcGVybWlzc2lvbnMsIGZpbmlzaCkgYWNyb3NzIEQ0LCBwcm9wb3NhbC5tZCwgc3BlYy5tZCwgYW5kIG1vdmVkIGxpc3RfcGx1Z2luX2FjY291bnRzIHRvIHVuY292ZXJlZCB0b29sczsgTTIgYWRkZWQgQTEgYXNzdW1wdGlvbiBmb3Igc3RlcF91cGRhdGUgdG9vbCBzaGFwZSBhbmQgZmFpbC1jbG9zZWQgcnVsZSBmb3IgdW5yZWNvZ25pc2VkL25vbi10ZXJtaW5hbC9ub24tcGVybWlzc2lvbi1lcnJvciB0b29sIHN0ZXBzOyBNMyB1cGRhdGVkIE1lY2hhbmlzbSBMZWRnZXIsIEQ3LCBDMiwgUmlza3MsIEZhaWx1cmUgdGFibGUsIGFuZCBUMy9UNCBkaWFncmFtIHRvIHN0YXRlIHRoZSBnYXRlIGRldGVjdHMgdW5ibG9ja2VkIHRvb2wgY2FsbHMgYWZ0ZXIgdGhlIGZhY3QgaW4gYWd5IHN0ZG91dCBvbmx5LiJ9LHsicm91bmQiOjUsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiQ29uZmlybSByb3VuZC01IEFQUFJPVkVfV0lUSF9DSEFOR0VTIFJlcXVpcmVkIENoYW5nZXMgMS0zIGFwcGxpZWQgdW5kZXIgb3duZXItYXBwcm92ZWQgc2NvcGVkLXBhc3MifSx7InJvdW5kIjo2LCJyZXBhaXJzIjoiQXBwbGllZCBhbGwgdGhyZWUgUmVxdWlyZWQgQ2hhbmdlcyBmcm9tIHJvdW5kIDUgQVBQUk9WRV9XSVRIX0NIQU5HRVM6IE0xIGNpdGVkIHJ1bi5kYXJ0OjY4LTcwLCByZXF1aXJlZCBzZXBhcmF0ZSBfZGVmYXVsdE9yZGVyID0gWydjb2RleCcsICdjbGF1ZGUnLCAnb21wJ10sIGFuZCBhZGRlZCAnVW5zZXQgb3JkZXIgZG9lcyBub3Qgc2VsZWN0IGFneScgc2NlbmFyaW87IE0yIHNwZWNpZmllZCB0aHJvd2luZyBmcm9tIHN0ZG91dFNpbmsgb24gZmlyc3QgdW5ibG9ja2VkIG5vbi1yZWFkLW9ubHkgdG9vbCBzdGVwIHNvIEJvdW5kZWRSdW4gc3RvcHMgYWd5IGltbWVkaWF0ZWx5IHdpdGhvdXQgd2FpdGluZyBmb3IgcmVzdWx0OyBNMyB0aWdodGVuZWQgcGVybWlzc2lvbi1kZW5pYWwgbWF0Y2ggdG8gJ01hdGNoZXMgdXNlci1jb25maWd1cmVkIGRlbnkgcnVsZScgaW4gRDQgYW5kIE00IHNjZW5hcmlvLiJ9LHsicm91bmQiOjYsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiQ29uZmlybSByb3VuZC02IEFQUFJPVkVfV0lUSF9DSEFOR0VTIFJlcXVpcmVkIENoYW5nZSAxIGFwcGxpZWQgdW5kZXIgb3duZXItYXBwcm92ZWQgc2NvcGVkLXBhc3MifSx7InJvdW5kIjo3LCJyZXBhaXJzIjoiQXBwbGllZCBSZXF1aXJlZCBDaGFuZ2UgMSBmcm9tIHJvdW5kIDYgQVBQUk9WRV9XSVRIX0NIQU5HRVM6IHNwZWNpZmllZCB3cmFwcGluZyBfcnVuTmF0aXZlIGluIHJ1blJldmlld2VyIHRvIGNhdGNoIHRoZSB0b29sLWdhdGUgZXJyb3IsIGJ1aWxkIHRoZSByZWNlaXB0IChwcm9jZXNzX2dyb3VwOiB1bmtub3duLCBkaXNhYmxlZCwgZGVuaWVkX2F0dGVtcHRzKSwgYW5kIGV4aXQgMyBpbnZhbGlkX291dHB1dCBuYW1pbmcgdGhlIHRvb2wgKGNpdGluZyBjb21tYW5kcy9yZXZpZXcuZGFydDoyMi0zNSk7IGFkZGVkICdyb3V0ZTogYWd5JyBhbmQgcmVjZWlwdCB0byB0aGUgc3BlYyBUSEVOLiJ9XX0= -->

## Review progress

- Validated round: 7 (scope round 7)
- Repairs before round 2: "Recorded agy 1.5.21 C11 tool inventory and live denial trials; raised floor to 1.5.21; documented hooks/workspace/search_web/list_resources limits and Deny>Ask>Allow precedence; scoped ADR 0048 to amend ADR 0007 and raised S2 reversal cost; added receipt.disabled, C4, and tightened agy_too_old spec THEN."
- Repairs before round 3: "Kept default review.order as [codex, claude, omp] so agy is opt-in; recorded live workspace-hook and settings.json non-persistence trial on agy 1.5.21; scoped ADR 0048 to amend both ADR 0007 and ADR 0035 with one consistent filename; documented all 28 flags of agy 1.5.21 --help; added receipt.denied_attempts for TOOL_ERROR denials; made non-Gemini warning check review.models.agy consistently; added empty agy models stdout to spec."
- Owner round 3: `scoped-pass` — "Owner decision: close web/MCP gap by failing closed (status: invalid) when the agy stream executes any tool outside the read-only local set while keeping only documented permissions.deny rules; keep M4 denied_attempts: 1 scenario and M2/M3 one-liners in ADR 0048; skip init.tools exact-inventory check, extra live invoke_subagent/schedule trials, M1 empty args allowlist, and M5 trusted-dir hook tests."
- Repairs before round 4: "Applied owner scoped-pass decision: added fail-closed step_update read-only tool gate for non-read-only tools running without permission denial, added M4 denied_attempts: 1 spec scenario, added M2 headless history and M3 unset-model one-liners to D7/C2/ADR 0048, moved non-Gemini scenario under probe requirement."
- Owner round 4: `scoped-pass` — "Confirm round-4 APPROVE_WITH_CHANGES Required Changes 1-3 applied under owner-approved scoped-pass"
- Repairs before round 5: "Applied all three Required Changes from round 4 APPROVE_WITH_CHANGES: M1 aligned read-only set (read_file, view_file, grep_search, find_by_name, list_dir, list_permissions, finish) across D4, proposal.md, spec.md, and moved list_plugin_accounts to uncovered tools; M2 added A1 assumption for step_update tool shape and fail-closed rule for unrecognised/non-terminal/non-permission-error tool steps; M3 updated Mechanism Ledger, D7, C2, Risks, Failure table, and T3/T4 diagram to state the gate detects unblocked tool calls after the fact in agy stdout only."
- Owner round 5: `scoped-pass` — "Confirm round-5 APPROVE_WITH_CHANGES Required Changes 1-3 applied under owner-approved scoped-pass"
- Repairs before round 6: "Applied all three Required Changes from round 5 APPROVE_WITH_CHANGES: M1 cited run.dart:68-70, required separate _defaultOrder = ['codex', 'claude', 'omp'], and added 'Unset order does not select agy' scenario; M2 specified throwing from stdoutSink on first unblocked non-read-only tool step so BoundedRun stops agy immediately without waiting for result; M3 tightened permission-denial match to 'Matches user-configured deny rule' in D4 and M4 scenario."
- Owner round 6: `scoped-pass` — "Confirm round-6 APPROVE_WITH_CHANGES Required Change 1 applied under owner-approved scoped-pass"
- Repairs before round 7: "Applied Required Change 1 from round 6 APPROVE_WITH_CHANGES: specified wrapping _runNative in runReviewer to catch the tool-gate error, build the receipt (process_group: unknown, disabled, denied_attempts), and exit 3 invalid_output naming the tool (citing commands/review.dart:22-35); added 'route: agy' and receipt to the spec THEN."
