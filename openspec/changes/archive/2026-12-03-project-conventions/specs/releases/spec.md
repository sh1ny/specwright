# Spec delta

## MODIFIED Requirements

### Requirement: Store-backed notes use the code-merge proof
A store archive SHALL contribute notes only if it is on selected store main, includes code work and has in-range code-merge evidence. Locally, use the custom trailer on a first-parent merge or the legacy subject. Use the same rule for batches without a supported PR interface. For a PR, use the code repo's own recorded branch, or the legacy derived branch if absent. Prefer remote store main to local main.

#### Scenario: Code PR merged in the range
- **WHEN** store-backed `add-x` is archived on the store's main and its code PR from `feat/add-x` merged in the range
- **THEN** the notes list `add-x`

#### Scenario: Batch with no supported PR interface
- **WHEN** a project uses `finish: pr` but the selected code remote has no supported PR interface, and an archive on store main matches an in-range `merge: add-x` commit
- **THEN** batch preparation includes `add-x` in the notes and returns no PR handoff

#### Scenario: PR from another prefix
- **WHEN** a merged PR from `docs/add-x` has its merge commit in the range and `add-x`'s branch is `feat/add-x`
- **THEN** that PR is not proof, and the notes leave `add-x` out unless `feat/add-x` merged in the range

#### Scenario: Prefix changed after the code PR merged
- **WHEN** the archive records `teams/core/fix-export`, its merged code PR from that branch is in range, and branch settings now select `fix/fix-export`
- **THEN** the old PR contributes notes and a PR with only the same final path segment does not

#### Scenario: Code still pending
- **WHEN** `add-y` is archived on store main but its code PR is still open
- **THEN** the notes leave `add-y` out, and a later release whose range holds its merge lists it

#### Scenario: PR discovery fails
- **WHEN** merged-PR discovery exits nonzero during per-change publication
- **THEN** publish stops before creating the tag and names the failed call

#### Scenario: Batch preparation cannot discover merged PRs
- **WHEN** the same lookup fails during batch preparation
- **THEN** prepare names the failed call and creates no release branch or commit; batch publication does not repeat that lookup

#### Scenario: Store and code use separate named remotes
- **WHEN** code fetch returns `publishing/main`, plans use `plans/main`, and an older `origin/main` has different archive contents
- **THEN** release queries merged code PRs with base `main` and uses archive contents from `plans/main`, not `origin/main`

#### Scenario: Local-store archive has not reached store main
- **WHEN** the in-range code PR merged and the user has manually archived the change on the retained local store branch but not brought it to store main
- **THEN** release can proceed, but the archive contributes no notes to the range being read

## ADDED Requirements

### Requirement: Project release versions have a configured ordering

`release.version_scheme` SHALL accept `numeric` (the default), `semver`, or `calver`. `numeric` preserves existing behavior. `semver` uses Semantic Versioning 2.0.0 precedence. `calver` orders `YYYY.MM.PATCH` by year, month and patch. The selected scheme SHALL govern version validation and ordering in per-change and batch release commands, not the installed Specwright version.

#### Scenario: Pre-release versions are ordered numerically
- **WHEN** `release.version_scheme` is `semver` and `1.4.0-rc.2` is the current version
- **THEN** `1.4.0-rc.10` is a greater target and `1.4.0` is greater than both; tags and batch notes use the exact version spelling

#### Scenario: Build metadata is not a bump
- **WHEN** `release.version_scheme` is `semver` and the target differs from the current version only in build metadata
- **THEN** the target is refused as not greater before any write

#### Scenario: Calendar release boundary
- **WHEN** `release.version_scheme` is `calver` and `2030.12.2` is the current version
- **THEN** `2031.01.0` is a greater target and `2031.13.0` is refused before writing files
- **AND** `2031.1.0` is refused; calendar months must be zero-padded to two digits

#### Scenario: Scheme does not change installed version
- **WHEN** a CalVer project installs or updates Specwright
- **THEN** the installed `sw` version stamp and store compatibility check still use Specwright's own version

#### Scenario: Unsupported scheme
- **WHEN** releases are enabled and `release.version_scheme` is not a supported value
- **THEN** an affected release command reports `bad_settings` before writing or contacting a remote

#### Scenario: Current version is incompatible with the configured scheme
- **WHEN** a project selects `calver`, but the configured file patterns capture `1.4.0` as the current version
- **THEN** bump, check and batch prepare or ship report `bad_current` before writing any file, branch or tag

#### Scenario: Earlier tags use an incompatible scheme
- **WHEN** the current version is valid under an opt-in scheme but old first-parent versions are not
- **THEN** older ordering and tagged-boundary selection ignore the incompatible values; without a compatible tag, per-change notes use the history basis and batch notes use the whole first-parent history

#### Scenario: Equal SemVer precedence in previous tags
- **WHEN** two tags in history differ only in build metadata and tie for the highest SemVer precedence
- **THEN** the previous-tag selection uses the one whose version first appeared later in first-parent history
