# Spec Delta

## ADDED Requirements

### Requirement: Design review output may mark the kind of Required Changes

A design review returning `APPROVE_WITH_CHANGES` MAY carry one `CHANGES_KIND:` line: `wording` when every Required Change only rewords the artifacts and no Critical finding is open, `design` otherwise. Validation on every route SHALL refuse a second `CHANGES_KIND:` line, any other value, or the line with another verdict, naming the problem. A missing line SHALL count as `design`. The line SHALL NOT change roadmap baseline review policy.

#### Scenario: Wording-only conditional approval
- **WHEN** a design review returns `VERDICT: APPROVE_WITH_CHANGES`, `CHANGES_APPLIED: no` and `CHANGES_KIND: wording`
- **THEN** the output validates and the review file is written

#### Scenario: Conditional approval without the line
- **WHEN** a design review returns `VERDICT: APPROVE_WITH_CHANGES` and `CHANGES_APPLIED: no` with no `CHANGES_KIND:` line
- **THEN** the output validates as before

#### Scenario: Kind on another verdict
- **WHEN** a design review on the `subagent` route returns `VERDICT: REVISE` with `CHANGES_KIND: wording`
- **THEN** `record` exits 3 with `invalid_output`, and the review file is unchanged

#### Scenario: Unknown or repeated kind
- **WHEN** a design review on a CLI route returns `CHANGES_KIND: minor`, or two `CHANGES_KIND:` lines
- **THEN** the run exits 3 with `status: invalid` and a message naming `CHANGES_KIND`, and the review file is unchanged

#### Scenario: Baseline review with the line
- **WHEN** a roadmap baseline review returns `APPROVE_WITH_CHANGES` with `CHANGES_KIND: wording`
- **THEN** it validates, and the baseline still needs the reviewer's `CHANGES_APPLIED: yes` as before
