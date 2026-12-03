# cost-tiers Specification

## Purpose

Decides which Specwright work may run on a cheaper model tier, the setting that turns it on, how the cheap implementer is dispatched, and that reviews and orchestration never move to the cheaper tier.

## Requirements

### Requirement: The cheap tier is off unless enabled
`cheap_tier.enabled` SHALL turn the cheap tier on only when it reads as `true`. Missing or `false` SHALL leave it off. Any other value, or a `cheap_tier` that is not a map, SHALL leave it off with a note. A settings file the reader refuses, a plain `yes` or `no` included, SHALL leave it off with a note naming the line. `sw pr tier --code <toplevel>` SHALL print `{"ok": true, "cheap_tier": bool}` plus any `note`, and exit 0 whatever other settings hold. The template SHALL ship `false`.

#### Scenario: Unset leaves dispatch unchanged
- **WHEN** `openspec/specwright.yaml` has no `cheap_tier` key and apply delegates a task group of a LIGHT change
- **THEN** `sw pr tier` prints `"cheap_tier": false`, and the group goes to `specwright-implementer`

#### Scenario: An unrecognised value is off and reported
- **WHEN** `cheap_tier.enabled` is `on`
- **THEN** `sw pr tier` prints `"cheap_tier": false` and a `note` naming `on`, and apply's report repeats that note once

#### Scenario: The section is not a map
- **WHEN** the settings hold `cheap_tier: true` instead of `cheap_tier: { enabled: true }`
- **THEN** `sw pr tier` prints `"cheap_tier": false` and a `note` saying `cheap_tier` must hold `enabled`

#### Scenario: Another setting is invalid
- **WHEN** `pr.merge` is `agent`, `pr.merge_method` is `fast`, and `cheap_tier.enabled` is `true`
- **THEN** `sw pr tier` exits 0 and prints `"cheap_tier": true`

#### Scenario: A yes is off and reported
- **WHEN** `cheap_tier.enabled` is written `yes` on line 88
- **THEN** `sw pr tier` exits 0 with `"cheap_tier": false` and a `note` naming `line 88`, `true` and `false`

#### Scenario: The setting cannot be read
- **WHEN** `sw pr tier` exits non-zero, or its output has no `cheap_tier` field
- **THEN** apply treats the cheap tier as off and says once that the setting could not be read

### Requirement: The light implementer is a pinned copy of the implementer
Specwright SHALL ship light implementers for Claude Code, OMP, Antigravity and Codex pinned to `haiku`, `pi/smol`, `flash` and `gpt-6-luna`, respectively. The full OMP role SHALL use `@default`, the full Antigravity role SHALL use `pro`, and the full Codex role SHALL inherit Codex's subagent defaults. Twins SHALL differ only in name, description and model settings. Install and update SHALL copy both, keeping model overrides except the exact previous shipped full OMP model line.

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

### Requirement: Reviews and orchestration never move to the cheap tier
The cheap tier SHALL NOT change the reviewer route selection, the `specwright-reviewer` model, the pre-ship review, watch, or the orchestrator's own model. Only the implementer of a LIGHT change SHALL move.

#### Scenario: Design review with the tier on
- **WHEN** `cheap_tier.enabled` is `true` and a FULL change reaches its design review
- **THEN** `sw review select` picks its route exactly as with the tier off, and the `specwright-reviewer` definition keeps its own model

#### Scenario: A LIGHT change's pre-ship review
- **WHEN** a LIGHT change applied by `specwright-implementer-light` reaches its pre-ship review
- **THEN** the pre-ship review runs on the route `select` picks, never on `specwright-implementer-light`
