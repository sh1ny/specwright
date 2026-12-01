## Why

Five requirements still describe retired workflow scripts rather than the native CLI. This change advances M9's agent-verified exit criterion that the main specs name `sw` commands instead of retired scripts.

## What Changes

- Describe the printed jj and GitButler archive undo steps, including branch and path guards (#247, #248).
- State the native PR snapshot and reply contract, retaining the reviewer-config digest and diagnostic prefix (#246).
- Use real mapped paths for the changed-path runner examples (#245).
- Keep the native undo planner's no-network guarantee and remove the retired-script scan (#244).

## Capabilities

### Modified Capabilities

- `vcs-backends`
- `pr-script-runtime`
- `eval-runner`
- `change-finish`

## Impact

Specification text only. No runtime, CLI interface, settings, test, or version changes.

## Decision Making

DECISION_MAKING: important
Source: setting

### S1: Align the five requirements with the native workflow

- **Choice:** Document the existing native behavior for #244–#248; leave historical references outside these requirements alone.
- **Rejected:** Change the runtime to match the retired script contracts, or sweep unrelated history.
- **Reversal cost:** low
- **Important:** yes — records the workflow contract for future changes
- **Chosen by:** user

## Branch gate

Manual check approved under #258. The linked worktree was clean on the assigned `feat/align-native-workflow-specs` branch. Its tip, local `main`, and freshly fetched `origin/main` were all `67f6ab4ff71ddf150baca49853d5fc5c803d3574`. OpenSpec resolved this checkout as the planning root; no active or archived change used this name.

## Release Notes

Specification-only change. No user-visible behavior changed; omit from batch release notes.

### Fixed

- Corrected five workflow requirements to describe the existing native commands (#244, #245, #246, #247, #248).
