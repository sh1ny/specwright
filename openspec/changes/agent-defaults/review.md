# Design review confirmation: `agent-defaults`, round 2

## Metadata

- **Change:** `openspec/changes/agent-defaults/`
- **Branch:** `feat/agent-defaults`, base `78d02f8c` (main). The change directory is untracked.
- **Review type:** Confirmation of the four Required Changes from published round 2 (`review.md:65-83`)
- **Artifacts read:** `proposal.md`, `design.md` (D3, D4, A1), `specs/install-update/spec.md`
- **Baselines checked:** `README.md:753-797,861-873,971-977`, `templates/openspec/specwright.yaml:26-33,44-71,170-183`, `schemas/specwright/schema.yaml:271-283,404-409,655-656`, `schemas/specwright/templates/design.md:11`, `skills/specwright-roadmap/SKILL.md:65`, `skills/specwright-roadmap/references/architecture.md:11,23`, `CONTRIBUTING.md:97-99`, `openspec/specwright.yaml:31-33`
- **Installed project skills that apply:** none
- **Files written / code executed:** none

## Findings

### RC1: D4 target list (`design.md:51-55`). Satisfied.

D4 now lists the baseline ranges as targets. I checked each one against the source:

- `CONTRIBUTING.md:99` still says "try OMP, Codex, then Claude". The checked-in setting is `order: [claude, omp]` (`openspec/specwright.yaml:33`). Pointing to `review.order` fixes this mismatch.
- `README.md:755,761-763,866-869` covers more than the requested `755,762,869`, and each extra line is a real target:
  - `:755` is `"@codex review"`.
  - `:761` is the `order` default.
  - `:762-763` are the `models` and `thinking` values.
  - `:866` has the `Reviewed commit` report comment.
  - `:869` is the `sha_pattern`.
- `templates/openspec/specwright.yaml:49,59-68,175-180` adds line 49 (`order: [codex, claude, omp]`), which needs the default label. The `models` and `thinking` block is at 59-68, and `sha-bot`'s `Reviewed commit` pattern is at 175-180.
- `schemas/specwright/schema.yaml:273-280,407-408` covers T1, T3 and T4 and the typed-contract idiom. D4 also requires T3 to match at `README.md:975` and `schemas/specwright/templates/design.md:11`. Both currently say "workers/isolates", the same as the schema.
- The isolate references that stay unchanged are listed: `schema.yaml:656`, `SKILL.md:65` and `architecture.md:11,23`. I confirmed that each lists isolates alongside other boundaries (platform, IPC, storage, processes, workers, formats).

### RC2: Proposal scope (`proposal.md:17`). Satisfied.

The incorrect "generic term" sentence has been removed. The line now cites the trigger and idiom ranges in the schema. It also says the review order in `CONTRIBUTING.md:99` no longer matches `openspec/specwright.yaml:33`, which is correct. The wording is not word-for-word what round 2 requested, but it says the same thing. `proposal.md:11` adds the reason ("without assuming a Dart project").

### RC3: Reviewer-configuration scenario (`specs/install-update/spec.md:39-41`). Satisfied.

The THEN now requires two exact placeholder strings: `@tagged-bot review` for the request and `Commit checked: ([0-9a-f]{7,40})` for the report pattern. The pattern has one capture group of 7-40 hex characters. Model and thinking values must be placeholders or labeled as route-specific selector syntax.

This is stricter than the round-2 wording, because a test can check for the literal strings. It also excludes `@codex review` and `Reviewed commit:` from the request and pattern values.

One non-blocking gap: the README has two request sites. `:755` is `github.review_request` and `:793` is `pr.reviewers`; line 793 already uses `@tagged-bot`. The THEN says "the example request" (singular) and does not ban `Reviewed commit:` from comment text such as `README.md:866`. D4 already targets both lines, so an implementer following D4 will fix them. The scenario test may simply not catch a missed comment.

### RC4: Stack-neutral requirement and scenario (`spec.md:37,47-49`). Satisfied.

- The requirement now says generic design instructions SHALL describe processes, threads and workers rather than one runtime's term alone. This means the same as the requested SHALL NOT.
- The new scenario "Design triggers are stack-neutral" covers:
  - T1, T3 and T4 and the typed-contract idiom in the schema
  - the T3 rows in the README and the design template
  - isolates appearing only alongside processes, threads or workers
  - README and template T3 wording matching the schema

### Other: A1 (`design.md:74`). Not part of the four Required Changes.

A1 tells the implementer to verify that the parent can stop a worker "using the installed tool's close or interrupt operation" and confirm the worker stopped. It names both operations and checks whichever the installed tool provides. It does not label close as the legacy operation and interrupt as the current one. That is acceptable for an assumption that must be checked before implementation. If the author wants the version difference on record, one clause would do it. This does not block approval.

D3 (`design.md:43`) is consistent with the install-update delta: `.toml` kind, trust explanation, `$CODEX_HOME`, malformed-role refusal and the retirement of the exact old OMP full pin. I found no issues.

## Verdict

All four round-2 Required Changes have been applied, and every cited baseline line matches the current tracked source. The remaining notes are not blocking: the singular "the example request" in the RC3 scenario, and A1 not labeling close vs interrupt.

VERDICT: APPROVE_WITH_CHANGES

## Required Changes

None outstanding. All four round-2 requirements (D4 targets, proposal scope, reviewer-configuration THEN, stack-neutral requirement and scenario) are in place.

CHANGES_APPLIED: yes

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Mywic2NvcGVfcm91bmQiOjMsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6Ik5hbWUgdGhlIHJlbWFpbmluZyBwb3J0YWJsZS1leGFtcGxlIGVkaXRzLCB2ZXJpZnkgbmF0aXZlIGNvbXBsZXRpb24gY29udHJvbHMsIHVzZSBDT0RFWF9IT01FLCBzcGVjaWZ5IG1hbGZvcm1lZCByb2xlcyBhbmQgT01QIG1pZ3JhdGlvbiByZXBvcnRpbmcsIGFuZCBjb3ZlciBDb2RleCB0d2luIGRyaWZ0LiJ9LHsicm91bmQiOjMsInJlcGFpcnMiOiJOYW1lIGV4YWN0IG5ldXRyYWwtZXhhbXBsZSByYW5nZXMsIHNlcGFyYXRlIHByaW9yIGNvdmVyYWdlIGZyb20gcmVtYWluaW5nIGZpeGVzLCBzcGVjaWZ5IHRoZSBwbGFjZWhvbGRlciB2YWx1ZXMgYW5kIGNvdmVyIG1hdGNoaW5nIHN0YWNrLW5ldXRyYWwgZGVzaWduIHRleHQuIn1dfQ== -->

## Review progress

- Validated round: 3 (scope round 3)
- Repairs before round 2: "Name the remaining portable-example edits, verify native completion controls, use CODEX_HOME, specify malformed roles and OMP migration reporting, and cover Codex twin drift."
- Repairs before round 3: "Name exact neutral-example ranges, separate prior coverage from remaining fixes, specify the placeholder values and cover matching stack-neutral design text."
