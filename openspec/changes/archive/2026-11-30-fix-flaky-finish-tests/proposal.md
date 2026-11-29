# Proposal

## Why

Two finish/undo tests failed on unrelated PRs. The Windows test's 30-second timeout fired before the planner returned `not_a_repo`; the Linux ARM64 fixture's archive commit failed before the staged-gitlink check and reported neither its exit code nor stdout. This is standalone maintenance (item 175), outside the roadmap milestones and exit criteria.

## What Changes

- Isolate the undo test repositories, subprocess environment, and VCS configuration. Check that the archive fixture staged its changes before committing and show full command diagnostics when setup fails.
- Make the jj planner's UTF-8 fileset limit case finish before its fixture is removed. Keep the real command-line boundary and the existing undo outcomes under test.

## Capabilities

No product behavior changes. No spec deltas.

## Impact

Finish/undo tests and their fixture support only. No production code, dependency, CLI, or setting changes. No version bump, tag, or release while releases are paused (owner decision, item 159).

Manual branch gate: OpenSpec resolved the existing worktree as the repo-local planning root. The regular branch gate refused its already-created `bugfix/fix-flaky-finish-tests` branch. Before scaffolding, the branch was clean and at verified `origin/main` (`ed76fc06`), with no active or archived change of the same name. The worktree-local `sw` was bootstrapped from checksum-verified Windows CI output and reported 0.41.1, interface 3. Local `main` was left untouched.

## Decision Making

DECISION_MAKING: important
Source: setting

- **S1: Scope.** Choice: fix the test fixtures without changing finish/undo production behavior. Proceed without claiming the exact Linux trigger; record the demonstrated setup failure modes. Rejected: widen the production scope or wait for a reproducing Linux runner. Reversal cost: low. Important: yes (historical Linux evidence is incomplete). Chosen by: user.
- **S2: Milestone.** Choice: standalone maintenance. Rejected: attach the change to M9 or add an exit criterion. Reversal cost: low. Important: no. Chosen by: user.
- **S3: Releases.** Choice: retain the existing version and publish no release or tag. Rejected: version bump and release for this maintenance fix. Reversal cost: low. Important: yes (release policy). Chosen by: user.

## Release Notes

Finish and undo regression tests use private repositories and wait for fixture commands before cleanup.

### Fixed

- Keep the UTF-8 fileset limit and staged gitlink tests independent of runner configuration and report both command streams when fixture setup fails.
