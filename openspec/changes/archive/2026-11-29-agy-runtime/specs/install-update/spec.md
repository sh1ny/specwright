## ADDED Requirements

### Requirement: Antigravity users can install skills and agents in either scope
For Antigravity CLI 1.5.19 or later, the install prompt SHALL offer native project and user targets, explain the project skills directory shared with Codex and its precedence over `~/.gemini/config/skills/`, and name `openspec init --tools antigravity` for OpenSpec's own files. It SHALL use the existing `--agents agy=<dir>` update interface without probing `agy`. The existing refusal of user-level skills targets with enabled packs still applies.

#### Scenario: Project install with Codex and Antigravity
- **WHEN** the user selects the in-repo targets for Codex and Antigravity
- **THEN** install passes `--skills .agents/skills/` once and `--agents agy=.agents/agents/` to `sw update`, installs all three agent definitions, and names `openspec init --tools antigravity` for OpenSpec's own skills and `/opsx:*` workflows

#### Scenario: User install with a project skill of the same name
- **WHEN** the user selects Antigravity's user-level targets without enabling packs, and the project contains a skill of the same name
- **THEN** install uses `~/.gemini/config/skills/` and `~/.gemini/config/agents/`, leaves the project skill untouched, and explains the precedence; a fresh Antigravity session in that project loads the project copy rather than the installed user copy

#### Scenario: Enabled packs with a user-level Antigravity skills target
- **WHEN** an enabled pack requires installation and `sw update plan` receives the Antigravity user-level skills target
- **THEN** the plan refuses with `packs_user_level`, and no installed file changes
