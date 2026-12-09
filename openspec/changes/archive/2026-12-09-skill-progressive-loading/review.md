# Review

## Metadata

- **Round:** 5. This is a full design review after the owner's round-4 checkpoint (`scoped-pass`: one author repair pass limited to round-4 M1 and M2, then one full recheck, and apply is not approved). The owner limited the repairs, not this review: I ran the whole checklist again on the entire current design.
- **Prior round:** Round 4 returned `APPROVE_WITH_CHANGES` with `CHANGES_APPLIED: no`. Its two Required Changes were:
  - RC1: name the PR YAML settings example's owner and count its bytes;
  - RC2: carry C10 (the Fit messages copies) and C11 (the status/next selection rule) into ADR 0053.

  Suggestions S1–S3 were open.
- **Reviewer:** fresh-context reviewer (Claude Opus 5.5 in Claude Code, isolated from the authoring session)
- **Reviewed:**
  - **Change artifacts:** `openspec/changes/skill-progressive-loading/` (`proposal.md`, `specs/skill-loading/spec.md`, `design.md` and the round-4 `review.md`) and `openspec/roadmap.md:1-40`.
  - **Review rules:** `schemas/specwright/schema.yaml:500-589` and `schemas/specwright/templates/review.md`.
  - **ADRs:** read in full: 0001, 0006 and 0042. ADRs 0039 and 0040 exist, but I did not reread them this round; round 4 read them in full. A glob of `docs/adr/` shows the highest number is 0052, so 0053 is still free.
  - **Skills:**
    - `skills/specwright-pr/SKILL.md:1-70,86-87`, with greps for `specwright-finish` and `planning_store`;
    - `skills/specwright-commit/SKILL.md:16-73`.
  - **CLI:** `cli/lib/src/update/plan.dart:120-159` and `cli/lib/src/update/file_ops.dart:144-159,258-277`.
  - **Evals:**
    - `evals/pr-pair/test_skill_text.py:536-589,855-874`;
    - greps of `evals/` for settings-block readers, `react:`, `poll_interval`, `after_fixes`, `request_as`, agent-merge text and the comment-only meanings.
  - **Not opened:** no symlinked, ignored, untracked or outside file. Every file I opened is under a tracked source tree (`skills/`, `cli/`, `evals/`, `docs/adr/`, `schemas/`, `openspec/`). No shell was available, so I could not run `git ls-files`. Applicable installed project skills: none.
  - **Byte check:** I counted the design's scratch `## Settings and identity` section (design `:114-151`) line by line: UTF-8, LF, and the en dash in `1m–1h` counted as 3 bytes. It comes to exactly 1,362 bytes, as the design states. I also rechecked every entry-composition and activation sum exactly.

<!-- This verdict covers only the contents reviewed. Editing proposal, specs or design afterward (other than applying Required Changes, or an edit confined to the proposal's `## Release Notes` section) voids it. -->

## Findings

### Recheck of the round-4 Required Changes

| RC | Status | Evidence in the current design |
|---|---|---|
| RC1 PR YAML settings example | **Resolved** | <ul><li>**Owner:** the "PR settings example" allocation row (`design.md:86`) and D4 (`:52`) put the block in the PR entry under Settings and identity. It loads for every selector, as `SKILL.md` itself, with no extra file. The `pr-pair` reader row (`:181`) reads it "from the PR entry portion of each applicable view".</li><li>**Existing eval tests:** both settings-block tests slice the entry text from the first `` ```yaml ``: `test_settings_block_lists_the_merge_keys` (`evals/pr-pair/test_skill_text.py:574-578`) and `test_settings_block_has_report_example_and_settle` (`:861-865`). The compact block still satisfies both:<ul><li>`merge: user`, `merge_method:`, `delete_branch:`;</li><li>an indented `report:` and `settle:`;</li><li>`sha_pattern: '`.</li></ul>No eval reads the dropped comment wording (`react:`, `poll_interval`, `after_fixes`, `1m-1h`, the agent-merge comment).</li><li>**Comment-only meanings kept:** `body: '' # empty: never request review` (source `:27`); `main_branch: <main> # auto: main, else master` (source `:23`); `reviewers: {} # omitted: inherit pr.reviewers; {}: none` (source `:54`).</li><li>**Bytes:** I measured the section at 1,362 bytes. 1,362 − 717 = 645, so it takes 645 of the 700-byte PR reserve. The PR entry is 669 + 1,597 + 1,362 + 1,081 + 1,460 + 88 + 55 = 6,312, which is unchanged, so every PR activation total stands: 22,562 / 35,782 / 23,596 / 19,699 / 21,671. All are under their caps, so no stop-and-ask is needed.</li></ul> |
| RC2 C10 and C11 | **Resolved** | <ul><li>C10 and C11 (`design.md:201-202`) match the required text word for word.</li><li>Each has exactly one destination, ADR 0053.</li><li>Each is marked as an invariant.</li></ul> |

### Critical (blocking)

None.

### Moderate

None.

### Suggestions

- **S1 (open since round 3):** D5 picks the feedback phase again when a resumed pass deletes its record and new findings start a new pass (`skills/specwright-pr/SKILL.md:118-121`). The spec requirement "Common activations have bounded instruction size" still does not say that this new pass is measured as its own fresh or limit activation. One sentence would make the eval and later modes count it the same way.
- **S2 (open since round 3):** The shared-feedback byte reasoning (`design.md:167`) still cites only `:116-117,122-125,131-137`. Naming `:119-121` and the repo-local `--branch` clause of `:114` would show that the 4,495-byte figure covers them.
- **S3 (open since round 4):** Roadmap status has 89 bytes of margin (6,911 of 7,000), with many asserted literals compressed into 2,112 bytes. One more line in the reader table would show the step-numbered reader is migrated on purpose: the `mode_step("next", 3)` assertions read the shared status/next selection file through next's view.
- **S4 (new):** The PR entry now has 55 bytes of reserve. The fresh-feedback activation has 404 bytes of margin (23,596 of 24,000). The allocation puts the "unconditional host, account binding, validation and no-fallback rules" from `:59-68` in the entry. The composition table only implies they sit in the 1,597-byte Hard rules count, around the 969-byte preflight and the Never block (`:197-200`, 415 bytes). One sentence saying so would make the remaining entry margin visible. The routing eval and D4's stop-and-ask already catch any overrun at apply.

### Checklist results on the full current design

- **Scope against M10 change 2 (`openspec/roadmap.md:9-20`):**
  - All six skills are split into a thin entry (purpose, hard rules, settings, a routing table) plus one reference per mode.
  - The planning-repo section has one shared owner, read only for a separate repository.
  - Commit keeps its per-task steps inline and routes group mode, reconcile and the planning-repo section out.
  - Front matter, version lines and the `interface 3` line stay in their entries.
  - Every exit budget is projected under its cap:

    | Activation | Projected bytes | Cap |
    |---|---:|---:|
    | PR ship | 22,562 | 42,000 |
    | PR watch | 35,782 | 42,000 |
    | PR feedback (fresh / resumed / at limit) | 23,596 / 19,699 / 21,671 | 24,000 |
    | Roadmap status | 6,911 | 7,000 |
    | Roadmap next | 10,561 | 14,000 |
    | Finish fresh (local / PR) | 17,782 / 16,432 | 18,000 |

  - The hard-rules cap is 4,096 bytes; the largest projected block is 1,875.
- **Owner approvals:**
  - These match the design: one shared sibling reference under the installed branch skill (D1, C9), inline OpenSpec/Git worktree resolution (D1, C2), the three-column `Mode | Reference | When` table (D2) and the 4 KiB cap.
  - There is no change to any workflow command, flag, gate or stop. D4 forbids one and sends any cap conflict to the owner, and the proposal lists no modified capability.
  - Watch's archive goes to `specwright-finish` as a named handoff (`skills/specwright-pr/SKILL.md:171`), so it is rightly not counted inside watch.
- **Packaging:** no new install target is needed for any reference.
  - Every `specwright-*` directory is added to each skills target (`plan.dart:126-133,153-156`).
  - Each directory is copied recursively, `references/` included (`file_ops.dart:148-157,264-277`).
  - Under the shipped-skills install, the planning-repo file reaches `../specwright-branch/references/planning-repo.md` in the same target.
  - The review assets keep their fixed names (C7).
- **Existing eval assertions:** every assertion is kept.
  - Entry-only checks stay entry-only: the `<sw>` definition, `interface`, front matter, Never and the settings block.
  - Mode assertions route through the shared loader (D3).
  - Whole-skill prohibitions widen to every shipped file.
  - The settings-block tests keep reading the entry, which still holds the block.
- **Same-mode helpers:** every budgeted activation lists its helpers:
  - PR: setup, requests and reviewer evidence;
  - PR feedback: classify, rubric, intent, update and the Fit messages copy;
  - roadmap: the status proof and next selection;
  - finish: archive steps, local merge, offers and login setup.

  Store and GitButler files are left out only for repo-local runs (D5, C6).
- **Carried constraints:** C1–C11 each have one destination.
  - The rejected runtime loader and shared install target are carried in C5.
  - The single cross-skill route is C9; the copied and shared rules are C10 and C11.
  - The PR settings block's location is guarded by the existing entry-only tests, so it needs no separate constraint.
  - I found no uncarried invariant with a concrete future break.
- **Cited claims:** these ranges show their claims:
  - commit `:18,29,47-57,59-68,71`;
  - PR `:22-55,61-68,87,171`;
  - `plan.dart` and `file_ops.dart` as above;
  - `pr-pair` `:574-578,861-865`.

  ADR 0006 (OpenSpec resolves the root and compares Git common dirs; no Specwright setting for where planning lives) agrees with D1. That includes D1's refusal to decide loading from `planning_store:`. ADR 0042's interface-3 pin is kept in the entry. `## Assumptions: None` is acceptable, because no uncited claim about existing behaviour depends on an assumption.
- **Ownership, failure, bounds and ordering:**
  - There is no runtime state, cache or concurrency; the eval recomputes from shipped files.
  - A missing reference stops with a reinstall hint.
  - Bounds are in bytes with LF, never elapsed time.
  - Mode is selected before its procedure is read, and resume rechecks fact A (`skills/specwright-finish/SKILL.md:40-45`).
- **Over-engineering:** no runtime loader, manifest or install target. The Mechanism Ledger holds.
- **Specs:** each requirement has a failure or diagnostic scenario, and the THENs are structural, so the routing eval can check them. No scenario is mapped to a user task.
- **Owner test rules:**
  - The design adds no README, docs, prose or prompt matching, and no elapsed-time test.
  - Byte, route and hard-rules checks read only shipped executed files.
  - Release Notes stay in the proposal, and there is no version bump.

## Verdict

VERDICT: APPROVE

## Required Changes

None.

CHANGES_APPLIED: n/a

## Rebuttals

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NSwic2NvcGVfcm91bmQiOjUsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiUmV0YWluZWQgaW5saW5lIGJvdGgtbW9kZSBjb21taXQgcnVsZXMgYW5kIHJlY29uY2lsaWF0aW9uIGdhdGVzOyBjb3JyZWN0ZWQgc291cmNlIGNpdGF0aW9ucyBhbmQgc3RvcmUgYm91bmRhcmllczsgYWxsb2NhdGVkIG1lYXN1cmVkIHNlY3Rpb25zIGFuZCBwcm9qZWN0ZWQgYnl0ZXM7IGRlZmluZWQgbW9kZSBhY2NvdW50aW5nLCBjb25kaXRpb25hbCBoZWxwZXJzLCBhc3NldCByb3V0aW5nIGFuZCBldmFsIG1pZ3JhdGlvbjsgYWRkZWQgdGVzdGFibGUgZmFpbHVyZSBhbmQgZXhhY3QgY2FwIHNjZW5hcmlvcy4ifSx7InJvdW5kIjozLCJyZXBhaXJzIjoiTWVhc3VyZWQgZWFjaCBlbnRyeSBzY3JhdGNoIGxheW91dCBpbmNsdWRpbmcgY29tcGxldGUgaW5saW5lIHBsYW5uaW5nIGFuZCB0aGUgcm91dGUgdGFibGU7IHJlY29tcHV0ZWQgbmluZSBtb2RlIGJ1ZGdldHMgd2l0aCBvbmUgcmVxdWVzdHMgc2l6ZSBhbmQgZnJlc2ggUFIgbG9naW4gc2V0dXA7IGtlcHQgYXJjaGl2ZSBuYW1pbmcsIE9wZW5TcGVjIGN3ZCBhbmQgbWVzc2FnZS1maXQgaW5saW5lOyBwcmVzZXJ2ZWQgZXhpc3Rpbmcgc3RvcmUgcmVjb25jaWxpYXRpb24gdHJpZ2dlcnMgd2l0aG91dCBuZXcgdGFzay1tb2RlIHByb2JlczsgY2FycmllZCBjb21waWxlZCBhc3NldHMgYW5kIGZsYXQgcm91dGluZyBjb25zdHJhaW50czsgYWRkZWQgYW4gb3Zlci1idWRnZXQgZGlhZ25vc3RpYyBzY2VuYXJpby4ifSx7InJvdW5kIjozLCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik9uZSBhZGRpdGlvbmFsIGF1dGhvciByZXBhaXIgcGFzcyBsaW1pdGVkIHRvIHRoZSBzaXggUmVxdWlyZWQgQ2hhbmdlcyBpbiBDbGF1ZGUgZGVzaWduIHJvdW5kIDMuIENsYXVkZSByZWNoZWNrcyB0aGUgZnVsbCBkZXNpZ24uIE5vIGZ1cnRoZXIgcm91bmQgd2l0aG91dCB0aGUgb3duZXI7IGFwcGx5IHJlcXVpcmVzIHNlcGFyYXRlIGFwcHJvdmFsLiJ9LHsicm91bmQiOjQsInJlcGFpcnMiOiJNaWdyYXRlZCBQUiBzZXR0aW5ncyBhbmQgcm9hZG1hcCBpbnRlcnZpZXcgYXNzZXJ0aW9ucyB0byBvd25pbmcgbW9kZSB2aWV3czsgbW92ZWQgbmV4dCBzZWxlY3Rpb24gdG8gdGhlIHN0YXR1cy9uZXh0IHJlZmVyZW5jZSBhbmQgcmVjb21wdXRlZCBzdGF0dXM7IGNvdW50ZWQgc2FtZS1tb2RlIEZpdCBtZXNzYWdlcyBjb3BpZXMgZm9yIGZpbmlzaCBhbmQgZmVlZGJhY2s7IGNhcnJpZWQgdGhlIHNvbGUgY3Jvc3Mtc2tpbGwgcm91dGUgZXhjZXB0aW9uOyBzcGVjaWZpZWQgcmVmdXNhbCBvZiBhIHBsYWluIGFwcGx5IHJvdXRlIHRoYXQgbG9hZHMgZ3JvdXAgb3IgcmVjb25jaWxlLiJ9LHsicm91bmQiOjQsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT25lIGF1dGhvciByZXBhaXIgcGFzcyBsaW1pdGVkIHRvIHJvdW5kIDQgTTEgYW5kIE0yOiBuYW1lIGFuZCBjb3VudCB0aGUgY29tcGFjdCBQUi1lbnRyeSBZQU1MIHNldHRpbmdzIGV4YW1wbGUsIGFuZCBjYXJyeSB0aGUgRml0IG1lc3NhZ2VzIGFuZCBzdGF0dXMvbmV4dCBpbnZhcmlhbnRzIGludG8gQURSIDAwNTMuIE9uZSBmdWxsIENsYXVkZSByZWNoZWNrOyBubyBmdXJ0aGVyIHJvdW5kIHdpdGhvdXQgdGhlIG93bmVyLiBBcHBseSBpcyBub3QgYXBwcm92ZWQuIn0seyJyb3VuZCI6NSwicmVwYWlycyI6IkFzc2lnbmVkIHRoZSBjb21wYWN0IFBSIFlBTUwgc2V0dGluZ3Mgc2VjdGlvbiB0byB0aGUgYWx3YXlzLXJlYWQgZW50cnksIHJldGFpbmVkIHNldHRpbmdzIG1lYW5pbmcsIG1lYXN1cmVkIGl0IGF0IDEsMzYyIGJ5dGVzIHdpdGhpbiB0aGUgZXhpc3RpbmcgZW50cnkgcmVzZXJ2ZSwgYW5kIG5hbWVkIHRoZSBzZXR0aW5ncy1hc3NlcnRpb24gc291cmNlLiBBZGRlZCB0aGUgRml0IG1lc3NhZ2VzIGFsaWdubWVudCBhbmQgc2hhcmVkIHN0YXR1cy9uZXh0IHNlbGVjdGlvbiBpbnZhcmlhbnRzIGFzIEFEUiAwMDUzIGNhcnJpZWQgY29uc3RyYWludHMuIn1dfQ== -->

## Review progress

- Validated round: 5 (scope round 5)
- Repairs before round 2: "Retained inline both-mode commit rules and reconciliation gates; corrected source citations and store boundaries; allocated measured sections and projected bytes; defined mode accounting, conditional helpers, asset routing and eval migration; added testable failure and exact cap scenarios."
- Repairs before round 3: "Measured each entry scratch layout including complete inline planning and the route table; recomputed nine mode budgets with one requests size and fresh PR login setup; kept archive naming, OpenSpec cwd and message-fit inline; preserved existing store reconciliation triggers without new task-mode probes; carried compiled assets and flat routing constraints; added an over-budget diagnostic scenario."
- Owner round 3: `scoped-pass` — "One additional author repair pass limited to the six Required Changes in Claude design round 3. Claude rechecks the full design. No further round without the owner; apply requires separate approval."
- Repairs before round 4: "Migrated PR settings and roadmap interview assertions to owning mode views; moved next selection to the status/next reference and recomputed status; counted same-mode Fit messages copies for finish and feedback; carried the sole cross-skill route exception; specified refusal of a plain apply route that loads group or reconcile."
- Owner round 4: `scoped-pass` — "One author repair pass limited to round 4 M1 and M2: name and count the compact PR-entry YAML settings example, and carry the Fit messages and status/next invariants into ADR 0053. One full Claude recheck; no further round without the owner. Apply is not approved."
- Repairs before round 5: "Assigned the compact PR YAML settings section to the always-read entry, retained settings meaning, measured it at 1,362 bytes within the existing entry reserve, and named the settings-assertion source. Added the Fit messages alignment and shared status/next selection invariants as ADR 0053 carried constraints."
