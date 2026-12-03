# Harden branch configuration arguments

## Why

A checked-in branch prefix can reach a shell command template when an agent starts a change. Block that path before the 0.45.0 batch release. This release fix is outside the roadmap.

## What Changes

- Treat repository-derived branch gate arguments as literal values in both repo-local and store-backed workflows.
- Refuse configured prefixes with characters outside the supported set before creating branches or change files. Keep existing branch records readable.

## Capabilities

### Modified Capabilities

- `project-conventions`: validation and literal use of configured change branch names.

## Impact

The branch skill, `sw vcs change-branch`, and the branch settings documentation change. Default prefixes and recorded branch evidence keep their current behavior.

### Branch gate

The linked worktree was clean on the pre-created `bugfix/harden-branch-config-args` branch, so the installed gate reported `on_main: false`. Under the approved manual check in #258, confirmed that OpenSpec and Git resolved the same checkout, the branch tip matched local and fetched main at `3f34c4b9`, neither main had an archive for this name, and no competing change branch was found. The requested `bugfix/` branch differs from the gate's `feat/` fallback. No branch was created or moved during the check.

## Decision Making

DECISION_MAKING: important
Source: setting

### S1: Scope the fix to branch arguments

- **Choice:** Require literal arguments and restrict configured prefixes without changing how existing branch records are read.
- **Rejected:** Rely only on the agent to pass every Git-valid configured prefix literally.
- **Reversal cost:** medium. The accepted settings become part of the public contract.
- **Important:** yes, changes which configured prefixes are accepted.
- **Chosen by:** user.

## Release Notes

The branch gate now treats repository configuration as data and rejects unsafe change branch prefixes before creating a branch.

### Fixed

- Pass branch gate values as literal arguments and refuse unsupported characters in configured prefixes. Existing branch records remain readable. (#321)
