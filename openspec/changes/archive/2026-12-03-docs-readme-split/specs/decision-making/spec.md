## MODIFIED Requirements

### Requirement: The setting is documented where it is set
The installed `openspec/specwright.yaml` template SHALL carry `decision_making: autonomous` with a comment naming the three values, and the settings example in the settings guide (`docs/settings.md`) SHALL describe it. Init SHALL NOT ask about it.

#### Scenario: Fresh install
- **WHEN** Specwright is installed into a project
- **THEN** the project's `openspec/specwright.yaml` names `decision_making` with the value `autonomous` and a comment naming `autonomous`, `important` and `all`

#### Scenario: Existing project updated
- **WHEN** an existing project without the key is updated
- **THEN** planning behaves as `autonomous`, and the update does not stop for the missing key
