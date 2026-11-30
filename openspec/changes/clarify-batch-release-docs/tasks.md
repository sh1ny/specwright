# Tasks

## Test map

No delta scenarios. Verify the docs against existing behavior; add no tests.

## 1. Correct release guidance

- [ ] 1.1 Explain tracking ref refresh for Git and jj stores. Smoke-test the explicit Git refspec against a colocated jj store.
- [ ] 1.2 Document the store login and ambient mode. Check the Git fetch login precedence and run the jj refresh through the fence for a GitHub remote.
- [ ] 1.3 Explain batch history selection in the README and release skill. Compare with the first-batch, remote-only tag, and highest-version fixtures.
- [ ] 1.4 Separate the per-change commit check from the rebase refusal. Compare with the release shape and settings code; run the existing release skill checks.
- [ ] 1.5 Validate the proposal's Release Notes without changing any version files.

## Workflow follow-up

- File the ADR and sealed attachment guidance separately; do not edit those docs here.
- Run a scoped pre-ship review. Ship and archive on the PR branch. Do not merge.
