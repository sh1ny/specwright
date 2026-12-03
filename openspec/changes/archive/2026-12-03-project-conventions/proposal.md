# Project conventions

## Why

M9, Adoption and configuration, requires projects to choose their branch prefixes, commit subjects and version scheme without editing the installed skills. Issue [#171](https://github.com/sh1ny/specwright/issues/171) tracks the fixed conventions that prevent this.

## What Changes

- Let a project map change-name keywords to branch prefixes, including prefixes with more than one path segment, and choose a fallback.
- Let a project set its commit subject format and length limit. Use Git trailers as task, archive and local merge evidence for custom subjects. Keep reading the existing evidence.
- Let a project select a release version scheme that supports pre-releases or calendar versions. Keep the version of the installed Specwright binary independent of the project's release version.
- Clarify that generated trailers go before any user trailers; a co-author is not required.

## Capabilities

### New Capabilities

- `project-conventions`: settings for generated change branch names and commit subjects.

### Modified Capabilities

- `task-commits`: configured fitting and trailer evidence for custom task and group subjects.
- `change-finish`: archive and local merge evidence independent of custom subjects.
- `preship-review`: archive-only gate support for custom subjects.
- `releases`: version schemes and proof for notes about changes in a separate planning store.
- `planning-stores`: recorded branch and merge evidence for roadmap status.

## Impact

The branch, commit, finish, review, roadmap, PR and release workflows must agree on the conventions that they share. Update the settings template, install prompt and tests. Do not change reviewer routes, merge authorization, installation version handling or release policy as part of this change.

### Baseline on main

PR [#320](https://github.com/sh1ny/specwright/pull/320) added reviewer settings and left these conventions unchanged. The native commit command already reads `Specwright-Task` trailers for group commits, and finish can recognize an archive on main by its directory. Release version-file matching and tag spelling are already configurable. This change uses those facilities rather than replacing them.

### Branch gate

Orca created `feat/project-conventions` at `2b8edc07` before planning. The installed branch gate refused it as not on main. The approved manual check confirmed that the tree was clean, the planning root and code checkout were the same repo, local and fetched main both pointed at `2b8edc07`, and neither main archived this name. The branch already had the gate's default prefix for `project-conventions`. No branch was created or moved by the gate.

## Decision Making

DECISION_MAKING: important
Source: setting

### S1: Preserve defaults and older evidence

- **Choice:** Projects that omit the new keys keep their existing branches, commit messages, gates and version handling. History written under the default conventions still counts.
- **Rejected:** Change the built-in subject or version format and require projects to migrate existing history.
- **Reversal cost:** high. Projects already use these names and messages in Git.
- **Important:** yes, binds future changes and affects existing projects.
- **Chosen by:** user

### S2: Limit the change to workflow conventions

- **Choice:** Add the settings and their readers. Do not change release destinations, reviewer integrations or authorization.
- **Rejected:** Add new release transports, a custom executable formatter or policy settings unrelated to issue #171.
- **Reversal cost:** medium. A wider contract would be harder to remove once installed in other projects.
- **Important:** yes, defines the settings and workflow scope.
- **Chosen by:** agent. The owner delegated important choices within this change.

## Release Notes

Set conventions for change branches, commit subjects and release versions in `openspec/specwright.yaml`. Projects that do not set these options keep the existing behavior.

### Added

- Configure branch prefixes, commit subject format and length, and the project's release version scheme. (#171)

### Changed

- Put generated trailers before any user trailers without requiring a co-author. With custom subjects, task, archive and local merge checks use Git trailers rather than guessing from the subject.
