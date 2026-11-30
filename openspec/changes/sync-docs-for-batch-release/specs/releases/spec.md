## ADDED Requirements

### Requirement: Batch guidance distinguishes first publication from a retry
Batch release instructions SHALL tell maintainers to publish each batch before preparing the next and stop before first publication if the order is unknown. If GitHub release creation failed after the tag reached the remote, ask the maintainer to verify by hand that the intended remote has the tag with the reviewed notes. Retry the named version only after confirmation. Do not advise a write on conflict or unknown state. These instructions add no verification to the release commands.

#### Scenario: First publication after sequential preparation
- **WHEN** the maintainer prepared a new batch after any preceding batch was published and landed the version and notes on main
- **THEN** the instructions direct them to explicitly publish the reviewed version

#### Scenario: First publication with unknown order
- **WHEN** the maintainer cannot establish the sequence and has not confirmed a partial publication at the intended remote, even if a failed push left a local tag
- **THEN** the instructions stop before publication and do not use the local tag as proof of a published batch

#### Scenario: Maintainer confirms a partial publication
- **WHEN** a GitHub release creation failed after a tag push and the maintainer checks by hand that the intended remote has the tag for the reviewed version with the reviewed notes
- **THEN** the instructions direct the maintainer to retry the same named version at that destination without preparing a replacement or rewriting the tag

#### Scenario: Conflicting or unverified tag on retry
- **WHEN** the tag does not match the expected release at the original destination or its result remains unknown
- **THEN** the instructions report the conflict or unknown result and direct the maintainer to stop without a write

#### Scenario: Configured destination changes before a retry
- **WHEN** the maintainer confirmed a partial publication but the currently configured effective destination no longer matches the confirmed destination
- **THEN** the instructions direct the maintainer to stop before any retry or write

## MODIFIED Requirements

### Requirement: The release skill ships only the prepared batch branch
The release skill SHALL check the prepared version against freshly fetched main before validation or push. It SHALL push only the prepared commit to `release/vV`. For a PR retry, retain the branch, commit, repository, base and account. Report success only when the PR's observed head and base match. The skill SHALL NOT push main, merge, or publish as part of preparation or ship. The maintainer lands the reviewed version and notes on main, through the PR or a local merge and any required push. Publication is a separate request for that version after it reaches main.

#### Scenario: Prepared batch is ready for review
- **WHEN** the release branch still matches the prepared commit and validation succeeds for the selected GitHub destination
- **THEN** the skill pushes only `release/vV` and opens or finds its release PR, without making an OpenSpec change or publishing a tag

#### Scenario: Validation fails or the branch tip changed
- **WHEN** freshly fetched main carries the prepared version or a newer one, validation fails, or the checked tip no longer matches the prepared commit
- **THEN** no branch is pushed and no PR is created by that run

#### Scenario: Git status hides a validator input
- **WHEN** a tracked file is marked assume-unchanged or skip-worktree and `pr.validate` is configured
- **THEN** ship names the flagged file and stops before validation or push

#### Scenario: Git settings hide a changed submodule
- **WHEN** a submodule differs from the prepared commit and Git is configured to ignore it
- **THEN** ship refuses the dirty checkout before validation or push

#### Scenario: Validation needs a submodule checkout
- **WHEN** `pr.validate` is configured and a submodule is not checked out at its recorded revision
- **THEN** ship refuses before validation or push and asks for the recorded submodule checkout

#### Scenario: Branch moves after the push reads the expected tip
- **WHEN** the release branch moves after the push has bound the verified commit
- **THEN** the push sends at most the verified commit to `release/vV`, never its unverified replacement

#### Scenario: Release remote changes
- **WHEN** the push destination no longer matches the repository selected for the release PR
- **THEN** the skill stops before pushing or opening a PR

#### Scenario: Pull request creation fails
- **WHEN** the release branch push succeeds but opening the PR fails
- **THEN** the skill reports the pushed branch, commit, repository, base and failure. On retry it verifies that commit and reuses any matching already-created PR without editing its body

#### Scenario: A release push cannot be confirmed
- **WHEN** ship attempts a push and cannot verify the resulting release ref
- **THEN** it reports `branch_pushed: null` and does not create a PR; retry reads the remote ref before deciding whether to push

#### Scenario: PR lookup returns a different head or base
- **WHEN** the release branch was verified remotely but PR creation or lookup returns a PR with a different observed head or base
- **THEN** report the mismatch and do not report a successful handoff or change the PR

#### Scenario: Release branch will merge locally
- **WHEN** the project uses a local merge or the selected remote has no supported PR interface
- **THEN** the skill reports the prepared branch and does not push or open a PR
