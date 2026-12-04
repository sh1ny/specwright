# Proposal

## Why

A checkout can put Antigravity first in its review order without the operator's approval. Before Specwright probes Antigravity, it needs to know which executable the operator trusts. This closes a release blocker for M9's configurable reviewer routes.

## What Changes

- **BREAKING:** To use `agy` as a reviewer, configure `review.routes.agy.executable` in the operator file named by `SPECWRIGHT_REVIEW_CONFIG`. The project can order the route but cannot approve it.
- Validate the operator's absolute executable path outside the reviewed workspaces before any `agy` probe. Use that resolved path for the rest of the invocation; do not search `PATH` for `agy`.
- Leave Antigravity as a host runtime, the default review order, and other routes unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `review-routes`: Require operator approval of the Antigravity executable before selection or a direct run.

## Impact

`sw review select`, `sw review run`, operator reviewer settings, and Antigravity setup documentation. No new dependency or version bump.

## Decision Making

DECISION_MAKING: important

- **Source:** setting

### S1: Scope

- **Choice:** Gate only the Antigravity reviewer route.
- **Rejected:** Change executable discovery for all reviewers; that would alter unrelated routes.
- **Reversal cost:** Low.
- **Important:** yes — changes how existing users enable a reviewer.
- **Chosen by:** user

## Release Notes

Antigravity review now requires an operator-approved executable outside the reviewed workspaces.

### Fixed

- Require `review.routes.agy.executable` in the operator config to use Antigravity as a reviewer. Specwright no longer searches `PATH` for `agy` (builds on #320).
