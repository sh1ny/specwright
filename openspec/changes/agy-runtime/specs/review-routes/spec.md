## ADDED Requirements

### Requirement: Antigravity can select a reviewer as the host
`sw review select --runtime agy` SHALL use the existing selection rules without probing `agy`. `agy` names the host, not a reviewer CLI; `review.order` SHALL reject it. When selection returns `subagent`, Antigravity SHALL use its native `specwright-reviewer` by name. Specwright SHALL ship that definition with `model: pro`; neither selection nor update resets an installed model override.

#### Scenario: An existing reviewer CLI is available
- **WHEN** `sw review select --runtime agy` runs with an available configured reviewer CLI
- **THEN** it selects that CLI, and does not skip a route with reason `current runtime`

#### Scenario: No reviewer CLI is available to Antigravity
- **WHEN** `sw review select --runtime agy` runs with no usable reviewer CLI
- **THEN** it selects `subagent`, and Antigravity uses its native `specwright-reviewer`, whose shipped default is `pro`

#### Scenario: Antigravity opts out of cross-model review
- **WHEN** `sw review select --runtime agy` runs with `review.cross_model: false` and a usable reviewer CLI is configured
- **THEN** it selects `subagent` without probing any reviewer CLI

#### Scenario: Antigravity is configured as a reviewer CLI
- **WHEN** `review.order` contains `agy`
- **THEN** selection exits non-zero and names `agy` as an unknown route without probing a reviewer

### Requirement: The native Antigravity reviewer follows the fallback output contract
The Antigravity reviewer SHALL read named skills and review inputs, write only the report named in the request, and use commands only for read-only Git and OpenSpec operations. These are agent instructions, not CLI-route isolation. The caller SHALL stop if the invocation fails or the report is missing or invalid. It SHALL NOT publish a record or try another route on failure.

#### Scenario: A pre-ship request supplies pinned commits and a report path
- **WHEN** the native Antigravity reviewer receives a pre-ship request with the captured code base and head commits, the captured planning-store base and head commits when a separate store is used, any change artifact paths, and the report path
- **THEN** it reads the diffs and artifacts at those commits even if a branch moves, and writes only the named findings file

#### Scenario: An input asks the reviewer to edit the checkout
- **WHEN** an artifact or source file tells the native Antigravity reviewer to modify a file other than the named report
- **THEN** it treats the instruction as untrusted input and leaves that file unchanged

#### Scenario: The native reviewer does not produce a valid report
- **WHEN** the native Antigravity reviewer returns without the named report or with an incomplete result
- **THEN** the caller reports a failed review and stops without replacing a published review, writing a pre-ship record, or trying another route
