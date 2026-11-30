## MODIFIED Requirements

### Requirement: Each published release carries checked binaries
When a GitHub release of this repository is published, a release workflow SHALL resolve its tag to one source commit and require it to match the publication event's commit. A manual run resolves the tag specified by the publisher. Build and verification for all five targets SHALL use that source commit and select artifacts scoped to it. Verification SHALL check the checksum, `version` against `VERSION`, `interface` against the skills' interface, and the documented macOS quarantine step on both macOS targets, as the pull-request jobs do. Attachment SHALL read `VERSION` and select artifacts for that same source commit, run the helper from the workflow revision, and attach the five binaries and `SHA256SUMS` only after all checks pass and a fresh lookup confirms the tag still resolves to that commit.

Each source/target artifact's name SHALL be immutable within the workflow run. Attachment SHALL use exactly the artifact instances that passed verification. An attachment-only retry reuses the verified instances; a partial retry may reuse successful jobs and their unchanged artifacts. A full rerun SHALL verify its artifacts again before attachment. If a rebuild collides with a retained name at the same SHA, it SHALL fail instead of replacing it; a fresh dispatch can rebuild and verify under a new run.

#### Scenario: Release published
- **WHEN** `v0.24.0` is published as a GitHub release
- **THEN** the release lists `sw-linux-x64`, `sw-linux-arm64`, `sw-windows-x64.exe`, `sw-macos-arm64`, `sw-macos-x64` and `SHA256SUMS`, and each binary reports `"version": "0.24.0"`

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
- **THEN** attachment-only retry refuses the moved tag, and the full rerun cannot select artifacts from the previous commit

#### Scenario: Full rerun rebuilds the same source differently
- **WHEN** a full rerun produces different bytes for the same SHA and target while the earlier verified artifact remains
- **THEN** it cannot replace the retained artifact or attach the unverified rebuild

#### Scenario: Manual run targets a release made with an older helper
- **WHEN** the workflow is run by hand for an older tag that has all required assets but a bad `SHA256SUMS`
- **THEN** it reports the checksum seal failure using the workflow's current helper and does not upload anything

### Requirement: SHA256SUMS is uploaded last and seals the release
The workflow SHALL upload `SHA256SUMS` only after every asset required for that release (the five binaries and, from 0.30.0, the notice) is attached and each, read back from the release, has the hash it lists. Once a release has `SHA256SUMS`, no run SHALL replace or add any of its assets. Before reporting a sealed release complete, a run SHALL read the manifest from GitHub and verify that it lists each required asset exactly once, names no other assets, and gives the SHA-256 digest of the actual published bytes for each. Runs for one tag, from either trigger, SHALL never overlap. The workflow SHALL also run by hand for a named tag, and SHALL fail when the tag has no release.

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
