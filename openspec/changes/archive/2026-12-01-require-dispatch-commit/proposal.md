# Require the expected commit for manual releases

## Why

A manual release run accepts a tag but no expected commit. If the tag already names the wrong commit when the run starts, the build and upload checks can agree on the wrong source. The security re-check of `86537f82` found this release blocker. This change is off-milestone.

## What Changes

- Require `expected_commit`, the full commit SHA, when starting the `release` workflow manually.
- Refuse a missing, invalid or mismatched SHA before the build. Automatic publication still compares against the event commit.
- Document which commit to use for a new manual run.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `native-cli`: Verify the publisher's expected commit before a manual release build.

## Impact

Release workflow, its existing eval, and the contributor release instructions. No version bump or CLI change. Release-notes text conversion is tracked separately in #286.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Check the release source at manual dispatch

- **Choice:** Require the approved commit alongside the tag. Leave automatic publication, attachment, and release-notes handling unchanged.
- **Rejected:** Trust the tag alone; its current target does not establish the publisher's intent.
- **Reversal cost:** low
- **Important:** yes; changes the inputs publishers supply.
- **Chosen by:** user

## Release Notes

Manual release runs require the approved release commit SHA and refuse to build if the tag points elsewhere.

### Fixed

- Require the full expected commit SHA when running the release workflow manually. A mismatch stops the workflow before any build.
