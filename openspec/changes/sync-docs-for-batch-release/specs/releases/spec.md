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
