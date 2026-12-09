## ADDED Requirements

### Requirement: Unreal verification requires a trusted associated engine
`unreal-engine` SHALL execute checks only with a matching engine independently installed or approved by the operator. An engine located in, supplied by, or reached through a redirect from the selected checkout, including an in-tree engine for an empty association, is not independently installed. Checkout-provided registration, layout and version metadata describe the association, not the engine's provenance. An unconfirmed association still stops execution.

#### Scenario: An independently installed engine matches
- **WHEN** an independently installed engine matches the selected checkout's association
- **THEN** the engine prerequisite is met, without granting permission to run the checkout

#### Scenario: Matching metadata does not establish engine provenance
- **WHEN** the associated engine matches the version or build layout but neither independent installation nor operator approval of the resolved engine can be confirmed
- **THEN** the skill does not execute the check and asks the operator to identify or approve the engine

#### Scenario: A checkout-supplied engine needs operator approval
- **WHEN** the matching engine is in-tree or otherwise supplied by the selected checkout
- **THEN** the engine prerequisite remains unmet until the operator approves that installation

### Requirement: Unreal verification requires an authorized run
`unreal-engine` SHALL require explicit operator permission to run the selected checkout locally, or use an isolated runner without access to the user's files, credentials or sessions. The engine and execution gates apply to all routes that build, load or run the checkout, including project commands, editor and MCP operations. If either gate is unmet, only static inspection proceeds and the runtime check is reported as not run. Missing or incomplete results are not a pass.

#### Scenario: An authorized local run can proceed
- **WHEN** the engine prerequisite is met and the operator explicitly permits local execution of the selected checkout
- **THEN** the skill allows the requested runtime check, subject to the existing check-specific requirements

#### Scenario: A general verification request is not permission to run the checkout
- **WHEN** the engine is trusted but the operator has not explicitly permitted local execution and no qualifying isolated runner is confirmed
- **THEN** the skill limits work to static inspection, reports the runtime check as not run and asks before executing locally

#### Scenario: A credential-free runner can verify without local execution
- **WHEN** the engine is trusted and the requested check can run on a confirmed isolated runner that cannot access the user's files, credentials or sessions
- **THEN** the skill allows the check there without treating that run as permission to execute locally

#### Scenario: A configured engine tool is not permission to run the checkout
- **WHEN** an engine MCP server or editor automation tool is configured but there is no explicit local permission or qualifying isolated runner
- **THEN** the skill does not use it to load or run the checkout, continues with static inspection and reports the affected check as not run

#### Scenario: An isolated run fails
- **WHEN** the isolated runner stops without a complete result
- **THEN** the skill reports the failed run without marking the check as passed or falling back to unauthorized local execution
