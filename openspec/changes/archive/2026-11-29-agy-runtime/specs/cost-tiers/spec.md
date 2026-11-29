## MODIFIED Requirements

### Requirement: The light implementer is a pinned copy of the implementer
Specwright SHALL ship `specwright-implementer-light` for Claude Code, OMP and Antigravity, pinned to `haiku`, `pi/smol` and `flash`, respectively. It SHALL ship Antigravity's full implementer with `model: pro`. The two implementers for a harness SHALL differ only in name, description and model. Install and update SHALL copy both definitions, preserving existing installed model overrides.

#### Scenario: Light implementer matches the implementer
- **WHEN** the skill-text tests compare `agents/claude/specwright-implementer-light.md` with `agents/claude/specwright-implementer.md`
- **THEN** the bodies after the frontmatter and the `tools:` lines are identical, and the light file's frontmatter has `model: haiku`

#### Scenario: The instructions drift apart
- **WHEN** a change edits the body of `agents/omp/specwright-implementer.md` and leaves `agents/omp/specwright-implementer-light.md` as it was
- **THEN** the skill-text test fails and names both files

#### Scenario: Antigravity ships distinct full and light model tiers
- **WHEN** Antigravity discovers the Specwright implementers in a fresh install without model overrides
- **THEN** `specwright-implementer` declares `model: pro`, `specwright-implementer-light` declares `model: flash`, and their instructions and tools match

#### Scenario: An Antigravity definition drifts from the shipped pair
- **WHEN** either shipped Antigravity definition changes its model pin, or the pair differs anywhere outside `name`, `description` and `model`
- **THEN** the twin check fails and reports the Antigravity pair or the incorrect model

### Requirement: A LIGHT change's groups go to the cheap implementer
With the cheap tier on, apply SHALL send every LIGHT group to `specwright-implementer-light`, including small groups. FULL changes SHALL use `specwright-implementer` under the existing rule. If the light implementer is unavailable, apply SHALL use the full implementer and say so once. The orchestrator SHALL verify and commit either way. In Antigravity, these rules apply only when its native full implementer is available; otherwise apply works inline.

#### Scenario: LIGHT change with the tier on
- **WHEN** `cheap_tier.enabled` is `true`, the change's design has `TIER: LIGHT`, and `specwright-implementer-light` is available (in Antigravity, both native implementers are available)
- **THEN** every group, a one-edit group included, goes to `specwright-implementer-light`, and the orchestrator re-runs each task's verification before it commits

#### Scenario: FULL change with the tier on
- **WHEN** `cheap_tier.enabled` is `true` and the change's design has `TIER: FULL`
- **THEN** each delegated group goes to `specwright-implementer`

#### Scenario: Light implementer not installed
- **WHEN** the cheap tier is on, the change is LIGHT, and the harness has `specwright-implementer` but not `specwright-implementer-light`
- **THEN** the groups go to `specwright-implementer`, and the report says once that the light implementer was not available

#### Scenario: Full Antigravity implementer not installed
- **WHEN** apply runs in Antigravity for a LIGHT change with the cheap tier on and the native full implementer is unavailable, whether or not the light implementer is available
- **THEN** apply works inline without dispatching an implementer
