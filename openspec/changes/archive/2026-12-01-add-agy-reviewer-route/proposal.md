# Proposal

## Why

`review.order` accepts only `codex`, `claude`, and `omp`, so a session in Claude Code, Codex, or OMP cannot use the Antigravity CLI (`agy`) as a cross-model reviewer, and listing `agy` in `review.order` stops selection (`#265`). This change serves milestone M9 (Adoption and configuration) and advances its reviewer-route exit criterion by adding `agy` as an opt-in reviewer route alongside `codex`, `claude`, and `omp`.

## What Changes

- Accept `agy` in `review.order` (keeping the default order `[codex, claude, omp]` so `agy` is opt-in), in `review.models.agy`, in `review.thinking.agy`, and in `review.routes.agy.args`.
- Update `sw review select --runtime agy` so selecting from Antigravity skips `agy` with reason `current runtime` instead of rejecting `agy` as an unknown route.
- Add the `agy` probe: check `agy` on `PATH`, require `agy --version` >= `1.5.21`, run `agy models` to verify sign-in and non-empty model output, and (when `review.models.agy` is set) verify that the configured model slug is listed.
- Add the `agy` reviewer command builder and runner in `sw review run`: send the prompt as one `stream-json` user event on stdin, pass `--input-format stream-json`, `--output-format stream-json`, `--disable-slash-commands`, `--add-dir <checkout>` (plus store dir when store-backed), `--settings <file>` with `permissions.deny` rules blocking `write_file(*)`, `command(*)`, `read_url(*)`, `execute_url(*)`, `download_url(*)`, and `mcp(*)`, and `--json-schema <file>` for pre-ship reviews.
- Enforce fail-closed output parsing for `agy`: extract `actual_model` from `init.model` (else `unknown`), record the six deny rules in `receipt.disabled` and permission-denied `TOOL_ERROR` counts in `receipt.denied_attempts`, and fail with `status: invalid` if any `step_update` runs a tool outside the read-only local set (`read_file`, `view_file`, `grep_search`, `find_by_name`, `list_dir`, `list_permissions`, `finish`) without a permission denial, or on missing `result`, non-`SUCCESS` status, non-empty `denied_actions`, empty design `response`, missing `structured_output` on pre-ship, or answer over 2 MiB.
- Warn (without failing) when `review.models.agy` names a non-Gemini model, noting that the review may not be cross-model.
- Reject all 28 flags of `agy 1.5.21` in `review.routes.agy.args` before any probe or reviewer runs.
- Record ADR 0048 (`docs/adr/0048-agy-reviewer-route-and-isolation-limits.md`) amending ADR 0007 (adding `agy` to accepted route names while keeping default order `[codex, claude, omp]`) and amending ADR 0035 (documenting the known `agy` isolation limits for hooks, global rules, `GEMINI.md`/`AGENTS.md`, plugins, and non-permissioned tools).
- Update `skills/specwright-review/SKILL.md`, `templates/openspec/specwright.yaml`, `README.md`, `openspec/architecture.md`, and the `review-routes` spec.
- Add fake `agy` support to `evals/fakes/reviewcli.py`, Dart tests under `cli/test/review/`, and `evals/review-routes/` tests (including the "Reviewer tries to write" scenario on `agy`).

## Capabilities

### New Capabilities

### Modified Capabilities
- `review-routes`: Add `agy` as an accepted opt-in reviewer route with version (`>= 1.5.21`) and sign-in/model probing, fixed permission-deny isolation, `stream-json` I/O, fail-closed result validation, non-Gemini model warning, and `--runtime agy` self-skipping.

## Impact

- `cli/lib/src/review/routes.dart`, `cli/lib/src/review/run.dart`: route validation, command construction, probing, event scanning, and receipt output.
- `cli/test/review/routes_test.dart` and `cli/test/review/agy_route_test.dart`: unit and integration tests for the `agy` route.
- `evals/fakes/reviewcli.py`, `evals/review-routes/test_review_run.py`, `evals/review-routes/test_review_settings.py`, `evals/review-routes/test_skill_text.py`, `evals/suites.json`: fake `agy` executable and review-route eval coverage.
- `skills/specwright-review/SKILL.md`, `templates/openspec/specwright.yaml`, `README.md`, `openspec/architecture.md`, `docs/adr/0048-agy-reviewer-route-and-isolation-limits.md`: instructions, defaults, documentation, and ADR.

## Decision Making

DECISION_MAKING: autonomous
- **Source:** user ("decision_making is autonomous for technical choices: decide and record each decision in the change.")

### S1: Roadmap placement in M9

- **Choice:** Ship `add-agy-reviewer-route` (#265) as its own PR-sized change at M9 slot 5, right after `agy-runtime` and ahead of the remaining `reviewer-settings` items (#169, #172, #222).
- **Rejected:** Bundling #265 with #169, #172, and #222 in one `reviewer-settings` PR, because `agy-runtime` is already archived, `reviewer-settings` has not started, and splitting #265 keeps each PR focused without jumping the M9 roadmap order.
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** agent

### S2: Keep default `review.order` as `[codex, claude, omp]` (opt-in `agy`)

- **Choice:** Accept `agy` in `review.order`, while keeping the default `review.order` as `[codex, claude, omp]`.
- **Rejected:** Adding `agy` to the default `review.order`, because `agy` has weaker isolation than `codex`, `claude`, and `omp` (ADR 0048: hooks, global rules, `GEMINI.md`/`AGENTS.md`, plugins, `search_web`, and MCP resource listing cannot be disabled per run) and auto-enabling it would send diffs to Google Antigravity without explicit opt-in.
- **Reversal cost:** low
- **Important:** yes (changes behaviour or settings users see)
- **Chosen by:** agent

## Release Notes

Add the Antigravity CLI (`agy`) as an opt-in isolated reviewer route alongside Codex, Claude Code, and OMP.

### Added
- Support `agy` as an opt-in reviewer route in `review.order`, `review.models.agy`, `review.thinking.agy`, and `review.routes.agy.args`, with version (>= 1.5.21), sign-in, and model probing via `agy models`, read-only `--settings` deny rules, `stream-json` prompt and output handling, and fail-closed validation (`#265`).
- Warn when `review.models.agy` selects a non-Gemini model that the review may not be cross-model (`#265`).

### Changed
- `sw review select --runtime agy` now skips `agy` with reason `current runtime` instead of rejecting `agy` as an unknown route (`#265`).
