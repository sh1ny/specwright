# Proposal

## Why

The first batch release is blocked by documentation that disagrees with the commands and by a local-finish instruction that could publish without approval. This off-milestone change fixes the release blockers and the related internal wording reported in the documentation audit.

## What Changes

- Explain the switch to batch mode, how the prepared branch reaches main, which store ref supplies archives, and which publication and notes outcomes to expect.
- Keep local finish from publishing on its own. Ask for explicit publication approval after the user pushes main; retain automatic per-change publication after a PR merge.
- Show the native command names, release subcommands and applicable options in CLI usage and argument diagnostics.
- Check the selected download before asking `sw update` to install agent definitions it cannot supply. Document supported installation and removal, default-branch settle policy, and store remote selection.
- Correct contributor guidance, qualify historical release and merge-policy ADRs, and remove project and account names from examples.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-finish`: separate the local approval path from automatic publication after a PR merge.
- `install-update`: check requested agent kinds against the selected download and document what uninstall can remove.
- `native-cli`: name the available release commands and native invocations in usage output.
- `releases`: state the serial batch handoff and distinguish a verified partial-publication retry from a first publication.

## Impact

README, CONTRIBUTING, release and finish skill text, usage and argument diagnostics in `sw`, and their focused tests. Update historical ADR wording and example identities without changing decisions or identity policy. No new settings, parser changes, version bump or publication.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Treat the implementation as authoritative except after a local merge

- **Choice:** Document existing behavior, but make local finish wait for the user's explicit publication approval after main is pushed.
- **Rejected:** Change release code to match stale docs or weaken the local-finish promise; neither is needed to correct the documented workflow.
- **Reversal cost:** Medium; an unintended public tag cannot be retracted by Specwright.
- **Important:** yes; changes an external publication decision.
- **Chosen by:** user

### S2: Keep the install prompt compatible with published releases

- **Choice:** Check requested agent kinds against the downloaded tree and tell users to choose a supporting ref when the current one lacks Antigravity.
- **Rejected:** Require an unpublished release, silently switch refs or silently omit the requested agent target.
- **Reversal cost:** Low; the selection flow changes, not the installer or its journal.
- **Important:** yes; changes the user's install path.
- **Chosen by:** user

### S3: Prepare for a later batch, not a release in this change

- **Choice:** Leave version files alone, record proposal notes, and explain the transition without a project-specific example.
- **Rejected:** Bump a version here or backfill unpublished versions; this is a change PR, not a batch release PR.
- **Reversal cost:** Low; release preparation remains separate.
- **Important:** yes; affects the public release workflow.
- **Chosen by:** user

### S4: Correct historical documentation without revising decisions

- **Choice:** Add scope and cross-references to the affected ADRs, document the existing settle policy, and use generic project and account examples.
- **Rejected:** Make new decisions or remove the examples entirely; the correction changes neither the policy nor the examples' technical point.
- **Reversal cost:** Low; wording and links only.
- **Important:** no.
- **Chosen by:** user

## Release Notes

The release guide now explains how to move to batch releases, get a prepared release onto main, and publish it. Local finish no longer has conflicting publication instructions.

### Fixed

- Ask for approval before publishing a version from a local merge, even when auto-publish is enabled.
- Show the available `sw release` commands and options and point argument errors to `sw vcs` and `sw as`.
- Stop the install prompt before installing an agent target that the selected release does not provide.
- Use the README install prompt instead of copying files by hand. It installs the matching `sw` and puts the schema and config in the right planning root.
- Keep shared planning files on uninstall and stop removal while required update or pack cleanup is pending.
- Explain which version and store ref to use when preparing a batch, how to land the release branch, and when it is safe to retry publication.
- Explain that the default branch sets the PR quiet window and that changing `pr.settle` on a PR counts as a merge policy change.
