## MODIFIED Requirements

### Requirement: Finish offers a release once the change is on main
With per-change releases enabled, after a PR merge and cleanup `specwright-finish` SHALL list untagged versions. It SHALL offer publication oldest first, or publish in that order with `release.auto`, stopping at the first failure. An unsuccessful lookup SHALL be reported without an offer. With none listed, releases disabled or batch mode, finish SHALL NOT mention a release. The roadmap offer, if any, follows. Local finish follows the local publication rules.

#### Scenario: Untagged version after a PR merge
- **WHEN** per-change releases are enabled, `release.auto` is false, the merged PR moved `VERSION` to 0.5.0 and no `v0.5.0` tag exists
- **THEN** finish offers publish for 0.5.0, then the roadmap mode

#### Scenario: Auto release
- **WHEN** a PR is merged and cleaned up, per-change releases are enabled with `release.auto` true, and the version on main has no tag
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
- **WHEN** a PR is merged and cleaned up, per-change releases are enabled with `release.auto` true, 0.5.0 and 0.5.1 are untagged, and publishing 0.5.0 fails
- **THEN** finish reports the error, does not publish 0.5.1, keeps the merge and cleanup, and still offers the roadmap mode

#### Scenario: PR release discovery fails
- **WHEN** the untagged lookup after a PR merge and cleanup fails
- **THEN** finish reports the lookup error, neither offers nor runs publication, and still offers the roadmap mode

### Requirement: Local finish publishes no tag without a push decision
With per-change releases enabled, local finish SHALL report local untagged versions without pushing or publishing, even with `release.auto`, and offer nothing about releases for an empty list. For a follow-up, the release skill SHALL wait for push confirmation and explicit approval for the code repository, effective destination, selected main and named version. It SHALL use the existing publisher after both; non-GitHub targets need no additional remote proof.

#### Scenario: Local merge with auto release
- **WHEN** `finish` is `local`, per-change releases are enabled, `release.auto` is true and the local merge moved the version to 0.5.0
- **THEN** no tag is created or pushed, and the report asks the user to confirm the push of main and approve publication of `v0.5.0`

#### Scenario: Local merge after main was pushed
- **WHEN** the user confirms they pushed the selected main to the selected remote and explicitly asks to publish a named untagged per-change version
- **THEN** the existing publisher runs for that version; for a GitHub destination it verifies the release commit on the selected remote's main before tagging it

#### Scenario: Publication requested before the push
- **WHEN** a local finish previously listed a version and the user requests publication but has not confirmed the push of selected main
- **THEN** the release skill asks for confirmation of the push and does not run publish, even for a non-GitHub remote

#### Scenario: Push confirmed without publication approval
- **WHEN** the user confirms the push of selected main but does not approve publication of the named version
- **THEN** no publication runs and the tags are unchanged

#### Scenario: Selected destination changes after confirmation
- **WHEN** the user confirms the push and approves a version, then the selected non-GitHub remote is repointed to another repository without changing its name, main branch or version
- **THEN** the release skill detects the different effective destination from local configuration and does not invoke publish until the maintainer confirms the push and approves the named version for that destination

#### Scenario: GitHub proved main lacks the approved version
- **WHEN** the user confirms the push to the configured GitHub destination and approves the version, but the main proved by the existing publisher does not contain the release commit
- **THEN** the release skill reports `no_release_commit` and no tag is created or pushed

#### Scenario: Named retry after a local tag was already created
- **WHEN** a previously approved named version's publication failed after creating a local tag, the user explicitly requests a retry, and local untagged discovery would return an empty list
- **THEN** the release skill checks the same effective destination and approval, and calls the existing publisher with the named version without requiring that it appear as locally untagged

#### Scenario: An older untagged version blocks the one approved
- **WHEN** the user confirms the push and approves only the newer version, but the publisher returns `older_untagged`
- **THEN** the release skill reports the refusal and stops; it does not publish the older version without separate explicit approval

#### Scenario: Local release discovery fails
- **WHEN** `finish: local` runs `sw release untagged --local` without a login or network calls and the lookup fails
- **THEN** finish reports the error, neither offers nor runs publication, and still offers the roadmap mode

#### Scenario: No locally untagged versions
- **WHEN** `finish: local` succeeds in running `sw release untagged --local` and the list is empty
- **THEN** finish offers the roadmap mode if applicable, without a release report, push confirmation prompt, approval prompt or publish call

#### Scenario: Local batch changes do not offer releases
- **WHEN** `finish` is `local`, batch releases are enabled and the local main version has no tag
- **THEN** finish does not report the untagged version or offer publish
