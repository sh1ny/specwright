# Proposal

## Why

`sw update` can lose a dangling symlink when it replaces an installed skill or agent. Rollback then cannot restore what was there before the update. Fixes #180 as an unscheduled hardening fix in the 0.44.0 batch during M9. It supports the M9 archive and release criterion and adds no owner-verified exit criterion.

## What Changes

- Count a dangling symlink as an installed item when planning its replacement.
- Move the symlink aside during swap so rollback can restore its original link text. Moving or restoring the link does not write to its destination.
- Leave orphan removal and ordinary installs unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `install-update`: An update can replace a dangling symlink and restore the link on rollback.

## Impact

`sw update plan`, `swap` and `recover --rollback` for managed install paths. No journal format or command-line changes.

## Branch gate

Manual check approved under #258. Before scaffolding, the linked worktree was clean on `feat/preserve-dangling-update-links` at `67f6ab4ff71ddf150baca49853d5fc5c803d3574`, the fetched `origin/main` tip. Code and planning use the same worktree. No active or archived change used this name.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Limit the fix to replacement targets

- **Choice:** Preserve dangling symlinks at managed install paths when an update replaces them. Leave orphan removal alone.
- **Rejected:** Change orphan detection too. It is not part of #180.
- **Reversal cost:** low
- **Important:** yes, changes what users get back after rollback
- **Chosen by:** user

## Release Notes

Updates preserve a dangling symlink so rollback can restore it.

### Fixed

- `sw update plan` reports a dangling symlink it will replace as installed. (#180)
- Rollback restores the original text of a dangling symlink that an update replaced, without writing to the link's destination. (#180)
