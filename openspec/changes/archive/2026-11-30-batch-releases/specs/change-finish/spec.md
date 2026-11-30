## MODIFIED Requirements

### Requirement: Finish offers a release once the change is on main
With releases enabled in per-change mode, once the change is on main (after the local merge, or after the PR is merged and cleanup finished), `specwright-finish` SHALL read `sw release untagged`. It SHALL offer `specwright-release` publish for each listed version oldest first, or with `release.auto` publish them oldest first, stopping at the first failure, before the roadmap offer. With none listed, releases disabled or batch mode, it SHALL NOT mention a release.

#### Scenario: Untagged version after a PR merge
- **WHEN** per-change releases are enabled, `release.auto` is false, the merged PR moved `VERSION` to 0.5.0 and no `v0.5.0` tag exists
- **THEN** finish offers publish for 0.5.0, then the roadmap mode

#### Scenario: Auto release
- **WHEN** per-change releases are enabled with `release.auto` true and the version on main has no tag
- **THEN** finish runs publish without asking, reports its result, then offers the roadmap mode

#### Scenario: An earlier version was left untagged
- **WHEN** per-change releases are enabled, 0.5.0 was merged and never published, and the PR that moved `VERSION` to 0.5.1 is merged
- **THEN** finish offers publish for 0.5.0, then 0.5.1

#### Scenario: Version already tagged
- **WHEN** the merged change did not bump the version and the current version already has its tag
- **THEN** finish offers no release

#### Scenario: Releases disabled
- **WHEN** `release.enabled` is false or missing
- **THEN** finish's report and offers contain no release step

#### Scenario: Batch mode with auto still set
- **WHEN** releases are enabled in batch mode, `release.auto` is true and main carries an untagged version
- **THEN** finish neither lists untagged versions nor offers or runs publish, and the roadmap offer is unchanged

#### Scenario: Auto publish fails
- **WHEN** per-change releases are enabled, `release.auto` is true and publish exits non-zero
- **THEN** finish reports the publish error, keeps the merge and cleanup it already did, and still offers the roadmap mode

### Requirement: Local finish publishes no tag without a push decision
In `finish: local` the merge is never pushed, so the release commit is not on origin. Finish SHALL NOT run publish on its own in local mode, even with `release.auto` true. In per-change mode with releases enabled it SHALL report that the version is untagged and that publish runs once main is pushed.

#### Scenario: Local merge with auto release
- **WHEN** `finish` is `local`, per-change releases are enabled, `release.auto` is true and the local merge moved the version to 0.5.0
- **THEN** no tag is created or pushed, and the report says `v0.5.0` can be published after `main` is pushed

#### Scenario: Local merge after main was pushed
- **WHEN** the user later pushes main and asks for the per-change release
- **THEN** publish finds the release commit on `origin/main` and tags it

#### Scenario: Local batch changes do not offer releases
- **WHEN** `finish` is `local`, batch releases are enabled and the local main version has no tag
- **THEN** finish does not report the untagged version or offer publish

### Requirement: Local finish lists untagged versions from local tags
With releases enabled in per-change mode and `finish: local`, `specwright-finish` SHALL read `sw release untagged --local` once the change is on main, resolve no login and make no network call, and say that the list comes from local tags, to publish after `main` is pushed.

#### Scenario: Local finish with a github.com origin and no login
- **WHEN** per-change releases are enabled, `finish` is `local`, origin's fetch URL is on github.com, the run login is `none`, and the local merge moved `VERSION` to 0.5.0
- **THEN** finish runs `sw release untagged --local`, resolves no login, runs no `git ls-remote` or other network call, and reports 0.5.0 as untagged from local tags, to publish after `main` is pushed

#### Scenario: Local finish in batch mode
- **WHEN** `finish` is `local` and batch releases are enabled
- **THEN** finish skips `sw release untagged --local` and makes no release offer
