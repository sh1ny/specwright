## MODIFIED Requirements

### Requirement: Updated agent definitions need a new session
The install/update completion report and the contributor setup SHALL say that installed skills and agent definitions take effect only in an agent session started after the install. A session that was running during the update SHALL NOT be used as evidence that the agents have the new tools.

#### Scenario: Update changes agent definitions
- **WHEN** the install prompt updates `.claude/agents/specwright-implementer.md` to a version that lists `Skill`
- **THEN** its final report tells the user to start a new agent session before relying on the updated skills and agents

#### Scenario: Old session after update
- **WHEN** the user checks the delegated agents' tools in a session that was already running before the update
- **THEN** the evals guide (`docs/evals.md`) identifies that check as invalid and asks for a new session
