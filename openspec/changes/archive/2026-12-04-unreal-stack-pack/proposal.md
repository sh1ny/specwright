# Proposal

## Why

Unreal projects can use Specwright's game-design guidance today, but the workflow gives agents no engine-specific way to identify, build or check a project. M10 change 1 (#193) adds that guidance and advances the standalone install, project detection, engine isolation and shared multiplayer guidance exit criteria.

## What Changes

- Ship `unreal` as an opt-in stack pack. It installs `unreal-engine` without prerequisites, a project document or setup questions. Root and nested `.uproject` files suggest it.
- Give agents a way to resolve the project's engine build and use matching Epic documentation. Cover source and assets, tuning and saves, input, UI, audio, replication, unattended verification and evidence.
- Add a design rule for data-driven tuning and a tasks rule for capturing in-engine evidence before playtest.
- Add a multiplayer design reference to `gamedev-design`. Keep it engine-neutral and let the standalone stack skill refer to it when present.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `domain-packs`: add an installable stack pack and a shared multiplayer reference.

## Impact

Pack contents, the pack guide, and shipped-pack evals. No change to the CLI, pack format, OpenSpec schema or core workflow. Design-area mapping and core skill loading are separate roadmap changes. A real project run is deferred until the pack ships; it does not gate this change.

## Decision Making

DECISION_MAKING: important

Source: setting

### S1: Ship a standalone stack pack and keep multiplayer design shared

- **Choice:** Ship the pack and its two artifact rules; keep engine-specific guidance in the pack and engine-neutral multiplayer design in `gamedev-design`. Leave design-area mapping and core skill loading out.
- **Rejected:** Make `gamedev` a dependency or change the workflow to support this pack. Neither is needed to install or use the engine skill.
- **Reversal cost:** medium
- **Important:** yes (user-facing pack and dependency contract)
- **Chosen by:** user

## Release Notes

The new `unreal` pack helps agents identify an Unreal Engine project, build it and collect test evidence. It works with or without `gamedev`.

### Added

- `unreal` adds version-matched engine guidance, a rule for tuning in Data Assets or Data Tables, and an in-engine evidence task before playtest. (#193)
- `gamedev-design` adds an engine-neutral guide to multiplayer design and verification. (#193)
