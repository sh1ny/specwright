# Proposal

## Why

A commit with a Specwright change marker can still count as an archive or local merge based on its subject alone. This fix blocks the 0.45.0 batch until the pre-ship and release readers require role evidence for marked commits, supporting M9's configurable commit conventions and release exit criteria.

## What Changes

- Require `Specwright-Archive` to carry a prior-head pre-ship review forward on an archive marked with any of `Specwright-Change`, `Specwright-Archive` or `Specwright-Merge`.
- Require `Specwright-Merge` for the same kind of marked commit to count as local merge evidence in store-backed release notes.
- Keep legacy subjects working when none of those markers is present, including on commits that carry only identity trailers. Leave the commit writers and other readers unchanged.

## Capabilities

### Modified Capabilities

- `preship-review`: Require role evidence before reusing a review for the head before an archive.
- `releases`: Require role evidence before including a store archive based on a local merge.

## Impact

`sw review gate`, `sw review archive-only` and store-backed release note selection change. No settings, dependencies or version files change.

The branch gate was checked by hand under the linked-worktree workaround in #258. The assigned `bugfix/require-role-evidence-trailers` branch was clean and at the same commit as local and fetched `main`, `3f34c4b9`. The change was absent from active changes and main's archive. The gate could not create the branch from a checkout already on the assigned branch.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Limit this fix to pre-ship and release evidence

- **Choice:** Change only the two evidence readers and retain the commit writers.
- **Rejected:** Change the writers to require new trailers on commits that use the legacy subject format. That widens the change beyond the two readers.
- **Reversal cost:** Low.
- **Important:** Yes. Defines which workflows change for users.
- **Chosen by:** user.

## Release Notes

Pre-ship review and store-backed release notes now require the archive or merge trailer when a commit already carries a Specwright change, archive or merge trailer.

### Fixed

- Keep subject-based archive and merge evidence for legacy commits, including commits with only identity trailers, without letting it substitute for missing role evidence on marked commits (#171).
