## MODIFIED Requirements

### Requirement: Close offers untagged releases
With releases enabled in per-change mode, roadmap **close** SHALL list the versions `sw release untagged` lists (run fenced with the run login; a version is published when its tag is on origin, or with no origin remote a local tag), and offer to publish them oldest first. It SHALL NOT publish without the user's yes, and a refused or failed publish SHALL NOT block the close. In batch mode close SHALL do no release lookup and add no pending release decision.

#### Scenario: Versions left untagged
- **WHEN** close runs, `v0.5.0` is the latest tag on origin and main's version history reads 0.5.0, 0.5.1, 0.6.0 with no tag on origin for the last two
- **THEN** close lists 0.5.1 and 0.6.0 and offers to publish them in that order

#### Scenario: Everything tagged
- **WHEN** every version since the latest published tag has its tag on origin, and no local tag is missing from origin
- **THEN** close offers no release

#### Scenario: No tag yet
- **WHEN** close runs in a project with no tag on origin and none locally, and main's version is 0.3.0
- **THEN** close offers to publish 0.3.0 only

#### Scenario: User declines
- **WHEN** close offers 0.6.0 and the user declines
- **THEN** no tag is created and close continues with the milestone move

#### Scenario: Releases disabled
- **WHEN** `release.enabled` is false
- **THEN** close lists no versions and offers no release

#### Scenario: Batch mode in interactive or autonomous close
- **WHEN** releases are enabled in batch mode, main carries an untagged version and close runs in any decision mode
- **THEN** close lists no versions, makes no release offer and writes no pending release decision

### Requirement: Autonomy never passes a gate meant for the owner
In any mode the agent SHALL NOT supply the owner's agreement itself. Without the owner's explicit agreement it SHALL NOT:
- mark a user-verified exit criterion passed;
- write a `Split agreed` line;
- apply an amendment to an agreed split;
- enable a pack;
- publish a release.

In `autonomous` mode each such item SHALL be a row awaiting the owner, and the run SHALL go on where the step allows. A step that stops before its branch exists SHALL write nothing and report the item. Batch mode has no release step and creates no pending release row.

#### Scenario: Autonomous close with an agreed split and an amendment
- **WHEN** autonomous close promotes a Next with a `Split agreed` line and the milestone suggests dropping one of its changes
- **THEN** the agreed changes are promoted unchanged and in order, and the suggested drop is recorded as a row awaiting the owner

#### Scenario: Autonomous close with an unagreed listing
- **WHEN** autonomous close promotes a Next that lists changes without a `Split agreed` line
- **THEN** the listed changes are promoted in their order, an agent row records that choice, and the new Next is a paragraph with no `Split agreed` line

#### Scenario: Autonomous close with an unverified user criterion
- **WHEN** autonomous close reaches a user-verified exit criterion with no recorded result
- **THEN** close stops before it creates `docs/close-<milestone>`: no branch is created, no file is written and main stays clean, the milestone stays in Now, and the run's report lists the criterion as unverified; the next close walks the criteria again and finds it

#### Scenario: Owner agrees in an interactive run
- **WHEN** init runs in `important` mode, offers `gamedev` for a found `project.godot`, and the user answers yes
- **THEN** `gamedev` is added under `packs:` in `openspec/specwright.yaml`, as the owner agreed it

#### Scenario: Autonomous close with untagged versions
- **WHEN** autonomous close in per-change mode finds versions with no tag on origin and `release.enabled` is true
- **THEN** nothing is published, and the versions are listed as a row awaiting the owner

#### Scenario: Autonomous batch close with untagged versions
- **WHEN** autonomous close runs with batch releases enabled and main has untagged versions
- **THEN** nothing is published and close writes no pending release row
