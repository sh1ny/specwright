## ADDED Requirements

### Requirement: Operators approve the Antigravity reviewer executable

`sw review select` and `sw review run --route agy` SHALL use only the operator-approved `review.routes.agy.executable` from `SPECWRIGHT_REVIEW_CONFIG` for `agy`. When `agy` equals `--runtime`, selection SHALL skip it with reason `current runtime` before checking approval. An invalid `review.routes.agy.executable` SHALL stop `select` and `run` with `bad_settings` whenever the operator file is read, regardless of the requested or selected route.

#### Scenario: The project orders agy without operator approval
- **WHEN** a project orders `agy`, `--runtime` is not `agy`, and the operator has not set `review.routes.agy.executable`
- **THEN** selection skips `agy` with a reason naming `review.routes.agy.executable` and moves on without starting it
- **AND** a direct `run --route agy` exits 1 with `error: agy_executable_required`, naming that setting without starting `agy`

#### Scenario: Project settings cannot approve agy
- **WHEN** the project sets `review.routes.agy.executable`
- **THEN** `select` and `run` stop with `bad_route_setting`, naming `review.routes.agy.executable` before a reviewer starts

### Requirement: Antigravity launches the resolved executable outside reviewed workspaces

Before any `agy` probe, `select` and `run` SHALL validate the absolute local path by name and after resolving links, excluding the code checkout, the supplied `--store` workspace, and any materialized pre-ship tip. On Windows they SHALL refuse `.cmd` and `.bat` paths, by name or resolved target. Within one invocation, version and model probes and the review SHALL use the same validated, resolved path. They SHALL NOT search `PATH` for `agy`.

#### Scenario: Approved agy runs without PATH lookup
- **WHEN** the operator sets an existing trusted executable outside the reviewed workspaces, reached through a link, and `PATH` (including a relative entry) provides a different `agy`
- **THEN** selection's version and `agy models` probes, and a direct run's version probe and review launch, all start the link's resolved target, and the `agy` found on `PATH` never starts

#### Scenario: The approved path is invalid or inside a reviewed workspace
- **WHEN** the configured path is relative, names a Windows batch file or resolves to one on Windows, or is in a reviewed workspace by name or after resolving links
- **THEN** `select` and `run` stop with `bad_settings`, naming `review.routes.agy.executable` before any `agy` process starts

#### Scenario: The approved executable is missing
- **WHEN** the operator sets a valid path to an executable that is not installed there
- **THEN** selection skips `agy` with a reason naming `review.routes.agy.executable`, and a direct run exits 1 with `error: not_installed`, without trying another executable

## MODIFIED Requirements

### Requirement: Antigravity can select a reviewer as the host
`sw review select --runtime agy` SHALL skip `agy` with reason `current runtime` when `agy` appears in `review.order`, and select the next available configured reviewer CLI. When selection returns `subagent`, Antigravity SHALL use its native `specwright-reviewer` by name. Specwright SHALL ship that definition with `model: pro`; neither selection nor update resets an installed model override.

#### Scenario: An existing reviewer CLI is available
- **WHEN** `sw review select --runtime agy` runs with `codex` available and `review.order` contains `codex` and `agy`
- **THEN** it selects `codex` and lists `agy` as skipped with reason `current runtime`

#### Scenario: No reviewer CLI is available to Antigravity
- **WHEN** `sw review select --runtime agy` runs with no usable reviewer CLI other than `agy` and `review.order` contains `agy`
- **THEN** it selects `subagent`, lists `agy` as skipped with reason `current runtime`, and Antigravity uses its native `specwright-reviewer`, whose shipped default is `pro`

#### Scenario: Antigravity opts out of cross-model review
- **WHEN** `sw review select --runtime agy` runs with `review.cross_model: false` and a usable reviewer CLI is configured
- **THEN** it selects `subagent` without probing any reviewer CLI

#### Scenario: Antigravity is configured as a reviewer CLI
- **WHEN** `review.order` contains `agy`, the host is not `agy`, and the operator-approved executable is installed and passes its probes
- **THEN** selection chooses `agy` instead of rejecting it as an unknown route

### Requirement: Operators register custom reviewer commands outside the checkout

`SPECWRIGHT_REVIEW_CONFIG` SHALL optionally name absolute-path operator YAML, read by the standard settings reader with a 64 KiB limit. It SHALL allow only custom `review.routes.<name>.{command,output}`, `review.routes.codex.{user_config,profile}`, and `review.routes.agy.executable`. Custom names SHALL be lowercase kebab-case and SHALL NOT shadow a built-in, `other` or `subagent`. The project SHALL select custom routes by name only. On Windows, network-path or `.bat`/`.cmd` executables SHALL be refused with `bad_settings`.

#### Scenario: Configured route is selected
- **WHEN** `review.order` names a registered route with an available executable before an available built-in
- **THEN** `select` chooses the registered route without starting it or appending probe flags
- **AND** the declaration gives one absolute executable followed by literal argv tokens, and `output` is `text` or `json`; the registered command is invoked without a shell

#### Scenario: Custom route unavailable or current
- **WHEN** a registered route's executable is unavailable or its name equals `--runtime`
- **THEN** selection lists it with the reason and moves on without running it

#### Scenario: Invalid or untrusted registration
- **WHEN** the operator file contains an empty command, a relative executable, an unknown field, an unsupported output or a reserved route name, is over 64 KiB, uses YAML the standard reader refuses, or names a Windows network path or `.bat`/`.cmd` executable on Windows
- **THEN** `select` and `run` stop with `bad_settings` before a reviewer starts, with an error naming the offending setting or file

#### Scenario: Project attempts to alter a registered route
- **WHEN** the project supplies a custom command, model or thinking setting for a registered route
- **THEN** `select` and `run` stop before a reviewer starts, naming the offending setting
