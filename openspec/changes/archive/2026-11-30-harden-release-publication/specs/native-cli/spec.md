## MODIFIED Requirements

### Requirement: Each published release carries checked binaries
Release jobs SHALL use one SHA: the resolved tag, matching the event commit on publication. Build and verify all five `sw` targets with the PR checks. Attachment SHALL use that SHA's `VERSION` and verified artifacts, run the helper from the workflow revision, and recheck the tag before uploading binaries and `SHA256SUMS`. Artifact names SHALL bind SHA and target and stay immutable within a run. Retried builds that collide with retained names SHALL fail instead of replacing them.

#### Scenario: Release published
- **WHEN** `v0.24.0` is published as a GitHub release
- **THEN** every target passes checksum, version and skill interface checks, both macOS targets pass the quarantine check, and the release lists `sw-linux-x64`, `sw-linux-arm64`, `sw-windows-x64.exe`, `sw-macos-arm64`, `sw-macos-x64` and `SHA256SUMS`. Each binary reports `"version": "0.24.0"`.

#### Scenario: One target fails its check
- **WHEN** the macos-x64 binary fails its download-and-run check
- **THEN** the workflow fails naming that target, and attaches no asset to the release

#### Scenario: Tag's VERSION differs from the tag
- **WHEN** the release's tag is `v0.24.0` but `VERSION` at the tagged commit reads `0.23.0`
- **THEN** the workflow fails naming both versions and attaches no asset

#### Scenario: Interface mismatch at the tag
- **WHEN** a binary built at the tag reports an interface other than the skills' interface at the tag
- **THEN** the workflow fails naming both interfaces and attaches no asset

#### Scenario: Tag moves or disappears after resolution
- **WHEN** a release tag is moved to another commit or deleted after the resolve job
- **THEN** all build and verification jobs use the original commit, and attachment fails without uploading an asset

#### Scenario: Publication event and live tag disagree
- **WHEN** the live tag resolves to a different commit than the one recorded in the publication event
- **THEN** the workflow refuses that source before the build starts

#### Scenario: Run is retried
- **WHEN** attachment is retried after the tag moves, or a full manual rerun resolves the tag to a new commit
- **THEN** attachment-only retry can reuse verified artifacts only while the live tag matches. Partial retry can reuse unchanged artifacts from successful jobs. A full rerun verifies its artifacts again and cannot select artifacts from the previous commit.

#### Scenario: Full rerun rebuilds the same source differently
- **WHEN** a full rerun produces different bytes for the same SHA and target while the earlier verified artifact remains
- **THEN** it fails without replacing the retained artifact or attaching the unverified rebuild. A fresh manual dispatch can build and verify under a new run.

#### Scenario: Manual run targets a release made with an older helper
- **WHEN** the workflow is run by hand for an older tag that has all required assets but a bad `SHA256SUMS`
- **THEN** it reports the checksum seal failure using the workflow's current helper and does not upload anything

### Requirement: SHA256SUMS is uploaded last and seals the release
Upload `SHA256SUMS` last, after each required asset is attached and read back with the expected SHA-256. A sealed release SHALL never gain or replace assets. To report it complete, read back its manifest and verify the exact required names and each digest against the published bytes, not the rebuild. Runs for one tag SHALL not overlap; a manual run SHALL use the requested tag and fail if it has no release.

#### Scenario: Re-run after a failed upload
- **WHEN** a release has `sw-linux-x64` and `sw-linux-arm64` but no `SHA256SUMS`, and the workflow is run by hand for that tag
- **THEN** all five binaries are attached from this run's build (the two existing ones replaced), then `SHA256SUMS` is attached, matching every binary

#### Scenario: Overlapping runs for one tag
- **WHEN** a manual run for `v0.24.0` starts while the release-event run for `v0.24.0` is still attaching, and the two builds differ in their bytes
- **THEN** the manual run waits until the first ends, then finds the release sealed and changes nothing, and each binary on the release has the hash `SHA256SUMS` lists for it

#### Scenario: A binary changed before the seal
- **WHEN** an attached binary read back before the seal has a hash other than the one this run built
- **THEN** the run fails naming that asset and both hashes, and uploads no `SHA256SUMS`

#### Scenario: Sealed release run again
- **WHEN** a release already has a valid checksum manifest that matches all required published assets
- **THEN** the run changes no asset and reports the release as already complete, even if a rebuild has different bytes

#### Scenario: Sealed release missing a binary
- **WHEN** a release has `SHA256SUMS` but `sw-macos-x64` was deleted from it
- **THEN** the run fails, naming the missing asset and saying the sealed release needs the owner, and uploads nothing

#### Scenario: Sealed release has a bad manifest
- **WHEN** every required asset name exists but `SHA256SUMS` is unreadable, malformed, missing a required line, duplicates a name, names an unknown asset, or lists a digest different from the published bytes
- **THEN** the run reports the checksum seal failure and changes no asset

#### Scenario: No release for the tag
- **WHEN** the workflow is run by hand for a tag that has no GitHub release
- **THEN** the run fails, saying that the tag has no release, and attaches nothing

## ADDED Requirements

### Requirement: Release workflow actions are pinned to commits
The release and shared build workflows SHALL reference every external action by its full commit SHA, with the corresponding upstream version in a trailing comment. The pin SHALL be checked in the action's own repository against the version in that comment.

#### Scenario: A workflow uses a mutable external action ref
- **WHEN** an action in either workflow is replaced with a tag, branch, or abbreviated SHA
- **THEN** the workflow eval fails and identifies the unpinned action
