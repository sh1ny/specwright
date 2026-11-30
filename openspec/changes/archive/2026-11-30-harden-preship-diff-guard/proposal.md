# Proposal

## Why

The `sw` pre-ship size check and review should ignore Git's external diff drivers. This is an off-milestone follow-up to the M9 Antigravity work in PR #267. It does not add a roadmap item.

## What Changes

- Restore the external diff guard for the pre-ship patches and changed-file list that `sw` reads.
- Keep Git text conversion, Antigravity native reads, base-ref handling and changed-path errors unchanged.
- Test an ordinary review with external diff configuration and a combined diff that exceeds the size limit.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `review-routes`: Define how Specwright reads pre-ship diffs and applies the size limit.

## Impact

`sw review preflight` and `sw review run`, the review route tests, and the README's pre-ship entry. No new settings or dependencies. This work stays local. Skip GitHub reviewers, ship and watch.

The standard branch gate requires a clean main checkout. Orca had already created `feat/harden-preship-diff-guard`. Before scaffolding, the manual check confirmed a clean tree and the same commit, `7b4750d3`, at the worktree head, `main` and `origin/main`.

## Decision Making

DECISION_MAKING: important
Source: setting

### S1: Review input scope

- Choice: Restore only the two external diff guard switches removed in PR #267.
- Rejected: Expand the policy to text conversion or native reviewer reads, or change other Git read behavior. None is needed to restore the prior guard.
- Reversal cost: low.
- Important: yes. It bounds the user-visible behavior change.
- Chosen by: user.

## Release Notes

`sw` ignores external diff drivers when it measures and reads pre-ship changes.

### Fixed

- Disable external diff drivers for pre-ship diff reads in `sw` (#267).
