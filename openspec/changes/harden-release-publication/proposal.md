# Harden release publication

## Why

The security review of candidate `39830644` found four issues that block Specwright's first batch release. Mutable action tags can change the code that builds or uploads the binaries. A moved release tag can send different commits to those jobs. A resumed run can also report success with an unpublished draft, unapproved notes, or a checksum file that does not match the downloads. This fix is off-milestone.

## What Changes

- Pin external actions in both release workflows to verified upstream commits.
- Resolve the release tag once for build, verification and attachment. Stop before uploading if the tag no longer points to that commit.
- Accept an existing GitHub release during batch publish only if it is published and its body equals the approved notes.
- Verify the checksum manifest against the published assets before accepting a sealed release. Stop without changing its assets if verification fails.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `native-cli`: Pin release workflows, use one source commit, and check existing checksum seals.
- `releases`: Verify existing GitHub releases on batch publication and recovery.

## Impact

Changes `release.yml`, `sw-build.yml`, `sw release publish`, and the asset attachment helper. No version bump, new dependency, installer format change, or pre-ship diff-guard work.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Limit the change to release publication

- **Choice:** Fix the four assigned findings. Leave the pre-ship diff guard, version files, and defenses against actors who already have repository write access out of scope.
- **Rejected:** Bundle adjacent findings or expand the threat model before the batch release.
- **Reversal cost:** low
- **Important:** yes; determines which release behavior changes.
- **Chosen by:** user

## Release Notes

Release jobs use one source commit. Resumed runs reject drafts, changed notes, and invalid checksum seals.

### Fixed

- Pin release workflow actions and stop uploads if the tag no longer points to the verified build commit.
- Retry attachment alone to reuse verified artifacts. If a full rebuild collides with artifacts from an earlier attempt, start a new workflow run.
- Refuse to resume batch publication against a draft release or a release with different notes.
- Verify existing checksum seals against every required published asset before reporting the release complete.
