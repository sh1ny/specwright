# Proposal

## Why

Teams that use another reviewer CLI or a custom Codex provider cannot configure it without editing Specwright. This advances M9's reviewer-settings exit criterion (#169, #172, #222): make the remaining review caps configurable and preserve the OMP fix already on main.

## What Changes

- Let operators register a local custom reviewer command and projects put its name in `review.order`.
- Let operators opt Codex reviews into selected provider and model settings from their user config without enabling its hooks, plugins or MCP servers. Document the Codex harness fallback when no external route works.
- Add `review.max_preship_rounds` and `review.max_revise_rounds`, both defaulting to 2. Keep the existing FULL change-design cap, `review.design_max_rounds`, at 3 by default.
- Start ordinary pre-ship fixes below the cap without a waiver prompt, and resolve any behaviour-change decisions before committing the round.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `review-routes`: custom commands, a Codex provider/config opt-in, and fallback guidance.
- `preship-review`: configurable fix cap and decision order.
- `project-planning`: configurable consecutive baseline `REVISE` cap.

## Impact

Native `sw review`, the review and roadmap skills, schema guidance, settings docs and focused review evals. No dependency, version, or release automation changes.

## Decision Making

DECISION_MAKING: important
- **Source:** setting
- The owner pre-approved proposal, design and build for this change on 2026-12-03 and delegated the choices below. Scope additions, security waivers, exhausted review rounds and merge still require the owner.

### S1: Build only the remaining reviewer behavior

- **Choice:** Add custom routes and scoped Codex config reuse. Document the missing Codex native fallback rather than expanding agent installation. Retain the native OMP fix and agy behavior. Configure the two remaining hard-coded caps and retain the existing FULL design setting.
- **Rejected:** Rework the native OMP or agy routes, rename the FULL design setting, or add Codex agent installation. That would repeat shipped work, break settings, or extend this change into agent defaults.
- **Reversal cost:** low
- **Important:** yes, user-visible workflow scope
- **Chosen by:** agent

## Release Notes

Choose a custom local reviewer, use a configured Codex provider for reviews, and set pre-ship and roadmap baseline review limits without changing shipped files.

### Added

- Register a custom reviewer command in an operator-owned settings file, then add its name to `review.order` (#169).
- Opt Codex reviews into a provider and model from your user config without loading its automation settings. Remote provider endpoints require HTTPS (#169).
- Set pre-ship fix rounds with `review.max_preship_rounds` and consecutive roadmap baseline revisions with `review.max_revise_rounds`. Both default to 2 (#172).

### Changed

- Project `review.routes.codex.args` can no longer trust the workspace, select an OSS or local provider, or override the OpenAI, ChatGPT or realtime base URLs. Use the operator config to reuse a supported provider (#169).

### Fixed

- Below the pre-ship cap, ordinary blocking findings go straight to fixes. If a round needs a behaviour-change decision, Specwright asks before committing any of its fixes (#172).
