## MODIFIED Requirements

### Requirement: Watch offers a release after an agent merge
With releases enabled in per-change mode, after a confirmed agent merge and its cleanup, watch SHALL read `sw release untagged` and offer `specwright-release` publish for each listed version oldest first, or with `release.auto` publish them oldest first, stopping at the first failure, before the roadmap offer. A publish failure SHALL NOT undo the merge or the cleanup. Batch mode SHALL skip the release step.

#### Scenario: Unattended agent merge with auto release
- **WHEN** per-change releases are enabled, `pr.merge` is `agent`, `release.auto` is true, the merged PR moved `VERSION` to 0.5.0, and cleanup finished
- **THEN** watch runs publish, `v0.5.0` is on origin at the merge commit, and the roadmap mode is then offered

#### Scenario: Offer without auto
- **WHEN** per-change releases are enabled, `release.auto` is false and the merged version has no tag
- **THEN** watch offers publish for that version and creates no tag until the user accepts

#### Scenario: An earlier version was left untagged
- **WHEN** per-change releases are enabled, `release.auto` is true, 0.5.0 was never published and the agent merge moved `VERSION` to 0.5.1
- **THEN** watch publishes `v0.5.0`, then `v0.5.1`

#### Scenario: Cleanup stopped
- **WHEN** cleanup stops because `git pull --ff-only` on main failed
- **THEN** no release is offered or run, because cleanup did not finish

#### Scenario: Publish fails after the merge
- **WHEN** per-change releases are enabled, `release.auto` is true and publish exits non-zero
- **THEN** the PR stays merged, the report names the publish error and says a re-run of publish resumes it

#### Scenario: Batch mode with auto still set
- **WHEN** watch merged a PR and finished cleanup with batch releases enabled, `release.auto` true and an untagged version on main
- **THEN** watch does not read untagged versions, offer a release or publish, and the roadmap offer is unchanged
