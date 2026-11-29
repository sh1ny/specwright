# Proposal

## Why

The PR transport eval gave credential lookup and the Git read the same 0.3-second allowance. The Windows CI failure occurred in `gh auth`, before the remote read that the eval was meant to exercise. This is an M9 test-stability fix outside the milestone exit criteria.

## What Changes

- Trigger transport timeouts only after the test's target subprocess is ready. Check authentication order, the reported failure and process termination.
- Check that local Git and jj planning calls stay unbounded without making them sleep past a network deadline.

## Capabilities

No capability requirements change. The change opts out of spec deltas.

## Impact

Only the PR transport tests and their test support change. No CLI, dependency, setting, or version changes.

The branch gate was checked manually because the isolated worktree was already on the correctly named change branch and main was checked out elsewhere. The local `sw` bootstrap reported version 0.41.0 and interface 3. The worktree was clean, the planning root was repo-local, and the branch, local main and freshly fetched `origin/main` pointed to the same commit before scaffolding.

## Decision Making

DECISION_MAKING: important
Source: setting

- **S1: Scope.** Choice: fix the three elapsed-time tests in the transport module without changing production or the product contract. Rejected: change production to add a test hook, raise the deadlines, or add retries. Reversal cost: low. Important: no. Chosen by: user.
- **S2: Milestone.** Choice: M9 test stability, outside the exit criteria. Rejected: add or reassign a milestone criterion. Reversal cost: low. Important: no. Chosen by: user.

## Release Notes

The PR transport regression tests no longer depend on subprocess startup speed.

### Fixed

- Trigger the network timeout tests after the Git read starts, so slow credential lookup cannot cause a false failure.
