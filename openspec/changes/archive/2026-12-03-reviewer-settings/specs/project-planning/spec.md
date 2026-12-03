# Spec Delta

## MODIFIED Requirements

### Requirement: Baseline review rounds follow the schema's escalation rule
The baseline review SHALL escalate after `review.max_revise_rounds` consecutive `REVISE` results (positive integer, default 2), with no lifetime cap. Invalid values SHALL stop the workflow and name the setting. Material edits after a pass SHALL get a new review, except edits confined to the strategy's decision summary or to accepting reviewed ADRs and entering them in the in-force index. A pass ends a run of `REVISE` rounds.

#### Scenario: Two consecutive revise verdicts
- **WHEN** the setting is unset and baseline rounds 1 and 2 both return `VERDICT: REVISE` in `important` or `all` mode
- **THEN** roadmap stops and asks the user, and writes no roadmap until the user decides (recorded as `VERDICT: USER_OVERRIDE` if they choose to proceed)

#### Scenario: Configured consecutive revise cap
- **WHEN** `review.max_revise_rounds` is 3 and the baseline gets two consecutive `REVISE` results, then a third
- **THEN** the workflow continues without escalation after the second and escalates after the third

#### Scenario: Bad baseline cap configuration
- **WHEN** `review.max_revise_rounds` is `0`, negative, fractional or not an integer
- **THEN** the workflow stops and names `review.max_revise_rounds` without substituting the default

#### Scenario: Edit after a passing verdict
- **WHEN** round 2 approved the baseline and a PR fix round then edits `openspec/architecture.md`
- **THEN** a round 3 review of the edited content runs without asking the user, and a REVISE in round 3 alone does not escalate when the cap is 2

### Requirement: An autonomous baseline escalation stops the run
In `autonomous` mode, reaching `review.max_revise_rounds` consecutive `VERDICT: REVISE` results SHALL stop the run without asking. No roadmap is written, ADRs under review stay `Status: proposed`, no `VERDICT: USER_OVERRIDE` is written and a decision row records the escalation as awaiting the owner. Before replacing `openspec/architecture-review.md`, the run SHALL copy the earlier round's findings into its summary rows.

#### Scenario: Round 1 findings kept when round 2 replaces the file
- **WHEN** an autonomous init gets `VERDICT: REVISE` in round 1 and is about to run round 2
- **THEN** the decision summary already holds round 1's findings, each with its severity and one line, before round 2's review replaces `openspec/architecture-review.md`

#### Scenario: Two consecutive revise verdicts in autonomous mode
- **WHEN** the cap is unset and an autonomous init gets `VERDICT: REVISE` in rounds 1 and 2
- **THEN** it stops without asking, writes no roadmap, leaves the ADRs proposed and records the escalation as awaiting the owner

#### Scenario: Configured cap reached in autonomous mode
- **WHEN** an autonomous init has `review.max_revise_rounds: 1` and round 1 returns `VERDICT: REVISE`
- **THEN** the run stops without asking, `openspec/roadmap.md` is not written, every ADR reads `Status: proposed`, no `VERDICT: USER_OVERRIDE` is written, the review file holds round 1's review, and the decision summary holds a row awaiting the owner with the findings
