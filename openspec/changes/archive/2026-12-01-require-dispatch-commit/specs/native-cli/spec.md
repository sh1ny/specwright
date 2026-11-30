## MODIFIED Requirements

### Requirement: Each published release carries checked binaries
Release jobs SHALL use one SHA: the resolved tag, matching the event commit on publication or the expected commit on manual dispatch. Build and verify all five `sw` targets with the PR checks. Attachment SHALL use that SHA's `VERSION` and verified artifacts, run the helper from the workflow revision, and recheck the tag before uploading binaries and `SHA256SUMS`. Artifact names SHALL bind SHA and target and stay immutable within a run. Rebuilds SHALL fail rather than replace retained artifacts.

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
- **WHEN** attachment is retried, a partial run is retried, or a full manual run is retried
- **THEN** attachment-only retry reuses verified artifacts only while the live tag matches. Partial retry can reuse unchanged artifacts from successful jobs. A full manual rerun stops before build if the resolved tag differs from the expected commit supplied at dispatch; otherwise it verifies its artifacts again and cannot select artifacts from another commit.

#### Scenario: Full rerun rebuilds the same source differently
- **WHEN** a full rerun produces different bytes for the same SHA and target while the earlier verified artifact remains
- **THEN** it fails without replacing the retained artifact or attaching the unverified rebuild. A fresh manual dispatch can build and verify under a new run.

#### Scenario: Manual run targets a release made with an older helper
- **WHEN** the workflow is run by hand for an older tag that has all required assets but a bad `SHA256SUMS`
- **THEN** it reports the checksum seal failure using the workflow's current helper and does not upload anything

## ADDED Requirements

### Requirement: Manual release dispatch verifies the expected commit
A manual run of this repository's release workflow SHALL require the tag and an expected commit supplied as a full 40-digit hexadecimal Git SHA. The resolver SHALL stop before any build if the SHA is missing, invalid, or differs from the tag's resolved commit. Publication events SHALL still compare the tag against the event commit.

#### Scenario: Manual dispatch supplies the correct commit
- **WHEN** a publisher supplies a valid SHA that matches the release tag's commit, and the dispatch branch points elsewhere
- **THEN** the resolver exports the tag's commit for the build

#### Scenario: Manual dispatch supplies no usable commit
- **WHEN** a manual dispatch omits the expected SHA, supplies an empty value, a short SHA, or a non-hex value
- **THEN** the dispatch is rejected or the resolver fails without exporting a build commit

#### Scenario: Manual dispatch supplies a different commit
- **WHEN** a publisher supplies a full SHA that differs from the release tag's commit
- **THEN** the resolver names the tag, its actual commit and the expected commit, then fails without starting a build

#### Scenario: Automatic publication remains pinned to the event commit
- **WHEN** a publication event runs without any manual input
- **THEN** the resolver exports the source commit only if the tag resolves to the event commit
