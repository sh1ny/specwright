# Review

## Metadata

- **Round:** 2 (Required Changes confirmation)
- **Prior round:** Round 2 returned APPROVE_WITH_CHANGES with four Required Changes, for M-1 to M-4: absolute-path argv containment, design-only security refusals, the Codex top-level key allowlist and pre-ship round numbering.
- **Reviewer:** cross-model CLI (claude, Claude Opus 5.5)
- **Reviewed:** `openspec/changes/reviewer-settings/{review.md,design.md,specs/review-routes/spec.md,specs/preship-review/spec.md}` and `schemas/specwright/templates/review.md`. No tracked sources were needed to check the edits.

## Findings

This round only confirms the Required Changes. It raises no new full-design findings.

### Critical (blocking)

None.

### Moderate

- **M-1 resolved (Required Change 1).**
  - The body of "Trusted reviewer inputs are outside review workspaces" now refuses "absolute argv paths (whole tokens or after the first `=`)" in the code or supplied `--store` workspace (`specs/review-routes/spec.md:28`).
  - The scenario "Registered interpreter script lives inside a reviewed repository" covers both forms, direct and through a symlink. It names `review.routes.<name>.command` and refuses before probing or starting a reviewer (`specs/review-routes/spec.md:34-36`).
  - C5 now reads "custom executable or its absolute-path arguments" (`design.md:78`). D1 "Path checks" (`design.md:29`) and Risks (`design.md:162`) say absolute-path arguments are checked, and that other dependencies remain the operator's responsibility.
- **M-2 resolved (Required Change 2).**
  - Windows network-path and `.bat`/`.cmd` executables are refused with `bad_settings`, in the requirement body (`specs/review-routes/spec.md:7`) and in the WHEN of "Invalid or untrusted registration" (`specs/review-routes/spec.md:19`).
  - The `base_url` userinfo, query-string and fragment refusals and the 64 KiB per-file Codex limit are in the WHEN of "Unusable opt-in configuration". Its THEN stops before Codex starts, without printing the configuration (`specs/review-routes/spec.md:76-77`). The request allowed scenario-level expression because of the 500-character requirement cap.
- **M-3 resolved (Required Change 3).**
  - The Codex opt-in body imports only `model`, `model_provider` and `model_reasoning_effort`, plus the allowed provider fields. When there is no provider table, it forwards only the provider id (`specs/review-routes/spec.md:65`).
  - "Configured provider with automation settings" adds `openai_base_url` and `model_reasoning_summary` to the WHEN. The THEN says neither is forwarded (`specs/review-routes/spec.md:68-69`).
  - D3 matches (`design.md:44`).
- **M-4 resolved (Required Change 4).**
  - "Repeated blocking reviews escalate" requires one `Preship-Round: <n+1>` on every fix or amendment commit in a round, in either repo, with `n` read once before the first commit (`specs/preship-review/spec.md:43`).
  - The scenario "Code and spec commits in the same round" was added (`specs/preship-review/spec.md:61-63`).
  - D4 carries the same rule (`design.md:52`).

### Suggestions

- **S-1 addressed.** The containment requirement applies to `select` and `run` with a supplied `--store` (`specs/review-routes/spec.md:28`). D1 says workflows pass `--store` to both (`design.md:29`).
- **S-2 applied.** Paths are checked by their named and resolved forms, including symlinks and junctions, and letter case is ignored on Windows (`specs/review-routes/spec.md:28`, `design.md:29`).
- **S-3 applied.** The receipt shows the effective requested model, not the config (`specs/review-routes/spec.md:65`, `design.md:44`).
- **S-4 applied.** Risks notes that custom commands inherit the agent's environment, including `NODE_OPTIONS` and `PYTHONPATH` (`design.md:162`).

## Verdict

VERDICT: APPROVE_WITH_CHANGES

## Required Changes

1. **Executable and interpreter scripts (fixes M-1).** In `specs/review-routes/spec.md`, the containment requirement must cover registered argv tokens that are absolute paths, whole or after the first `=`. Add the scenario "Registered interpreter script lives inside a reviewed repository". Extend C5, D1 "Path checks" and Risks in `design.md` to match. **Applied.**
2. **Design-only security rules (fixes M-2).** In `specs/review-routes/spec.md`, refuse Windows network-path and `.bat`/`.cmd` executables with `bad_settings`, in the requirement and in "Invalid or untrusted registration". Refuse `base_url` userinfo, query strings and fragments, and Codex config or profile files over 64 KiB, before Codex starts. **Applied**, partly through scenarios.
3. **Codex top-level keys (fixes M-3).** Import only `model`, `model_provider` and `model_reasoning_effort`. Forward only the id when the provider has no table. Add `openai_base_url` and `model_reasoning_summary` to "Configured provider with automation settings", with the THEN saying neither is forwarded. **Applied.**
4. **Round numbering (fixes M-4).** In `specs/preship-review/spec.md` and D4 of `design.md`, every commit in one round carries the same `Preship-Round: <n+1>`, with `n` read once. Add the scenario for a code fix and an amendment in the same round. **Applied.**

CHANGES_APPLIED: yes

## Rebuttals

- M-1: fixed (`specs/review-routes/spec.md:28`, `:34-36`; `design.md:29`, `:78`, `:162`).
- M-2: fixed (`specs/review-routes/spec.md:7`, `:19`, `:76-77`).
- M-3: fixed (`specs/review-routes/spec.md:65`, `:68-69`; `design.md:44`).
- M-4: fixed (`specs/preship-review/spec.md:43`, `:61-63`; `design.md:52`).

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Mywic2NvcGVfcm91bmQiOjMsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkRlbnkgdHJ1c3RlZCBmaWxlcyBhbmQgY29tbWFuZHMgaW4gcmV2aWV3ZWQgd29ya3NwYWNlcywgc3BlY2lmeSBzdHJpY3Qgb3BlcmF0b3IgWUFNTCBhbmQgQ29kZXggYWxsb3dsaXN0cywgYW5kIHBpbiB0aGUgY3VzdG9tIGlucHV0IGFuZCByb3VuZC1saW1pdCBpbnRlcmZhY2VzLiJ9LHsicm91bmQiOjMsInJlcGFpcnMiOiJSZWplY3QgYWJzb2x1dGUgY3VzdG9tIGFyZ3YgcGF0aHMgaW4gcmV2aWV3IHdvcmtzcGFjZXMsIHNwZWNpZnkgQ29kZXggaW1wb3J0IGFuZCBwYXRoIGJvdW5kcywgYW5kIGFzc2lnbiBvbmUgdHJhaWxlciBudW1iZXIgdG8gZXZlcnkgY29tbWl0IGluIGEgZml4IHJvdW5kLiJ9XX0= -->

## Review progress

- Validated round: 3 (scope round 3)
- Repairs before round 2: "Deny trusted files and commands in reviewed workspaces, specify strict operator YAML and Codex allowlists, and pin the custom input and round-limit interfaces."
- Repairs before round 3: "Reject absolute custom argv paths in review workspaces, specify Codex import and path bounds, and assign one trailer number to every commit in a fix round."
