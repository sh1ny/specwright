# Proposal

## Why

The task instructions put new or superseding ADRs in the first group even when an assumption must be verified before an ADR can be written. Fixing that conflict addresses the ADR placement part of the M9 exit criterion for [#201](https://github.com/sh1ny/specwright/issues/201).

## What Changes

- Place each ADR-writing task after the assumption verifications it needs and before the first task that depends on the ADR.
- Add an eval for the ordering rule. Keep the existing review gate and carried-constraint instructions.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This corrects the task instructions to follow the existing `design-grounding` requirement to verify assumptions before dependent tasks. It does not change that requirement or the `design-constraints` contract.

## Impact

Only the shipped task instructions and their eval change. No settings, artifact formats, or CLI commands change.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Limit the fix to ADR task placement

- **Choice:** Replace the first-group rule with dependency order. Leave the review gate unchanged.
- **Rejected:** Change the assumption or review rules to make the fixed group position work. Those rules apply beyond ADRs.
- **Reversal cost:** low
- **Important:** yes, changes what users see in task plans
- **Chosen by:** user

## Branch gate

Applied the approved manual linked-worktree check for [#258](https://github.com/sh1ny/specwright/issues/258). Before scaffolding, the clean `feat/verify-before-writing-adrs` branch matched both `main` and the fetched `origin/main` at `67f6ab4f`. Neither main ref contained this change or its archive.

## Release Notes

Specwright can now verify an assumption before writing an ADR that relies on it.

### Fixed

- Order ADR-writing tasks after the verification they need and before tasks that depend on the ADR (#201).
