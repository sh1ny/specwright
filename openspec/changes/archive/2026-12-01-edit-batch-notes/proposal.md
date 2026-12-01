## Why

Batch publishers cannot edit generated notes before `sw release ship` without invalidating the prepared commit. A later notes-only commit is not guaranteed to be the commit publication reads (#292).

This supports M9's published-release exit criterion by fixing a gap found in the first batch release. It adds no milestone exit criterion.

## What Changes

- Preview the generated batch notes before creating a release branch.
- Prepare with an edited draft tied to the main commit that produced it. Commit the edited notes with the version files and use the normal ship handoff.

## Decision Making

DECISION_MAKING: important
Source: setting

### S1: Edit before preparing the candidate

- **Choice:** Preview and edit the notes first. Prepare the version and edited notes in one commit.
- **Rejected:** Change the handoff to accept another commit, or document a notes-only follow-up on the release PR. Neither preserves the existing guarantee that the first version commit carries the approved notes.
- **Reversal cost:** medium
- **Important:** yes — changes the public prepare command.
- **Chosen by:** user

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `releases`: batch preparation offers an editable draft without changing how ship or publish select a commit.

## Impact

`sw release prepare`, the release skill and batch release instructions. Per-change releases, version settings, ship, publication and tag behavior stay unchanged.

## Branch Gate

Manual check approved under #258: the clean linked worktree was already on `feat/edit-batch-notes` at `67f6ab4ff71ddf150baca49853d5fc5c803d3574`, equal to `origin/main`. OpenSpec resolved to the same checkout with no active changes. The checkout install reported `sw` 0.43.0, interface 3. No branch was created or switched by the gate.

## Release Notes

Batch publishers can edit release notes before preparing the release commit.

### Fixed

- Preview the generated batch notes, edit the draft, and pass it back to preparation without invalidating the ship handoff (#292).
