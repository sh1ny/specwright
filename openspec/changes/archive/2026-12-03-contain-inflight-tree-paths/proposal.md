# Proposal

## Why

A workflow update must be able to read a change from a Git branch without writing outside its validation directory. This fix blocks the M9 release and advances the exit criterion that all M9 changes are archived and released.

## What Changes

- Reject unsafe branch tree paths before extracting files. On Windows, reject names that Windows interprets as something other than ordinary file or directory names.
- Refuse the update with the affected change, branch, and path. Keep the existing branch selection and validation rules.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `install-update`: Keep branch extraction inside the validation directory and report unsafe paths as validation failures.

## Impact

`sw update` only. No settings, dependencies, interface changes, or version bump.

Branch gate checked manually (#258): the assigned branch was clean and pointed to `3f34c4b9`, the fetched `main` tip, with no change of the same name already archived.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Limit the fix to branch extraction

- **Choice:** Validate branch tree names and resolved destinations. Leave ref discovery and working-tree validation unchanged.
- **Rejected:** Change which branches the update considers; that would bypass validation of valid changes.
- **Reversal cost:** Low.
- **Important:** Yes; sets the user-visible scope.
- **Chosen by:** user

## Release Notes

Workflow updates now refuse unsafe paths while validating changes on Git branches.

### Fixed

- Keep files read from Git branches inside the update's validation directory, including on Windows.
