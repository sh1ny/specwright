# Spec Delta

## ADDED Requirements

### Requirement: The reviewer workflow reads the configured round limits

`sw review limits` SHALL read `review.max_preship_rounds` and `review.max_revise_rounds` and return them under `max_preship_rounds` and `max_revise_rounds` in one JSON response. A missing setting SHALL default to 2. A value that is not a positive YAML integer SHALL return exit 1 with `bad_settings` naming the key.

#### Scenario: Round limits unset
- **WHEN** neither setting is present
- **THEN** `sw review limits` returns 2 for both limits

#### Scenario: Round limits customized
- **WHEN** `review.max_preship_rounds` is 4 and `review.max_revise_rounds` is 1
- **THEN** `sw review limits` returns 4 and 1, respectively

#### Scenario: Round limit has the wrong type or value
- **WHEN** either setting is null, a boolean, a float, a quoted string, zero or negative
- **THEN** `sw review limits` exits 1 with `bad_settings` naming that setting

## MODIFIED Requirements

### Requirement: A passing review is recorded per head
A pre-ship review SHALL pass when it validates and every P0 or P1 finding in it is waived by the user. The review SHALL be recorded for the exact head it reviewed (both heads when store-backed). A later commit, other than the change's archive commit, SHALL leave the new head without a pass.

#### Scenario: Clean review
- **WHEN** a pre-ship review of head `abc123` returns only P2 and P3 findings
- **THEN** a pass is recorded for `abc123`

#### Scenario: Blocking finding
- **WHEN** a pre-ship review returns a routine P1 finding below the cap
- **THEN** no pass is recorded, and the agent starts the fix round without asking whether to fix or waive

#### Scenario: Fix after a blocking finding
- **WHEN** the agent commits a fix for a P1 finding on top of the reviewed head
- **THEN** the commit's subject is `<type>(<change>): address pre-ship review` with a `Preship-Round: 1` trailer, and the new head has no pass until a new pre-ship review of it passes

#### Scenario: Pre-ship fixes do not use up PR fix rounds
- **WHEN** a change has two `address pre-ship review` commits and its first PR feedback pass starts
- **THEN** that pass is PR fix round 1

### Requirement: Repeated blocking reviews escalate
Count pre-ship fix rounds from `Preship-Round:` trailers in either repo. Before starting a round, compare that count with `review.max_preship_rounds`. At or above the cap with any unwaived P0/P1, list open blockers and ask the user to authorize another round, waive or stop. Every fix or amendment commit in the same round, in either repo, SHALL carry `Preship-Round: <n+1>`, with `n` read once before the first commit. A malformed cap MUST stop the review workflow.

#### Scenario: Blocked after the second round
- **WHEN** the cap is unset, the branch has a commit with `Preship-Round: 2` and the next review returns a P1 finding
- **THEN** no further fix is committed and the user is asked, with the open findings listed

#### Scenario: New session after two rounds
- **WHEN** the default cap is active, local review records were lost, the branch has `Preship-Round: 2`, and a fresh review returns a P1
- **THEN** the user is asked and no third round is committed without their approval

#### Scenario: New session after reaching the configured cap
- **WHEN** `review.max_preship_rounds` is 4, local records were lost, the branch has `Preship-Round: 4`, and a fresh review returns a P1
- **THEN** the user is asked and no fifth round is committed without their approval

#### Scenario: Spec-only fix round
- **WHEN** a P1 is resolved solely by amending spec wording
- **THEN** the amendment commit's `Preship-Round:` trailer counts toward the next cap check

#### Scenario: Code and spec commits in the same round
- **WHEN** one round commits a code fix and a clarification amendment
- **THEN** both commits carry the same `Preship-Round:` value and `sw review rounds` afterwards returns that value

#### Scenario: Bad cap configuration
- **WHEN** `review.max_preship_rounds` is `0`, negative, fractional or not an integer
- **THEN** the workflow stops and names `review.max_preship_rounds` without substituting the default

### Requirement: Spec findings are clarifications or behaviour changes
A finding concerning a requirement or scenario SHALL be classed as a clarification (one reading fits every other scenario, and the code and tests already match it) or a behaviour change (the edit permits different behaviour). The agent MAY amend a clarification itself. It SHALL obtain the user's decision on every behaviour-change finding it is addressing before committing any fix or amendment for that round.

#### Scenario: Contradictory wording
- **WHEN** a finding says a scenario's THEN contradicts another scenario, and the tests already assert the reading that fits both
- **THEN** the agent commits the edit as `<type>(<change>): amend specs` and runs a new pre-ship review

#### Scenario: Edit would change behaviour
- **WHEN** a round has both a code finding and a proposed behaviour change
- **THEN** the agent asks the user whether to change the behaviour or the code, and does not commit the code fix or change the spec before the answer

#### Scenario: Approved behaviour change
- **WHEN** the user approves a behaviour change to a spec in a FULL-tier change
- **THEN** the amendment follows the drift rule: an `amend specs` commit, a new design review, test and code updates, then a new pre-ship review
