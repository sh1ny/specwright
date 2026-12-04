# Review

## Metadata

- **Round:** 5
- **Prior round:** Round 4 returned APPROVE_WITH_CHANGES with 2 Moderate findings and 6 Suggestions. M1 covered the project descriptor, the `-ReportExportPath` value and case-insensitive flags. M2 covered missing or mismatched Epic documentation. The owner chose a scoped pass. This round finds both repaired:
  - **M1 is fixed** by the second bullet of D4. The spec scenarios "Command examples select the appropriate execution path" and "Broken examples are refused by the pack eval" were updated to match.
  - **M2 is fixed** by D1, D4's walkthrough list ("a missing Epic docs page and a page for a different version"), the new Failure & Visibility row "Documentation lookup", and the new AND clause in "Version and build associations".
  - **Round-4 S1 to S6 are still open.** They are carried below as S1 to S5, with S3 and S5 merged into one.
  - **Scope:** the full checklist on the entire revised design, as the owner checkpoint requires.
- **Reviewer:** fresh-context subagent (Claude, Opus 5.5)
- **Reviewed:**
  - Artifacts: `openspec/roadmap.md:7-20`; `openspec/changes/unreal-stack-pack/{proposal.md,design.md,specs/domain-packs/spec.md,review.md}`; `openspec/specs/domain-packs/spec.md`.
  - Schema and template: `schemas/specwright/schema.yaml`; `schemas/specwright/templates/review.md`.
  - Pack files: `packs/godot/pack.json`; `packs/gamedev/pack.json`; `packs/gamedev/skills/gamedev-design/SKILL.md`; `packs/gamedev/skills/gamedev-design/references/game-architecture.md`; `packs/gamedev/skills/gamedev-playtest/references/playtest-kinds.md:25-39`; `packs/README.md`, searched for signals and stack packs.
  - Code, evals and ADRs: `cli/lib/src/update/packs.dart:540-664,1025-1054`; `evals/packs/test_shipped_packs.py`; `evals/update/test_shipped_packs.py:100-188`; `docs/adr/0023-packs-are-additive-bundles-in-the-release.md`; `docs/adr/0024-tasks-the-user-checks-are-marked-and-only-the-user-ticks-them.md`, searched for evidence.
  - A search of `packs/` for Unreal identifiers. The only hit is `packs/gamedev/pack.json:68`, which is signal metadata.
  - Applicable installed project skills: none.

## Findings

### Critical (blocking)

None.

### Moderate

None.

Checklist notes, where nothing was found:
- **Claims.** Every cited range supports its claim:
  - `packs.dart:547-551` shows that pack-check and plan share one pass; `:554-560` enumerates the pack directories; `:1043` derives the skill source from the pack and skill names; `:655-660` describes the record.
  - `evals/update/test_shipped_packs.py:135-149` is a segment matcher with two readings, so `*.uproject` cannot match `Game/X.uproject`, and `fnmatchcase` rejects `.uproject.bak`.
  - ADR 0023:17,23 covers record ownership and the rule that a signal does not enable a pack.
  - `game-architecture.md:9-19` holds the multiplayer questions; `playtest-kinds.md:32` holds network feel; `gamedev-design/SKILL.md:29,148-159` holds the stack hand-off and the routing table; `packs/gamedev/pack.json:65-71` lists the signals.
  - Assumptions reads `None`, and nothing in the design needed one.
- **Ownership, failure, bounds, ordering.** No new writer of state. Detection is read-only. Every launched process has a finite deadline or asks first. Old reports and screenshots are excluded by "Flow & State Gaps". The new documentation failure path stops and reports.
- **Decisions.** Each rejected alternative differs in structure. No high-reversal decision rests on weak evidence. All D-entries are `Chosen by: user`, and the summary table matches the entries.
- **Specs.** Every ADDED requirement description is under 500 characters. Every THEN can be asserted. Every requirement has a failure or edge scenario:
  - no MCP server configured;
  - `.uproject.bak`;
  - unresolved association or missing documentation;
  - broken templates and incomplete results;
  - the topic split;
  - planted path and identifier leaks.
- **Test boundaries.** Test inputs are scratch copies of the shipped `packs/`, fixtures and the real installer and `openspec instructions`. No test depends on the clock. No fake resolver or test-only mirror is used (C7). The machine contracts (fences, argv positions, URL query, manifest keywords) are checked without pinning the guidance prose.
- **Roadmap fit.** Every agent criterion for change 1 (`roadmap.md:12-13`) maps to an eval or to a recorded walkthrough. The scope leaves out the CLI and installer, design-area mapping, core skill loading and a real-project run.

### Suggestions

**S1. (Carried from round 4, S1.) Say who owns lockstep.** `game-architecture.md:45-55` keeps rollback and lockstep in one section, and its signal list includes "lockstep strategy". D5 and C4 move rollback to the multiplayer reference and leave offline replay and deterministic simulation in architecture. Neither says where lockstep goes. Lockstep is a choice of network model, like rollback. If it stays in architecture, network-model questions have two owners, which is the outcome D5 rejects. Name lockstep with rollback in D5, in C4 and in the topic-split walkthrough case.

**S2. (Carried from round 4, S2.) Epic documentation links on other hosts are never checked.** The URL check covers only host `dev.epicgames.com` with paths under `/documentation/`. A link to another Epic documentation host would skip the check, even if it hardcodes a version in its path. Either refuse Epic documentation links on any other host, or state in D4 that the skill links only to the checked host.

**S3. (Carried from round 4, S3.) State the case rule for the bare engine name, and catch the lowercase pack and skill names.** D5 lists "the whole word `Unreal`" but does not say whether the match is case-sensitive.
- If it is case-sensitive, `unreal-engine` or the `unreal` pack name could appear in `gamedev` files, including the new multiplayer reference, and pass.
- The Godot check would catch the same leak, because it matches case-insensitively (`evals/packs/test_shipped_packs.py:212`).

Add `unreal-engine` to the D5 identifier list and state the case rule.

**S4. (Carried from round 4, S4.) Confirm the spelling of `Automation RunTest` during the D3 source comparison.** The eval pins the token. If the cited Automation page documents `RunTests`, update the template and the pinned token together. Otherwise the eval would enforce an example the page does not show.

**S5. (Carried from round 4, S5, extended.) Add `unreal` to the static manifest check, and update the stale main-spec text.**
- `check_questions` loops only over `("godot", "ui-prototyping")` (`evals/packs/test_shipped_packs.py:318`). Adding `unreal` gives a static failure case for "declare no prerequisite, project document or init question" in the new requirement "The unreal pack installs and supplies rules independently". Today only the install scenario covers that requirement.
- Two main-spec requirements still name only the old packs: "gamedev creates the GDD and no other document" and "Only gamedev asks init questions" (`openspec/specs/domain-packs/spec.md:57,72`). Nothing goes unenforced, but a reader of the archived spec sees an incomplete list.

**S6. (Carried from round 4, S6.) Give a reason on each walkthrough `n/a` row.** D4 maps the walkthrough cases to `n/a` rows named for their evidence sections. The schema accepts an `n/a` row only with a reason (`schema.yaml:661-663`). Give each row the owner's D4 decision (`Chosen by: user`, recorded source walkthrough, not a live engine run) as its reason, so the tasks step does not treat the rows as prose sign-off.

**Out of scope:** `packs/gamedev/pack.json:68` lists `*.uproject` with no nested form. #362 already tracks this. It can be fixed on its own and is not a required change here.

## Verdict

VERDICT: APPROVE

## Required Changes

None.

CHANGES_APPLIED: n/a

## Rebuttals

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6NSwic2NvcGVfcm91bmQiOjUsImV4dGVuZGVkIjp0cnVlLCJsb2ciOlt7InJvdW5kIjoyLCJyZXBhaXJzIjoiR3JvdW5kZWQgaW5zdGFsbGVyIGFuZCB0ZXN0IGNsYWltcywgc2VwYXJhdGVkIGV4ZWN1dGFibGUgY29udHJhY3RzIGZyb20gc291cmNlIHdhbGt0aHJvdWdoLCBkZWZpbmVkIG9uZSBtdWx0aXBsYXllciByb3V0ZSBhbmQgb3JpZ2luYWxpdHkgZXZpZGVuY2UsIGFuZCBleHRlbmRlZCBwYWNrIGFuZCBpc29sYXRpb24gcmVxdWlyZW1lbnRzLiJ9LHsicm91bmQiOjMsInJlcGFpcnMiOiJEZWZpbmVkIGFyZ3VtZW50IGZlbmNlcywgdmVyc2lvbiB0b2tlbnMgYW5kIG5lZ2F0aXZlIGNhc2VzOyBzcGVjaWZpZWQgYWxsIGFzc29jaWF0aW9uIGFuZCBldmlkZW5jZSB3YWxrdGhyb3VnaCBicmFuY2hlczsgc2VwYXJhdGVkIG9mZmxpbmUgcmVwbGF5IGFuZCBtdWx0aXBsYXllcjsgcmV0YWluZWQgdGhlIGV4aXN0aW5nIHBhY2sgY2hlY2tzLiJ9LHsicm91bmQiOjMsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgaXRlbSAzMTg6IGV4YWN0IGJ1aWxkIHRhcmdldCwgLVByb2plY3QgYXJndW1lbnQgYW5kIEVwaWMgZG9jdW1lbnRhdGlvbiBVUkwgc2NvcGU7IGRpc3Rpbmd1aXNoIGZpbGVzeXN0ZW0gcGF0aHMgZnJvbSBlbmdpbmUgcGFja2FnZSBwYXRoczsgY2F0Y2ggYmFyZSBVbnJlYWwgb3V0c2lkZSB0aGUgcGFjazsgbmFtZSB3YWxrdGhyb3VnaCBjYXNlcyBpbiB0aGUgdGVzdCBtYXAuIENsYXVkZSByZS1yZXZpZXdzIHRoZSBmdWxsIGRlc2lnbiBiZWZvcmUgdGhlIGJ1aWxkIGdhdGUuIn0seyJyb3VuZCI6NCwicmVwYWlycyI6Ik1hZGUgdGhlIGJ1aWxkIHRhcmdldCBhbmQgZGVzY3JpcHRvciBhcmd1bWVudCBhbmQgRXBpYyBVUkwgc2NvcGUgZXhhY3QsIGRpc3Rpbmd1aXNoZWQgZGlzayBwYXRocyBmcm9tIHBhY2thZ2Ugcm9vdHMsIGNhdWdodCBiYXJlIGVuZ2luZSBuYW1lcywgYW5kIG5hbWVkIHdhbGt0aHJvdWdoIGNhc2VzIGluIHRoZSB0ZXN0IG1hcCBkZXNpZ24uIn0seyJyb3VuZCI6NCwiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJPd25lciBpdGVtIDMxODogcmVxdWlyZSBwcm9qZWN0IGRlc2NyaXB0b3JzIGFuZCBhIG5vbmVtcHR5IEF1dG9tYXRpb24gZXhwb3J0IHBhdGg7IGNvbXBhcmUgZmxhZ3MgY2FzZS1pbnNlbnNpdGl2ZWx5OyBzdG9wIHdoZW4gbWF0Y2hpbmcgRXBpYyBkb2NzIGFyZSB1bmF2YWlsYWJsZSBvciB0aGUgcGFnZSBzZXJ2ZXMgYSBkaWZmZXJlbnQgcmVsZWFzZS4gQ292ZXIgYmFkIGNvbW1hbmQgYW5kIHVuYXZhaWxhYmxlIGRvY3MgY2FzZXMuIENsYXVkZSByZS1yZXZpZXdzIHRoZSBmdWxsIGRlc2lnbiBiZWZvcmUgdGhlIGJ1aWxkIGdhdGUuIn0seyJyb3VuZCI6NSwicmVwYWlycyI6IlJlcXVpcmVkIEF1dG9tYXRpb24gYW5kIHJlbmRlcmluZyBkZXNjcmlwdG9ycywgYSB2YWx1ZWQgZXhwb3J0IHBhdGggYW5kIGNhc2UtaW5zZW5zaXRpdmUgZmxhZ3MsIGFuZCBhIHN0b3Agd2l0aCBhIHJlcG9ydGVkIHZlcnNpb24gd2hlbiBtYXRjaGluZyBFcGljIGRvY3MgYXJlIG1pc3Npbmcgb3IgbWlzbWF0Y2hlZC4ifV19 -->

## Review progress

- Validated round: 5 (scope round 5)
- Repairs before round 2: "Grounded installer and test claims, separated executable contracts from source walkthrough, defined one multiplayer route and originality evidence, and extended pack and isolation requirements."
- Repairs before round 3: "Defined argument fences, version tokens and negative cases; specified all association and evidence walkthrough branches; separated offline replay and multiplayer; retained the existing pack checks."
- Owner round 3: `scoped-pass` — "Owner item 318: exact build target, -Project argument and Epic documentation URL scope; distinguish filesystem paths from engine package paths; catch bare Unreal outside the pack; name walkthrough cases in the test map. Claude re-reviews the full design before the build gate."
- Repairs before round 4: "Made the build target and descriptor argument and Epic URL scope exact, distinguished disk paths from package roots, caught bare engine names, and named walkthrough cases in the test map design."
- Owner round 4: `scoped-pass` — "Owner item 318: require project descriptors and a nonempty Automation export path; compare flags case-insensitively; stop when matching Epic docs are unavailable or the page serves a different release. Cover bad command and unavailable docs cases. Claude re-reviews the full design before the build gate."
- Repairs before round 5: "Required Automation and rendering descriptors, a valued export path and case-insensitive flags, and a stop with a reported version when matching Epic docs are missing or mismatched."
