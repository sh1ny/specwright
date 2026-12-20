# Spec Delta

## MODIFIED Requirements

### Requirement: Unresolved design review reaches an owner checkpoint

FULL change-design review SHALL pause at `review.design_max_rounds` validated rounds in the current scope while the result is `REVISE` or `APPROVE_WITH_CHANGES` with `CHANGES_APPLIED: no`, except one confirmation run. The setting SHALL be a positive integer, default 3. The author SHALL show the current open findings or Required Changes and repairs to date. Finding count SHALL NOT decide whether to stop or pass. A passing reviewer result SHALL continue under the existing verdict rules.

#### Scenario: Unresolved third round
- **WHEN** the default applies and the third validated review remains `REVISE`, even if the finding count did not change
- **THEN** the author hands off the open findings and repairs to the owner; no further review starts without the owner's choice or an owner-raised limit above the current round, and the verdict remains `REVISE`

#### Scenario: Configured round and conditional approval
- **WHEN** a configured checkpoint is reached with `APPROVE_WITH_CHANGES` and `CHANGES_APPLIED: no`, and the result is not marked `CHANGES_KIND: wording` or its run was itself a confirmation
- **THEN** the author hands off the Required Changes and does not treat the conditional result as a pass

## ADDED Requirements

### Requirement: A wording-only conditional approval gets one confirmation run

A result of `APPROVE_WITH_CHANGES` with `CHANGES_APPLIED: no` and `CHANGES_KIND: wording` SHALL NOT stop at the owner checkpoint unless the run that wrote it confirmed such a result. A run after a recorded owner choice is a full review, never a confirmation. A confirmation SHALL count as a round and inherit the scoped-pass handoff of the run it confirms. `design-step` SHALL report `confirmation: true` while one is due. Edits beyond the Required Changes SHALL still void the verdict.

#### Scenario: Wording-only Required Changes at the limit
- **WHEN** the default limit applies, the first two validated rounds are `REVISE`, and the third is a wording-only result
- **THEN** `design-step` reports status `review`, round 3 and `confirmation: true`; a fourth run that returns `CHANGES_APPLIED: yes` is recorded and the review passes without an owner choice

#### Scenario: Failed confirmation at the limit
- **WHEN** that fourth run returns a wording-only result again, or `REVISE`
- **THEN** `design-step` reports `owner_checkpoint` at round 4, a new review is refused with `owner_checkpoint`, and the recorded verdict is unchanged

#### Scenario: Raising the limit after a failed confirmation
- **WHEN** the failed confirmation stopped at round 4 under limit 3, and the owner raises the limit to 4, or to 5
- **THEN** `design-step` reports `owner_checkpoint` at limit 4 and `review` at limit 5

#### Scenario: Design changes at the limit
- **WHEN** the third validated round is `APPROVE_WITH_CHANGES` with `CHANGES_APPLIED: no` and `CHANGES_KIND: design`, or with no `CHANGES_KIND:` line
- **THEN** `design-step` reports `owner_checkpoint` at round 3, as for `REVISE`

#### Scenario: Wording-only result of a scoped pass
- **WHEN** the owner chose `scoped-pass` and the full review that follows returns a wording-only result
- **THEN** `design-step` reports `review` with `confirmation: true`, and the next run may record `CHANGES_APPLIED: yes`; if it leaves the review unresolved, `design-step` reports `owner_checkpoint`

#### Scenario: Scoped pass with a raised limit
- **WHEN** at limit 3 the owner chose `scoped-pass` at round 3 and raised the limit to 6, either before the full review of round 4 or between it and the confirmation of round 5, round 4 is a wording-only result and round 5 returns `REVISE`
- **THEN** `design-step` reports `owner_checkpoint` at round 5, and a new review is refused with `owner_checkpoint`

#### Scenario: Confirmation landing on the limit
- **WHEN** the limit is 3, round 2 is a wording-only result and round 3 returns a wording-only result again
- **THEN** `design-step` reports `review` with `confirmation: true` after round 2 and `owner_checkpoint` after round 3

#### Scenario: Run right after an owner choice
- **WHEN** the owner recorded `scoped-pass` or `scope-change` at a checkpoint and the next result sets `CHANGES_APPLIED: yes`
- **THEN** the result is refused as before: the run after a recorded choice is a full review, `design-step` does not report `confirmation` before it, and when that full review returns a wording-only result it is not recorded as a confirmation, so `design-step` then reports `review` with `confirmation: true`

#### Scenario: Design edited beyond the Required Changes
- **WHEN** `design-step` reports `confirmation: true` at round 3 under the default limit, the author edits the design outside the Required Changes and the proposal's `## Release Notes`, and the full review of round 4 returns a wording-only result
- **THEN** the author requested a full review, not a confirmation, and `design-step` reports `owner_checkpoint` at round 4, because round 4 still counts as the confirmation of round 3

#### Scenario: Review written before this change
- **WHEN** `review.md` holds an `APPROVE_WITH_CHANGES` result with `CHANGES_APPLIED: no` and no `CHANGES_KIND:` line at round 3 under the default limit, with or without a progress record
- **THEN** `design-step` reports `owner_checkpoint`, as before this change

#### Scenario: Progress record without the confirmation field
- **WHEN** `review.md` holds a wording-only result at round 3 under the default limit and a progress record that has no confirmation field
- **THEN** the record is read without error, its last run counts as not a confirmation, and `design-step` reports `review` with `confirmation: true`
