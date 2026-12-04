# Review

## Metadata

- **Round:** 10
- **Prior round:** Round 9 returned APPROVE_WITH_CHANGES with one Moderate finding (M1): the stack hand-off citation pointed at `gamedev-design/SKILL.md:29`, which is the wrong line. The owner chose `scoped-pass` under item 318's standing permission for non-Critical doc-only repairs: update that citation and narrow the routing-table range. This round runs the full checklist over the entire current design and rechecks every still-applicable finding from round 9. The implementation still uses `text unreal-*` fences (`packs/unreal/skills/unreal-engine/SKILL.md:29,39,49`) and parses them with `shlex` (`evals/packs/test_shipped_packs.py:12`). That gap is expected until the design passes and is not counted as a finding.
- **Reviewer:** fresh-context subagent (Claude, Opus 5.5)
- **Reviewed:**
  - Artifacts: `openspec/roadmap.md:7-20`; `openspec/changes/unreal-stack-pack/{proposal.md,design.md,specs/domain-packs/spec.md,review.md,tasks.md}`.
  - Schema and template: `schemas/specwright/schema.yaml`; `schemas/specwright/templates/review.md`.
  - Tracked sources (the git status snapshot shows no untracked files, and an ignore-aware search found every cited path):
    - `cli/lib/src/update/packs.dart:540-664,1025-1049`
    - `packs/godot/pack.json`
    - `packs/gamedev/pack.json:55-73`
    - `docs/adr/0023-packs-are-additive-bundles-in-the-release.md`
    - `packs/gamedev/skills/gamedev-design/SKILL.md:10-162`
    - `packs/gamedev/skills/gamedev-design/references/game-architecture.md` (whole file)
    - `packs/gamedev/skills/gamedev-playtest/references/playtest-kinds.md:28-35`
    - `openspec/changes/archive/2026-11-04-gamedev-pack/design.md:160-177`
    - `evals/packs/test_shipped_packs.py:1-60`
    - `evals/update/test_shipped_packs.py:140-164`
    - `packs/unreal/` (searched for fences and the multiplayer reference)
    - `openspec/specs/domain-packs/spec.md` (requirement headers)
  - Applicable installed project skills: none.

## Findings

### Critical (blocking)

None.

### Moderate

None open.

- **Round 9 M1 is fixed.** `design.md:18` now cites `packs/gamedev/skills/gamedev-design/SKILL.md:30`. That line reads "When a stack pack is enabled, its skill owns the engine-side details.", which supports "defers implementation to a stack skill".

### Suggestions

**Verification of the round 10 repairs (both pass):**
- **Hand-off citation (`design.md:18` → `SKILL.md:30`):** it holds, as described under Moderate.
- **Routing-table range (`design.md:18` → `SKILL.md:149-158`):**
  - Line 149 is the table header, and line 158 is the `game-architecture.md` row, which supports "routes architecture questions".
  - The range no longer includes the blank line 148, so round 9's S8 is resolved.
  - The range also covers line 157, the new multiplayer row. That fits D5.

**Every other citation was rechecked this round, and all hold:**
- **Triage:**
  - T1: `packs.dart:1034-1044` derives the skill source as `$download/packs/$pn/skills/$s` (line 1043).
  - T2: `:655-660` shows the existing `packs.json` record.
  - T4: `:547-556` is the shared pack-check and plan pass. ADR 0023:15-23 is the decision on manifests and rules.
  - T5: `:554-560` enumerates the pack directories.
- **Context:**
  - `packs/godot/pack.json:1-20` shows one skill, a design rule, a tasks rule, and root and nested signals.
  - `packs.dart:547-551` is the "one pass for `pack-check` and for `plan`" comment and signature.
  - `evals/packs/test_shipped_packs.py:21-28` holds the `PACK_NAMES` and `SKILLS` inventory, including `unreal`. The closing brace is at :29, which is immaterial.
  - `evals/update/test_shipped_packs.py:147-157` holds `_match` with both readings of `**` and `matches` splitting on `/`. `fnmatchcase` at :153 supports "`*` only sees one segment".
  - ADR 0023:17,23 covers the record and "never enables one without the user's yes".
  - `packs/gamedev/pack.json:65-71` has `*.uproject` at :68 with no nested form.
- **D3:** `archive/2026-11-04-gamedev-pack/design.md:163-174` is D8, the fresh-context implementer limited to public documentation.
- **D5:**
  - `playtest-kinds.md:32` is the multiplayer network-feel procedure.
  - `game-architecture.md:35-43` is the body of the replay and deterministic-simulation section. The file has no multiplayer questions.
  - The Unreal skill names `gamedev-design` and the `networking-and-multiplayer.md` basename with no local path, and says the pack is not required (`packs/unreal/skills/unreal-engine/SKILL.md:75`).

**Carried suggestions (none blocking; all still apply):**
- **S1. Shell-form commands outside the named fences.** D4 and C8 do not restrict launch examples to the three `json unreal-*` fences. A shell-form `-ExecCmds="…"` in an unnamed fence or in prose would pass the eval.
- **S2. What counts as a "recorded check".** On Windows, every Automation launch reaches D4's parser-verification step, because the `-ExecCmds=` value always contains spaces. Say whether a probe launch with scratch values counts as a recorded check.
- **S3. Epic documentation hosts.** State that the skill links only to `dev.epicgames.com`, or refuse other Epic documentation hosts.
- **S4. Case rule for engine identifiers.** D5 does not say how case is matched. The eval matches case-insensitively (`evals/packs/test_shipped_packs.py:45-48`, `re.I`). Record that in D5 so a later change does not narrow it.
- **S5. The `Automation RunTest` token.** During the D3 comparison, confirm the token against the cited Automation page. If it differs, change D4 and the eval's pin together.
- **S6. Stale main-spec text after archive.**
  - `openspec/specs/domain-packs/spec.md:56` and `:71`, with their bodies, still name only the existing packs as having no document and no init questions.
  - `:178` lists signals only for the existing packs.

  The ADDED requirements cover `unreal`. Consider MODIFIED entries or a follow-up.
- **S7. Regenerated tasks.**
  - Task 1.2 says "Implement C1–C7"; C8 now exists.
  - The case list in task 1.3 omits the "Launch boundary" walkthrough that the test map row at `tasks.md:25` names.
  - No task migrates the fences to `json` and replaces the `shlex` parsing.

  Fix these when tasks are regenerated after this verdict.

**Rest of the checklist, no further findings:**
- **Triage:** T1 and T4 apply. T2, T3, T5 and T6 are correctly No. TIER: FULL, with a diagram for each applying trigger.
- **Ownership:** the existing installer is the single writer of the pack record. Association is read-only, and verification outputs are fresh for each run.
- **Failure:** every Failure & Visibility row names who finds out. Engine lookup, documentation lookup and launch fail closed with "ask".
- **Bounds:**
  - The manifest adds two lines under the existing caps.
  - Each run gets a finite limit, or the skill asks.
  - At 10x/100x, a run narrows to a smaller target or filter without silently dropping coverage.
- **Ordering:** a stale report or screenshot is excluded, and a zero-result run leads to checking the filter, not a pass.
- **Decisions:**
  - D1-D5 each have a rejected alternative that differs structurally. None has high reversal cost.
  - The summary table matches S1 and D1-D5 one to one.
  - All decisions are `Chosen by: user`, consistent with `important` mode.
- **Over-engineering:** the ledger correctly leaves out a discovery executable and a fake resolver.
- **Specs:**
  - Every requirement has a happy-path scenario and a failure or edge scenario, and every THEN is assertable.
  - The RENAMED FROM matches `openspec/specs/domain-packs/spec.md:8`, and the MODIFIED headers match `:23` and `:45`.
  - The count of seven skills (1+4+1+1) is correct.
- **Test map:** the `n/a` rows cover only walkthrough judgment, each with a reason. No testable scenario maps to a `[user]` task.
- **Carried constraints:** C1-C8 each have exactly one destination, and each destination requirement exists in the delta spec.
- **Roadmap:** the scope matches `openspec/roadmap.md:12-13,19`. Design-area mapping is left to `pack-design-areas`.

**Out of scope (each can be fixed on its own):**
- `packs/gamedev/pack.json:68` has `*.uproject` with no `**/*.uproject` counterpart. #362 tracks this.
- `packs/gamedev/skills/gamedev-design/references/game-code-checks.md:29` mentions rollback as a reason for fixed time steps. That is a code-check rationale, not a second set of multiplayer questions, so it does not break D5 or C4.

## Verdict

VERDICT: APPROVE

## Required Changes

None.

CHANGES_APPLIED: n/a

## Rebuttals

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6MTAsInNjb3BlX3JvdW5kIjoxMCwiZXh0ZW5kZWQiOnRydWUsImxvZyI6W3sicm91bmQiOjIsInJlcGFpcnMiOiJHcm91bmRlZCBpbnN0YWxsZXIgYW5kIHRlc3QgY2xhaW1zLCBzZXBhcmF0ZWQgZXhlY3V0YWJsZSBjb250cmFjdHMgZnJvbSBzb3VyY2Ugd2Fsa3Rocm91Z2gsIGRlZmluZWQgb25lIG11bHRpcGxheWVyIHJvdXRlIGFuZCBvcmlnaW5hbGl0eSBldmlkZW5jZSwgYW5kIGV4dGVuZGVkIHBhY2sgYW5kIGlzb2xhdGlvbiByZXF1aXJlbWVudHMuIn0seyJyb3VuZCI6MywicmVwYWlycyI6IkRlZmluZWQgYXJndW1lbnQgZmVuY2VzLCB2ZXJzaW9uIHRva2VucyBhbmQgbmVnYXRpdmUgY2FzZXM7IHNwZWNpZmllZCBhbGwgYXNzb2NpYXRpb24gYW5kIGV2aWRlbmNlIHdhbGt0aHJvdWdoIGJyYW5jaGVzOyBzZXBhcmF0ZWQgb2ZmbGluZSByZXBsYXkgYW5kIG11bHRpcGxheWVyOyByZXRhaW5lZCB0aGUgZXhpc3RpbmcgcGFjayBjaGVja3MuIn0seyJyb3VuZCI6MywiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJPd25lciBpdGVtIDMxODogZXhhY3QgYnVpbGQgdGFyZ2V0LCAtUHJvamVjdCBhcmd1bWVudCBhbmQgRXBpYyBkb2N1bWVudGF0aW9uIFVSTCBzY29wZTsgZGlzdGluZ3Vpc2ggZmlsZXN5c3RlbSBwYXRocyBmcm9tIGVuZ2luZSBwYWNrYWdlIHBhdGhzOyBjYXRjaCBiYXJlIFVucmVhbCBvdXRzaWRlIHRoZSBwYWNrOyBuYW1lIHdhbGt0aHJvdWdoIGNhc2VzIGluIHRoZSB0ZXN0IG1hcC4gQ2xhdWRlIHJlLXJldmlld3MgdGhlIGZ1bGwgZGVzaWduIGJlZm9yZSB0aGUgYnVpbGQgZ2F0ZS4ifSx7InJvdW5kIjo0LCJyZXBhaXJzIjoiTWFkZSB0aGUgYnVpbGQgdGFyZ2V0IGFuZCBkZXNjcmlwdG9yIGFyZ3VtZW50IGFuZCBFcGljIFVSTCBzY29wZSBleGFjdCwgZGlzdGluZ3Vpc2hlZCBkaXNrIHBhdGhzIGZyb20gcGFja2FnZSByb290cywgY2F1Z2h0IGJhcmUgZW5naW5lIG5hbWVzLCBhbmQgbmFtZWQgd2Fsa3Rocm91Z2ggY2FzZXMgaW4gdGhlIHRlc3QgbWFwIGRlc2lnbi4ifSx7InJvdW5kIjo0LCJjaG9pY2UiOiJzY29wZWQtcGFzcyIsImRldGFpbCI6Ik93bmVyIGl0ZW0gMzE4OiByZXF1aXJlIHByb2plY3QgZGVzY3JpcHRvcnMgYW5kIGEgbm9uZW1wdHkgQXV0b21hdGlvbiBleHBvcnQgcGF0aDsgY29tcGFyZSBmbGFncyBjYXNlLWluc2Vuc2l0aXZlbHk7IHN0b3Agd2hlbiBtYXRjaGluZyBFcGljIGRvY3MgYXJlIHVuYXZhaWxhYmxlIG9yIHRoZSBwYWdlIHNlcnZlcyBhIGRpZmZlcmVudCByZWxlYXNlLiBDb3ZlciBiYWQgY29tbWFuZCBhbmQgdW5hdmFpbGFibGUgZG9jcyBjYXNlcy4gQ2xhdWRlIHJlLXJldmlld3MgdGhlIGZ1bGwgZGVzaWduIGJlZm9yZSB0aGUgYnVpbGQgZ2F0ZS4ifSx7InJvdW5kIjo1LCJyZXBhaXJzIjoiUmVxdWlyZWQgQXV0b21hdGlvbiBhbmQgcmVuZGVyaW5nIGRlc2NyaXB0b3JzLCBhIHZhbHVlZCBleHBvcnQgcGF0aCBhbmQgY2FzZS1pbnNlbnNpdGl2ZSBmbGFncywgYW5kIGEgc3RvcCB3aXRoIGEgcmVwb3J0ZWQgdmVyc2lvbiB3aGVuIG1hdGNoaW5nIEVwaWMgZG9jcyBhcmUgbWlzc2luZyBvciBtaXNtYXRjaGVkLiJ9LHsicm91bmQiOjYsInJlcGFpcnMiOiJENCBub3cgc3BlY2lmaWVzIGxpdGVyYWwgSlNPTiBhcmd2IHRlbXBsYXRlcyBhbmQgdmVyaWZpZWQgYXJndW1lbnQgaGFuZGxpbmcgYWNyb3NzIHJlcXVpcmVkIHNoZWxsIGJvdW5kYXJpZXMuIn0seyJyb3VuZCI6NiwiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJPd25lciBpdGVtIDMxODogdmVyaWZ5IGhvdyBXaW5kb3dzIHRhcmdldHMgcGFyc2Ugc3BhY2VkIGFyZ3VtZW50cyBldmVuIHdpdGhvdXQgYSBzaGVsbCwgbWFwIHRoZSBsYXVuY2gtYm91bmRhcnkgd2Fsa3Rocm91Z2gsIGFuZCBjYXJyeSB0aGUgbGl0ZXJhbC1hcmd1bWVudCBpbnZhcmlhbnQgaW50byB0aGUgc3BlYy4gVGhlIHRocmVlIGNvbW1hbmRzIGFuZCBmbGFncyByZW1haW4gdW5jaGFuZ2VkLiBDbGF1ZGUgcmUtcmV2aWV3cyB0aGUgZnVsbCByZXZpc2VkIGRlc2lnbi4ifSx7InJvdW5kIjo3LCJyZXBhaXJzIjoiRDQgYW5kIHRoZSBzcGVjIGNvdmVyIFdpbmRvd3MgdGFyZ2V0IGFzIHdlbGwgYXMgc2hlbGwgcGFyc2VycywgYWRkIHRoZSBsYXVuY2ggd2Fsa3Rocm91Z2ggcm93LCBhbmQgY2FycnkgdGhlIGxpdGVyYWwtYXJndW1lbnQgaW52YXJpYW50IGFzIEM4LiJ9LHsicm91bmQiOjcsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgaXRlbSAzMTgsIDIwMjYtMTItMDQ6IHJlamVjdCBhIGxlZ2FjeSBzaGVsbC1mb3JtIGZlbmNlIGV2ZW4gYWxvbmdzaWRlIGEgdmFsaWQgSlNPTiBmZW5jZS4gS2VlcCBhbGwgdGhyZWUgY29tbWFuZHMsIGZsYWdzLCBhbmQgc2NvcGUuIFRoZSBvd25lciBhdXRob3JpemVzIG90aGVyIGluLXNjb3BlIHJldmlldyByZXBhaXJzIHRoYXQgb25seSB0aWdodGVuIHRoZSBhcHByb3ZlZCBsaXRlcmFsLWFyZ3VtZW50IGFuZCBmYWlsLWNsb3NlZCBjb250cmFjdCwgcmVjb3JkZWQgYXQgZWFjaCBjaGVja3BvaW50LiBTY29wZSBvciBkZXNpZ24gY2hhbmdlcywgd2FpdmVycywgYW5kIENyaXRpY2FsIGZpbmRpbmdzIHN0aWxsIHJlcXVpcmUgYSBxdWVzdGlvbi4ifSx7InJvdW5kIjo4LCJyZXBhaXJzIjoiRDQgYW5kIHRoZSBicm9rZW4tZXhhbXBsZXMgc2NlbmFyaW8gcmVqZWN0IGR1cGxpY2F0ZSBhbmQgbm9uLUpTT04gcm91dGUgZmVuY2VzIGV2ZW4gYWxvbmdzaWRlIGEgdmFsaWQgSlNPTiBleGFtcGxlLiJ9LHsicm91bmQiOjgsImNob2ljZSI6InNjb3BlZC1wYXNzIiwiZGV0YWlsIjoiT3duZXIgaXRlbSAzMTgsIDIwMjYtMTItMDQ6IGNvcnJlY3QgdGhlIHR3byBzdGFsZSBjaXRhdGlvbnMgYW5kIHJ1biBhbm90aGVyIGZ1bGwgQ2xhdWRlIHJldmlldy4gU3RhbmRpbmcgcGVybWlzc2lvbiBhbHNvIGNvdmVycyBub24tQ3JpdGljYWwgZG9jLW9ubHkgcmVwYWlycyB3aXRoIG5vIHNjb3BlIG9yIGJlaGF2aW9yIGNoYW5nZTsgYXNrIGZvciBhbnkgcmVhbCBzY29wZS9kZXNpZ24gY2hhbmdlLCB3YWl2ZXIsIG9yIENyaXRpY2FsIGZpbmRpbmcuIn0seyJyb3VuZCI6OSwicmVwYWlycyI6IlJlZnJlc2ggdGhlIG1hdGNoZXIgY2l0YXRpb24gYW5kIHRoZSBoaXN0b3JpY2FsIGFjY291bnQgb2YgbXVsdGlwbGF5ZXIgZ3VpZGFuY2UgaW4gdGhlIGFyY2hpdGVjdHVyZSByZWZlcmVuY2U7IG5vIG90aGVyIGRlc2lnbiBvciBzY29wZSBjaGFuZ2UuIn0seyJyb3VuZCI6OSwiY2hvaWNlIjoic2NvcGVkLXBhc3MiLCJkZXRhaWwiOiJPd25lciBpdGVtIDMxOCwgMjAyNi0xMi0wNCwgc3RhbmRpbmcgcGVybWlzc2lvbiBmb3Igbm9uLUNyaXRpY2FsIGRvYy1vbmx5IHJlcGFpcnM6IHVwZGF0ZSB0aGUgc3RhY2sgaGFuZC1vZmYgY2l0YXRpb24gYW5kIGNsYXJpZnkgdGhlIHJvdXRpbmcgc291cmNlIHJhbmdlLiBObyBzY29wZSBvciBiZWhhdmlvciBjaGFuZ2VzLiJ9LHsicm91bmQiOjEwLCJyZXBhaXJzIjoiQ29ycmVjdCB0aGUgZ2FtZWRldi1kZXNpZ24gc3RhY2sgaGFuZC1vZmYgbGluZSBjaXRhdGlvbiBhbmQgdGhlIHJvdXRpbmctdGFibGUgcmFuZ2UuIn1dfQ== -->

## Review progress

- Validated round: 10 (scope round 10)
- Repairs before round 2: "Grounded installer and test claims, separated executable contracts from source walkthrough, defined one multiplayer route and originality evidence, and extended pack and isolation requirements."
- Repairs before round 3: "Defined argument fences, version tokens and negative cases; specified all association and evidence walkthrough branches; separated offline replay and multiplayer; retained the existing pack checks."
- Owner round 3: `scoped-pass` — "Owner item 318: exact build target, -Project argument and Epic documentation URL scope; distinguish filesystem paths from engine package paths; catch bare Unreal outside the pack; name walkthrough cases in the test map. Claude re-reviews the full design before the build gate."
- Repairs before round 4: "Made the build target and descriptor argument and Epic URL scope exact, distinguished disk paths from package roots, caught bare engine names, and named walkthrough cases in the test map design."
- Owner round 4: `scoped-pass` — "Owner item 318: require project descriptors and a nonempty Automation export path; compare flags case-insensitively; stop when matching Epic docs are unavailable or the page serves a different release. Cover bad command and unavailable docs cases. Claude re-reviews the full design before the build gate."
- Repairs before round 5: "Required Automation and rendering descriptors, a valued export path and case-insensitive flags, and a stop with a reported version when matching Epic docs are missing or mismatched."
- Repairs before round 6: "D4 now specifies literal JSON argv templates and verified argument handling across required shell boundaries."
- Owner round 6: `scoped-pass` — "Owner item 318: verify how Windows targets parse spaced arguments even without a shell, map the launch-boundary walkthrough, and carry the literal-argument invariant into the spec. The three commands and flags remain unchanged. Claude re-reviews the full revised design."
- Repairs before round 7: "D4 and the spec cover Windows target as well as shell parsers, add the launch walkthrough row, and carry the literal-argument invariant as C8."
- Owner round 7: `scoped-pass` — "Owner item 318, 2026-12-04: reject a legacy shell-form fence even alongside a valid JSON fence. Keep all three commands, flags, and scope. The owner authorizes other in-scope review repairs that only tighten the approved literal-argument and fail-closed contract, recorded at each checkpoint. Scope or design changes, waivers, and Critical findings still require a question."
- Repairs before round 8: "D4 and the broken-examples scenario reject duplicate and non-JSON route fences even alongside a valid JSON example."
- Owner round 8: `scoped-pass` — "Owner item 318, 2026-12-04: correct the two stale citations and run another full Claude review. Standing permission also covers non-Critical doc-only repairs with no scope or behavior change; ask for any real scope/design change, waiver, or Critical finding."
- Repairs before round 9: "Refresh the matcher citation and the historical account of multiplayer guidance in the architecture reference; no other design or scope change."
- Owner round 9: `scoped-pass` — "Owner item 318, 2026-12-04, standing permission for non-Critical doc-only repairs: update the stack hand-off citation and clarify the routing source range. No scope or behavior changes."
- Repairs before round 10: "Correct the gamedev-design stack hand-off line citation and the routing-table range."
