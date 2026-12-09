## Why

Tighten when the Unreal skill builds or runs a checkout. This release fix follows the M10 Unreal pack work (#363) and preserves its agent-verified engine association and pack validation criteria.

## What Changes

- Require an independently installed or operator-approved engine for execution, in addition to an association match.
- Require explicit operator permission to run the checkout locally, or use an isolated runner without user credentials.
- Keep inspection available without execution and report checks that were not run.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `domain-packs`: Define when Unreal verification can execute.

## Impact

The Unreal pack skill and pack guide change. No CLI, configuration or pack manifest changes.

## Decision Making

DECISION_MAKING: important
Source: setting

### S1: Limit the fix to Unreal execution guidance

- **Choice:** Require trusted engine provenance and a separate checkout execution gate in the Unreal skill.
- **Rejected:** Change other packs or add a new verification service; neither is needed for this fix.
- **Reversal cost:** Low.
- **Important:** Yes, changes when users see execution proceed.
- **Chosen by:** user.

## Release Notes

The Unreal skill now separates checkout inspection from permission to build or run it.

### Fixed

- Tighten when the Unreal skill builds or runs a checkout (#363).
