# Proposal

## Why

The release candidate's docs can send store users to a stale ref or the wrong account and misstate how release history is selected. Fix these passages before the next batch release. This change is off-milestone.

## What Changes

- Explain how Git and colocated jj stores refresh the tracking ref that batch prepare reads.
- Document which store login to pass and when to leave the login unset.
- Explain which tag sets the batch history boundary, including the first-batch case.
- State the per-change commit check separately from the rebase setting refusal.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This corrects the explanation of existing behavior.

## Impact

`README.md` and `skills/specwright-release/SKILL.md`. No CLI, settings, or version changes. Track the historical ADR and checksum rerun wording in a separate issue.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Limit review and implementation to the release passages

- **Choice:** Review the four listed corrections against current code. Fix an incorrect passage in this diff; file other findings separately. Add no code or tests unless an existing docs or skill eval needs an update.
- **Rejected:** Change the fetch or release behavior, or include the ADR and checksum rerun corrections.
- **Reversal cost:** low
- **Important:** yes, because it defines what ships and what reviewers judge.
- **Chosen by:** user

## Release Notes

The release guide now explains how to refresh a planning store and which history each release mode checks.

### Fixed

- Use the selected planning-store account and refresh the Git tracking ref in Git and jj stores. (#281)
- Explain how batch prepare selects the previous release and which commits qualify for per-change publication. (#281)
