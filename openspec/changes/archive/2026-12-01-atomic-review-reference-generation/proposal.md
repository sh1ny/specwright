# Proposal

## Why

Parallel eval builds of `sw` can read an incomplete generated review reference file while another build writes it, which caused the compilation failure in #238. This 0.44.0 batch fix supports the M9 goal of reliable native CLI evals; it adds no milestone exit criterion.

## What Changes

- Publish changed review references in one atomic replacement so builds cannot read a partially written file.
- Leave the generated file untouched when its contents match, including checkouts that use CRLF.
- Test the generator directly, without running parallel builds of `sw`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The native CLI still compiles the same brief and findings schema from the same sources.

## Impact

`cli/tool/references.dart` and its test at `cli/test/review/references_test.dart`. No changes to the generated content, command interface, or dependencies.

The linked worktree branch gate was checked by hand under the approved workaround in #258. Before scaffolding, the installed `sw` checked the clean `feat/atomic-review-reference-generation` branch, and `HEAD`, `main`, and the freshly fetched `origin/main` all pointed to `67f6ab4ff71ddf150baca49853d5fc5c803d3574`. OpenSpec resolved the code worktree as the planning root.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Scope of the fix

- **Choice:** Fix reference generation for every caller and test the generator directly.
- **Rejected:** Skip generation in the eval build fixture. It would leave the same race for other callers that build in one checkout.
- **Reversal cost:** low
- **Important:** no. This is a build-tool fix with no new public interface or settings.
- **Chosen by:** user

## Release Notes

Parallel source builds of `sw` no longer write matching review references or expose partially written references when those files change.

### Fixed

- Publish complete review references during parallel source builds of `sw`. Leave matching files alone even when checkout line endings differ, and retry temporary Windows sharing conflicts (#238).
