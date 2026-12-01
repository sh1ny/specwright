# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The change edits four existing specifications; it adds or connects no runtime components. |
| T2 State | No | No work-tree state, bookmark, PR state or persisted record changes. |
| T3 Concurrency | No | No new process, timer, retry or ordering rule. |
| T4 Boundaries | No | The deltas describe current interfaces; they change no arguments, formats or protocols. |
| T5 Volume | No | No executable work or data grows. |
| T6 Risk | No | The text preserves existing undo and PR guards; it introduces no operation on user data. |

TIER: LIGHT

## Context

- ADR 0040 removed the shims in favor of direct `sw` calls (`docs/adr/0040-skills-call-the-projects-sw-directly.md:10-17`). ADR 0042 sets interface 3; ADR 0043 keeps the undo planner's version check against the checkout it uses (`docs/adr/0042-skills-and-sw-move-to-interface-3.md:12-16`, `docs/adr/0043-the-undo-planner-checks-the-version-of-the-checkout-it-uses.md:12-16`).
- Undo planning emits `cwd` and `argv` for each step (`cli/lib/src/finish/undo_plan.dart:1711-1727`). On jj, a dirty alternate checkout is refused during planning; a clean one gets branch, cleanliness and tip checks before `jj new` (`cli/lib/src/finish/undo_plan.dart:1285-1294,1897-1926`). The jj sequence moves files, restores modified specs, removes added ones, commits the named paths and moves the bookmark (`cli/lib/src/finish/undo_plan.dart:2062-2074,2094-2105`).
- GitButler guards the named applied branch, its tip, touched paths and destinations, then restores using a read of filtered bytes and commits named paths through `sw vcs commit` (`cli/lib/src/finish/undo_plan.dart:1863-1891,2062-2081,2094-2137`, `cli/lib/src/finish/undo_step.dart:223-250`). No Git write is part of the undo (ADR 0018, `docs/adr/0018-vcs-backends-git-jj-gitbutler.md:25`).
- The snapshot and reply fixtures cover parsed JSON, revision refusal, and the removed reviewer option (`evals/pr-pair/test_pr_snapshot.py:24-29,394-417`, `evals/pr-pair/test_pr_reply.py:44-61`). Parity fixtures check the digest against each config's own bytes and preserve the `reviewers.py:` diagnostic prefix (`evals/pr-pair/test_parity.py:163-176,305-312`). ADR 0033 preserves workflow outcomes rather than Python formatting (`docs/adr/0033-sw-may-ship-focused-hook-free-packages.md:17,26`).
- The current suite map covers the native release and finish command paths and maps `openspec/**` to its strict check (`evals/suites.json:15,28,36-37,48`). Existing scratch tests cover selection reasons, lone-file routing and unstaged changes (`evals/runner/test_changed.py:88-105,115-120`).
- The finish eval invokes the native planner against an unreachable origin and checks the Dart source for network calls (`evals/finish/test_undo_plan.py:119-160`).

## Decisions

No additional design decisions. The specification updates follow the approved scope and existing behavior.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Contract source | Existing native behavior for #244–#248 | Runtime changes or unrelated history sweep | Low | Yes: workflow contract | User |

## Assumptions

None.

## Carried constraints

- **C1:** jj undo checks branch, tip and touched paths, and commits only touched paths through jj. Kind: invariant. Destination: `spec: specs/vcs-backends/spec.md → Requirement: The archive undo plan uses jj on a jj repo`.
- **C2:** GitButler undo uses Git reads only and commits exactly the named paths through its backend. Kind: invariant. Destination: `spec: specs/vcs-backends/spec.md → Requirement: The archive undo plan uses GitButler on a GitButler repo`.
- **C3:** Snapshot uses the format 2 config digest and retains the `reviewers.py:` diagnostic prefix. Kind: invariant. Destination: `spec: specs/pr-script-runtime/spec.md → Requirement: sw pr snapshot and sw pr reply have native output contracts`.
- **C4:** Changed-path examples use tracked paths and the targets in the checked-in suite map. Kind: invariant. Destination: `spec: specs/eval-runner/spec.md → Requirement: Changed paths select mapped targets`.
- **C5:** Planning an undo never needs a GitHub login or a network call. Kind: invariant. Destination: `spec: specs/change-finish/spec.md → Requirement: The undo planner runs no network command`.
