# 0049. Operator-owned reviewer commands and Codex config

- Status: accepted
- Date: 2026-12-03
- Amends: 0007 (route registration) and 0035 (checked command settings)

## Context

Built-in routes have fixed isolation flags. Another reviewer CLI may need a different command, and a Codex reviewer may need a provider described by the user's config. A project can change its settings on the branch under review, so those settings cannot grant permission to execute a new command or redirect credentials.

## Decision

- `SPECWRIGHT_REVIEW_CONFIG` selects an operator-owned YAML file. A project can order custom routes but cannot set their command, arguments, model or reasoning level. Use an absolute local executable and literal arguments. Specwright bounds the process and validates the result. The operator must choose a command that keeps the review read-only.
- Refuse a manifest, executable, absolute path argument or opted-in Codex TOML file inside the code or store workspace, including through a symlink or junction. Check the pre-ship view as well as the checkout. The command starts from a checked scratch parent outside the workspaces and receives their locations separately from its arguments. Its other dependencies and inherited environment remain the operator's responsibility.
- Keep `--ignore-user-config` and the fixed Codex isolation. The opt-in imports model and reasoning defaults and selected provider data from the base user file and explicitly named profile. An unusable opt-in stops selection before the availability probe. Remote provider endpoints require HTTPS. Executable credentials and literal provider credentials are not supported. The receipt gives the effective requested model, not the imported provider data.

**Rejected:** execute commands from repository YAML, or allow them with one persistent trust switch. A later branch edit could replace a command that the operator previously trusted. **Rejected:** load the whole Codex user config. That would load settings such as MCP, hooks and credential commands outside the review's documented controls.

## Consequences

A team can share a route name in project settings and install its reviewer separately. A custom command is not confined by a Specwright sandbox. Do not register commands or dependencies that can be changed by the branch under review. Existing built-in defaults and the agy route remain unchanged. The settings and adapter contract have medium reversal cost.
