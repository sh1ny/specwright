# Batch releases

## Why

Per-change releases make each change choose a version, even when maintainers want to publish several changes together. This off-milestone change lets maintainers choose when to release and gives them one PR to review the version bump and collected notes.

## What Changes

- Add a batch mode in which changes maintain their proposal's release notes without bumping the version. Finish, PR watch and roadmap close do not offer or publish releases in this mode.
- Prepare a release on its own branch with one commit containing the version bump and notes from the changes archived on main since the previous published release. Review and merge it before publishing its annotated tag and optional GitHub release. Projects that merge locally can use the same release branch.
- Allow a batch to cover earlier untagged bumps without publishing a tag for each one. Preserve the per-change release workflow, including its existing backfill behavior.
- Opt this project into batch mode and document how maintainers prepare and publish a batch.

## Capabilities

### Modified Capabilities

- `releases`: Batch preparation, the range of archives it includes, publication after merge, and the conditions that still apply to per-change releases.
- `change-finish`: Skip release lookup and offers for batch projects.
- `pr-merge`: Skip release lookup and publication after watch merges a change for a batch project.
- `project-planning`: Skip release lookup, offers and pending release decisions during roadmap close for a batch project.

## Impact

`sw release`, the release, finish, PR and roadmap skills, the task instructions, release settings and documentation. No dependency changes are planned.

This checkout was provisioned as `feat/batch-releases`. For the manual branch gate described in [#258](https://github.com/sh1ny/specwright/issues/258), the pinned `sw` reported a clean worktree on that branch and no active or archived change with that name was found. The code and planning roots were the same checkout; its branch tip matched freshly fetched `origin/main` at `fbd5dafc7bfa45f398d7bf82deaadd0beaa4de62`. The existing branch was kept.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Limit #255 to what batch mode addresses

- **Choice:** Cover the unpublished range in batch mode and collect archives before the release PR. Link [#255](https://github.com/sh1ny/specwright/issues/255) without closing it.
- **Rejected:** Change how per-change publication handles archives added after the version commit. That would alter existing release behavior and is not needed to prepare a batch.
- **Reversal cost:** medium
- **Important:** yes, this sets the scope of the publication behavior change.
- **Chosen by:** user

### S2: Leave versions and releases untouched while this change ships

- **Choice:** Skip this change's version bump, tag and GitHub release. Keep the proposal's release notes for the next batch.
- **Rejected:** Bump and publish this change under the per-change workflow while publication is paused.
- **Reversal cost:** high for a published tag, which must not move.
- **Important:** yes, it affects the next published version.
- **Chosen by:** user

### S3: Keep this change off the roadmap milestones

- **Choice:** Ship this change before the remaining M9 and M10 changes without modifying the roadmap.
- **Rejected:** Add the change to a milestone or wait for the current milestones to finish.
- **Reversal cost:** low
- **Important:** yes, it changes the order of planned work.
- **Chosen by:** user

## Release Notes

Projects can collect several changes into one release and choose when to publish it.

### Added

- Opt into batch releases to collect archived change notes and bump version files on a dedicated branch. Use `sw release ship` to validate and push the prepared commit and open or reuse its release PR. Publish after merging the branch through a PR or locally, without backfilling earlier untagged bumps (#255).
- Finish, PR watch and roadmap close no longer offer to publish in batch mode.
- Batch `status` shows the committed changelog. Batch `publish` uses that text for the annotated tag and optional GitHub release.

### Changed

- Install prompt edits no longer require a release. Keep the prompt compatible with the latest published version of Specwright.
