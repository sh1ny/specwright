# 0047. Batch releases commit notes with the version files

- Status: accepted
- Date: 2026-11-30
- Amends: 0010 and 0015, in batch mode only

## Context

Per-change releases review a version bump in each change and publish from the commit that brings that version to main. Projects that release less frequently need to review one bump and one set of notes across changes, including changes after versions that were never tagged.

## Decision

- `release.mode: batch` is opt-in. With releases enabled and no mode set, keep the per-change workflow. In batch mode, a change supplies proposal notes without bumping the version or offering a release.
- `sw release prepare --to V` commits the configured version files and `release-notes/vV.md` on `release/vV`. Preparation neither pushes nor publishes. Review the version and generated changelog together in the batch release PR. Ordinary change PRs keep their proposal notes without a generated changelog. The release branch can merge through a PR or locally.
- The committed notes file is the batch changelog entry. It records the main commit captured by preparation. The next batch starts after that recorded commit; if the previous tagged release has no notes file, it starts after the tag commit. Untagged versions do not set a boundary. This includes archives that arrived on main between the previous preparation and tag without changing the published notes.
- Explicit publication verifies the first commit that carried V on main, its version files and its committed notes. It uses the reviewed body for the annotated tag and optional GitHub release. It does not require a PR, a particular merge shape or tags for intervening versions. Keep ADR 0010's destination checks, immutable tags and code-repo-only tags.
- An install prompt change does not itself require a release. Keep the prompt on main compatible with the latest published version and safe to run again over existing installs. If it needs unreleased behavior, keep it compatible or publish a supporting release before merging the prompt change.

## Consequences

- Run batches in sequence. Publish does not recompute notes, check whether a prepared range is still current or coordinate publishers across checkouts.
- A separate planning store must have the archive on its main when its code change is selected for a batch. A late store archive alone does not qualify for a subsequent code range.
- Per-change projects keep the bump task, release commit shape check, older-untagged guard and summary selection from ADRs 0010 and 0015.
