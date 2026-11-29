# Proposal

## Why

The Linux ARM64 CLI jobs fail when the updater tries to execute a copied `sw` while another process still holds its write descriptor. This blocks the M9 Antigravity harness change (#264, PR #267) from meeting its CI criterion.

## What Changes

- Prepare updater test executables through the shared fixture helper so the writer cannot overlap a version check.
- Fix the executable staging step for `sw update sw-install --build`. Keep the source binary, version check, notice placement, cleanup, and command interface unchanged.
- Verify the writer lifecycle without sleeps or retries, and require the Linux ARM64 job to pass.
- Stop without placing the build or notice if the running Linux installer is replaced before its copy can complete.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `install-update`: report a source-build file operation failure if the running Linux installer has been replaced; never start the replacement to copy the build.
- `native-cli`: allow only the existing Linux source-build staging self-launch, `/proc/self/exe __copy-executable SOURCE TARGET`. Guard its platform, site, command and destination without changing any other launch permissions.

## Impact

Updater fixtures and the source-build executable staging path. Tagged downloads and the general process launcher are out of scope.

Patch release: `0.41.1`.

The worktree already held the change branch, so the clean-main branch gate refused to create it. The manual gate confirmed that the clean `bugfix/fix-updater-etxtbsy` branch, `main`, and fetched `origin/main` all pointed to `b1a749b95e0f953f95548d65b34f0b5038630b8e`. OpenSpec resolved to the same checkout, with no live or archived change of this name. The pinned `sw` 0.41.0 (interface 3) came from the matching Windows CI build and was installed only in this worktree.

## Decision Making

DECISION_MAKING: important

Source: setting

### S1: Include source-build executable staging

- **Choice:** Fix the shared test fixture and the production staging copy shown in the failed job.
- **Rejected:** Change the test fixture alone and leave the failing production staging path untouched.
- **Reversal cost:** Low.
- **Important:** Yes, production scope and observable failure behavior.
- **Chosen by:** user (item 139, e4378).

## Release Notes

Fix a Linux race that could prevent `sw update sw-install --build` from running the staged executable.

### Fixed

- Wait for the staged executable's writer to release the file before checking the build on Linux (#267).
- If Linux source-build staging detects that the running `sw` was replaced, stop without placing the build or notice. Start again with the current `sw` (#272).
