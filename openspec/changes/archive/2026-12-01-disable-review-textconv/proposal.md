## Why

Pre-ship review can run a configured Git text converter before the reviewer starts. It can also make the reviewer see converted output instead of the committed changes ([#286](https://github.com/sh1ny/specwright/issues/286)). This is an M9 hardening fix; it adds no milestone exit criterion.

## What Changes

- Disable Git text conversion when Specwright reads pre-ship patches and changed paths for the code repo and planning store. Keep the existing size bound and external diff protection.
- Keep Git's binary diff summaries instead of showing converted text. Leave ordinary Git commands and native reviewers' own reads unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `review-routes`: Preflight and CLI pre-ship review read patches without text conversion.

## Impact

`sw review preflight` and `sw review run`, the reviewer-route evals, and the README. No setting, dependency or version change.

## Branch gate

Checked manually under the approved #258 workaround: the clean linked checkout was already on `feat/disable-review-textconv` at `67f6ab4ff71ddf150baca49853d5fc5c803d3574`, equal to local `main` and fetched `origin/main`. The planning root resolves to the same checkout.

## Decision Making

DECISION_MAKING: important

Source: setting

### S1: Limit the fix to Specwright's pre-ship input reads

- **Choice:** Disable conversion in the preflight and pre-ship reads that Specwright owns.
- **Rejected:** Change Git configuration or how native reviewers run their own Git commands; both go beyond #286.
- **Reversal cost:** Low.
- **Important:** yes — changes the patches reviewers see.
- **Chosen by:** user.

## Release Notes

Pre-ship review uses the committed changes without running Git text converters.

### Fixed

- Pre-ship review and preflight no longer run Git text converters; binary files appear as binary diff summaries (#286).
