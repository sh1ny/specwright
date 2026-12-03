# Spec delta

## MODIFIED Requirements

### Requirement: The light implementer is a pinned copy of the implementer
Specwright SHALL ship `specwright-implementer-light` for Claude Code, OMP, Antigravity and Codex, pinned to `haiku`, `pi/smol`, `flash` and `gpt-6-luna`, respectively. The full OMP implementer SHALL use `@default`, the full Antigravity implementer SHALL use `pro`, and the full Codex implementer SHALL inherit Codex's subagent defaults. The twins SHALL differ only in name, description and model settings. Install and update SHALL copy both, preserving model overrides except the exact previous shipped full OMP model line.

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

#### Scenario: Codex ships distinct tiers
- **WHEN** Codex receives the installed native full and light roles without model overrides
- **THEN** the full role inherits the native defaults, the light role uses `gpt-6-luna` at `high` reasoning effort, and the roles have identical developer instructions and non-model configuration

#### Scenario: A Codex definition drifts from the shipped pair
- **WHEN** the shipped Codex light role changes its model or reasoning pin, the full role gains a model or reasoning key, or the pair differs anywhere outside name, description and model settings
- **THEN** the twin check fails and names the Codex pair or the incorrect setting

#### Scenario: Upgrade from the old full OMP default
- **WHEN** `sw update` installs the full OMP implementer with the new default over the exact old `model: pi/smol` line
- **THEN** the update uses the newly shipped `model: "@default"` for the full implementer and leaves the light implementer's model alone. When an OMP target is selected, the install report says that it replaces the exact old full `model: pi/smol` line and explains how to select `pi/smol` again.

#### Scenario: Keep a different OMP override
- **WHEN** the installed full OMP implementer has a model line other than the exact old shipped `model: pi/smol` line
- **THEN** the update retains that whole installed model line

### Requirement: A LIGHT change's groups go to the cheap implementer
With the cheap tier on, apply SHALL send every LIGHT group to the native `specwright-implementer-light`, including small groups. FULL changes SHALL use `specwright-implementer` under the existing rule. If the light implementer is unavailable, apply SHALL use the native full implementer and say so once. These dispatch rules only apply when the native full implementer is available. The orchestrator SHALL verify and commit either way.

#### Scenario: LIGHT change with the tier on
- **WHEN** `cheap_tier.enabled` is `true`, the change's design has `TIER: LIGHT`, and both native implementers are available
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
