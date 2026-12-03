# Proposal

## Why

This change completes the agent-defaults exit criterion for M9. Full OMP implementation defaults to the cheap model, and Codex apply can mistake another harness's agent file for a delegate it can use. Specwright should delegate within the harness the user chose and ship examples that work without the maintainer's setup.

## What changes

- Use OMP's `@default` role for the full implementer. Keep the light implementer on its existing cheap role (#170).
- Install native Codex full and light implementers. Apply delegates only to a named native subagent; without a full implementer it works inline. Use the same native-only rule for reviewer subagent fallback, without adding a Codex reviewer or changing CLI review routes (#208).
- Use placeholder reviewer requests, markers and model IDs in the README and settings template. Describe design concurrency and process boundaries without assuming a Dart project, and describe reviewer order as a setting in the contributor guide (#173).

## Already covered on main

- #201: `2026-12-01-verify-before-writing-adrs` changed `schemas/specwright/schema.yaml:679-680` to put ADR-writing tasks after the verification they need and before tasks that depend on the ADR. Its regression eval is recorded in the archive. No duplicate fix.
- #208: `agy-runtime` added Antigravity's agents and native availability, inline and failure rules. Keep those rules and leave the `agy` CLI route alone. Codex lacks native definitions on the base, and the general apply rule still treats availability as undefined.
- #173: The old `as.sh` examples are gone; `cli/lib/src/fence/fence.dart:42` already uses `<login>`. The remaining targets are design triggers and idioms (`schemas/specwright/schema.yaml:273-280,407-408`), the review order described in `CONTRIBUTING.md:99` (which no longer matches `openspec/specwright.yaml:33`), and the settings examples listed in design D4. Keep public links to Specwright and label real product defaults.

## Capabilities

### New capabilities

None.

### Modified capabilities

- `agent-delegation`: native-only apply delegation and reviewer fallback; load named skills in Codex.
- `cost-tiers`: distinct OMP and Codex implementer defaults and override behavior.
- `install-update`: Codex agent targets in the prompt and update lifecycle.

## Impact

Changes the apply schema, agent definitions, installer agent-file handling, and user-facing instructions. No new settings, review route, `agy` behavior, or release operation.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Scope of Codex agents

- **Choice:** Ship the full/light Codex implementer pair and require native reviewer fallback where an appropriate reviewer already exists.
- **Rejected:** Ship a Codex reviewer too. Codex apply is the gap in the milestone; the existing cross-model review option covers Codex without adding another reviewer with inherited write permissions.
- **Reversal cost:** low
- **Important:** yes, changes what Codex users can delegate
- **Chosen by:** agent

### S2: Prior fixes and examples

- **Choice:** Record the merged ADR and Antigravity work and edit only live examples or instructions with remaining gaps.
- **Rejected:** Rework ADR task ordering, the Antigravity route or archived documents. The ordering and native Antigravity behavior already ship; archives record past decisions.
- **Reversal cost:** low
- **Important:** yes, sets the scope of shipped changes
- **Chosen by:** agent

## Branch gate

Used the approved linked-worktree check after `sw vcs state` reported `on_main: false`. Before scaffolding, `feat/agent-defaults` was clean and matched local `main` and fetched `origin/main` at `78d02f8c`. Neither main ref contained this change or its archive. Bootstrapped and verified `sw` 0.44.0, interface 3, from this worktree only.

## Release Notes

Use the full model role in OMP, and delegate to native agents in Codex without switching harnesses.

### Added

- Install native full and light Codex implementers in project or user agent directories, and keep model and reasoning overrides on update (#208).

### Fixed

- Use OMP's default model role for the full implementer. Update replaces the old shipped full pin and preserves other overrides and the light model (#170).
- Do not use another harness's agents for task groups or as a substitute for a native reviewer (#208).
- Use placeholder reviewer settings and describe design triggers without assuming one runtime (#173).
