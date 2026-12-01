## REMOVED Requirements

### Requirement: sw pr snapshot and sw pr reply keep the scripts' contracts
**Reason:** Neither command runs through a shim, and matching script bytes is no longer the output contract.
**Migration:** Use the direct commands described by "sw pr snapshot and sw pr reply have native output contracts".

## ADDED Requirements

### Requirement: sw pr snapshot and sw pr reply have native output contracts
Call `sw pr snapshot` and `sw pr reply` directly. Snapshot SHALL report PR state as JSON, item details with `--full`, and wake documents with `--wait`. Its `reviewer_config` SHALL be the SHA-256 digest of the format 2 config bytes. Relayed evaluator diagnostics SHALL keep the `reviewers.py:` prefix; their wording may change. Reply SHALL report actions on stdout and preserve handled markers, revision checks, reactions, resolutions and failure exit statuses.

#### Scenario: Snapshot outcomes are covered on the native binary
- **WHEN** the native fixtures exercise a regular snapshot, `--full`, or a `--wait` wake on Linux, Windows or macOS
- **THEN** each exits 0: a regular snapshot gives the PR number and head OID, `--full` gives the item's kind and full body, and `--wait` gives the wake reason and snapshot; a regular snapshot with a reviewer config identifies it by the SHA-256 of its format 2 bytes

#### Scenario: Stale revision posts nothing
- **WHEN** `sw pr reply 12 thread <t> <r> body.md --resolve --react +1 --rev 900@2026-11-01T10:00:00Z` runs and the thread's revision is now `901@2026-11-02T09:00:00Z`
- **THEN** the exit status is 5, stderr says `judged 900@2026-11-01T10:00:00Z, now 901@2026-11-02T09:00:00Z`, and nothing was posted, resolved or reacted to

#### Scenario: Removed reviewer flag
- **WHEN** `sw pr snapshot 12 --reviewer bot:review:600` runs
- **THEN** it exits 2 naming `--reviewer-config`, before any `gh` call

#### Scenario: Reviewer config cannot be parsed
- **WHEN** `sw pr snapshot 12 --reviewer-config cfg.json` runs with malformed JSON in `cfg.json`
- **THEN** it exits 2 before any `gh` call, with no snapshot and a stderr line prefixed `reviewers.py:`

## MODIFIED Requirements

### Requirement: Fixed snapshot defects are exceptions to the scripts' contract
The three requirements below override the native snapshot contract and "PR snapshots and replies run in the project's sw" wherever they differ, for `sw pr snapshot` only. Unaffected outcomes SHALL still follow both contracts. The frozen oracle records remain evidence for workflow outcomes, not a byte-for-byte output contract.

#### Scenario: A fixed case differs from its record
- **WHEN** the parity eval runs a case whose output one of these fixes changes
- **THEN** that case is listed as a difference and its new outcome is asserted by its own test, while the frozen record is left unchanged

#### Scenario: An unaffected case still matches its record
- **WHEN** the parity eval runs any other snapshot case
- **THEN** it compares the exit status, parsed JSON where present, and applicable diagnostics against the frozen record, accounting for the format 2 digest and the diagnostic-prefix contract
