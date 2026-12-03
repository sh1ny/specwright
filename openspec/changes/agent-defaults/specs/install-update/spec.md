# Spec delta

## ADDED Requirements

### Requirement: Codex users can install native implementers in either scope
The prompt SHALL offer Codex's project and user agent directories, explain project trust, and pass `--agents codex=<dir>` when selected. The user directory is `$CODEX_HOME/agents/` when set, else `~/.codex/agents/`. The update SHALL stage the Codex TOML files, keep top-level model and reasoning overrides and report orphans. Before placement or recovery, check the download for the requested kind. An unreadable or malformed installed Codex role SHALL stop the update by path before staging or swap.

#### Scenario: Install Codex and Antigravity into one project
- **WHEN** a user selects both in-repo targets on a supporting ref
- **THEN** the prompt passes `.agents/skills/` once and distinct `.codex/agents/` and `.agents/agents/` targets; Codex receives its full and light TOML definitions

#### Scenario: Update an edited Codex role at user level
- **WHEN** a user updates a user-level Codex agent target and a role has model or reasoning overrides
- **THEN** the new installed role has the shipped instructions and retains only those installed configuration overrides; unrelated agent files remain untouched

#### Scenario: A Codex role is no longer shipped
- **WHEN** a selected Codex agent directory contains a `specwright-*.toml` file absent from the download
- **THEN** the plan reports it as an orphan and the update leaves it in place unless the user approves removing it

#### Scenario: Selected release predates the Codex agent definitions
- **WHEN** a user selects Codex agents and the chosen ref lacks `agents/codex/`
- **THEN** the prompt names `codex` and the ref and asks for a supporting ref or revised targets before placing a binary, modifying any target, or touching a pending journal

#### Scenario: CODEX_HOME moves the user directory
- **WHEN** a user chooses user-level Codex agents and `CODEX_HOME` is set
- **THEN** the prompt offers and passes `--agents codex=$CODEX_HOME/agents`, not the home-directory default

#### Scenario: Codex ignores the project role in an untrusted project
- **WHEN** a user selects project-level Codex agents
- **THEN** the prompt explains that Codex only loads the project role in a trusted project and offers the user directory as an alternative

#### Scenario: Installed Codex role is malformed
- **WHEN** a selected Codex agent directory has an installed `specwright-implementer.toml` that is not valid TOML
- **THEN** `sw update` returns `"ok": false` naming that path, writes no journal or staging directory, and leaves every installed file unchanged

### Requirement: Setup examples use portable values
Setup examples SHALL use placeholder accounts, repositories, reviewer requests, report markers, model IDs and rule paths where values vary by project. Real defaults or selector syntax SHALL be labeled. Generic design instructions SHALL describe processes, threads and workers, rather than use one runtime's term alone.

#### Scenario: A user configures a reviewer
- **WHEN** a user reads the README or the settings template for reviewer configuration
- **THEN** the README and template use `@tagged-bot review` for the example request and `Commit checked: ([0-9a-f]{7,40})` for the example report pattern; model and thinking values are placeholders or labeled as route-specific selector syntax

#### Scenario: A reader wants to know the default order
- **WHEN** a user looks up which reviewer runs first
- **THEN** the README identifies the built-in order as the default, and the contributor guide directs the user to the project's setting rather than naming a maintainer order

#### Scenario: Design triggers are stack-neutral
- **WHEN** a reader checks T1, T3 and T4 and the typed-contract idiom in the design schema, and the T3 rows in the README and design template
- **THEN** each names processes, threads or workers, isolates appear only alongside those terms, and the README and template use the same T3 examples as the schema
