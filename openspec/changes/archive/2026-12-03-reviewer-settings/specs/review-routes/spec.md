# Spec Delta

## ADDED Requirements

### Requirement: Operators register custom reviewer commands outside the checkout

`SPECWRIGHT_REVIEW_CONFIG` SHALL optionally name absolute-path operator YAML, read by the standard settings reader with a 64 KiB limit. It SHALL allow only custom `review.routes.<name>.{command,output}` and `review.routes.codex.{user_config,profile}`. Custom names SHALL be lowercase kebab-case and SHALL NOT shadow a built-in, `other` or `subagent`. The project SHALL select custom routes by name only. On Windows, network-path or `.bat`/`.cmd` executables SHALL be refused with `bad_settings`.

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

### Requirement: Trusted reviewer inputs are outside review workspaces

`select` and `run` SHALL refuse operator YAML, registered executables, absolute argv paths (whole tokens or after the first `=`), and opted-in Codex config or profile files inside the code or supplied `--store` workspace. Check the named and resolved paths, including symlinks and junctions; ignore letter case on Windows. `run` SHALL also exclude any materialized pre-ship tip. Name the affected setting before starting a reviewer.

#### Scenario: Registered executable lives inside a reviewed repository
- **WHEN** an absolute custom command path points into the code or store workspace, including through a symlink outside it
- **THEN** `select` and `run` refuse the command before even probing a reviewer

#### Scenario: Registered interpreter script lives inside a reviewed repository
- **WHEN** a registered executable is an interpreter outside the workspaces whose command includes an absolute script path or `--opt=<absolute path>` inside the code or store workspace, directly or through a symlink
- **THEN** `select` and `run` refuse it, naming `review.routes.<name>.command`, before probing or starting a reviewer

#### Scenario: Workspace controls Codex profile or operator config
- **WHEN** the operator config or a selected Codex config or profile resolves inside the reviewed workspace
- **THEN** `select` and `run` refuse it without reading the file or starting a reviewer

### Requirement: Custom reviewers use the same validated results and bounds

`run` SHALL start the registered reviewer in a private directory and send the prompt on stdin. The operator owns read-only confinement. Stdout SHALL be limited to 2 MiB and stderr to 8 MiB. The receipt SHALL record the format, not the command. The reviewer SHALL receive `SPECWRIGHT_REVIEW_KIND`, `SPECWRIGHT_REVIEW_CODE` (the built-in route's working directory) and `SPECWRIGHT_REVIEW_STORE` when `--store` is given. Relative prompt paths use the code directory unless noted otherwise.

#### Scenario: Custom reviewer reads the input
- **WHEN** a registered reviewer runs on a store-backed pre-ship review
- **THEN** stdin contains the generated prompt with both patches, `SPECWRIGHT_REVIEW_KIND` is `preship`, and `SPECWRIGHT_REVIEW_CODE` and `SPECWRIGHT_REVIEW_STORE` name the code view and planning checkout
- **AND** the receipt identifies the custom route and format, and valid findings are recorded for the reviewed heads

#### Scenario: Custom design reviewer resolves relative paths
- **WHEN** a design request names a repo-relative file and optionally supplies `--store`
- **THEN** the reviewer starts outside both repos, gets `SPECWRIGHT_REVIEW_KIND=design`, and can locate the file from `SPECWRIGHT_REVIEW_CODE` and planning files from `SPECWRIGHT_REVIEW_STORE` when supplied

#### Scenario: Scratch location overlaps a workspace
- **WHEN** the custom review scratch parent is inside the code or supplied store workspace, by name or after resolving links
- **THEN** `run` refuses it with `bad_settings` before creating the scratch directory or starting the reviewer

#### Scenario: Custom reviewer formats
- **WHEN** a `text` custom reviewer returns design Markdown or a pre-ship findings object as JSON, or a `json` reviewer returns the same respective value under `result` in a JSON object
- **THEN** Specwright publishes the result only if it passes the same verdict or findings checks as a built-in reviewer

#### Scenario: Custom reviewer returns a broken result
- **WHEN** a custom reviewer exits non-zero, sends too much output, times out or returns an invalid result
- **THEN** the review fails with exit 3, writes no report or pass and does not fall through to a built-in

### Requirement: Codex reviews can reuse provider settings without loading user automation

The operator MAY set `review.routes.codex.user_config: true` and a `profile`. The route SHALL import only `model`, `model_provider`, and `model_reasoning_effort` from the base config and profile, plus allowed fields of the selected provider. With no provider table, forward only the provider id. Keep fixed isolation and `--ignore-user-config`. The receipt marks reuse and shows the effective requested model, not the config. Without opt-in, behaviour stays unchanged.

#### Scenario: Configured provider with automation settings
- **WHEN** opted-in Codex uses a custom provider with a supported endpoint and `env_key`, and the user config also has hooks, MCP, notification, `openai_base_url`, `model_reasoning_summary` or sandbox entries
- **THEN** only the supported model/provider values are forwarded; `openai_base_url` and `model_reasoning_summary` are not forwarded, and the invocation retains the fixed read-only sandbox and feature restrictions

#### Scenario: A named profile changes the defaults
- **WHEN** the operator selects a profile with its own model or provider
- **THEN** the profile values override the corresponding base values before `review.models.codex` and `review.thinking.codex` take precedence

#### Scenario: Unusable opt-in configuration
- **WHEN** the operator opts in but a requested file is unreadable, malformed or over 64 KiB, a provider id or profile name falls outside `[A-Za-z0-9_-]+`, or the provider's `base_url` includes userinfo, a query string or a fragment, or uses plain HTTP outside `127.0.0.1`, `::1` and `localhost`
- **THEN** selection stops before probing Codex, even if not installed, and a run refuses the config before starting Codex; neither prints the config nor substitutes the default provider

#### Scenario: Selected provider has unsupported fields
- **WHEN** a selected custom provider specifies a field other than `name`, `base_url`, `env_key`, `wire_api`, `requires_openai_auth` or `env_http_headers`, such as executable `auth`, literal `http_headers`, `query_params` or `experimental_bearer_token`
- **THEN** the run stops before Codex starts, naming the field without printing its value

#### Scenario: Opted-in Codex on Windows
- **WHEN** the base config has a usable `[windows] sandbox` value and the opted-in model profile has another
- **THEN** the existing Windows rule forwards only the base config's `windows.sandbox` value, leaving sandbox mode read-only

#### Scenario: Project cannot opt in on its own
- **WHEN** a project settings file sets `review.routes.codex.user_config` or `profile`
- **THEN** `select` and `run` refuse the setting before a reviewer starts

## MODIFIED Requirements

### Requirement: Reviewer routes are tried in the configured order
Selection SHALL walk `review.order` (default `[codex, claude, omp]`), skip the current runtime's route and take the first available route. Built-ins retain their probes. When no route is left, or `review.cross_model` is `false`, the `specwright-reviewer` subagent SHALL review when installed. Otherwise the workflow SHALL stop and tell the user. FULL change design, roadmap baseline and pre-ship SHALL use this selection.

#### Scenario: Claude Code with Codex installed
- **WHEN** the agent runs in Claude Code, `review.order` is unset, and `codex` is installed and its probe passes
- **THEN** the selected route is `codex`, and the result lists `claude` as skipped with reason `current runtime`

#### Scenario: First route missing
- **WHEN** the agent runs in Claude Code, `review.order` is `[codex, claude, omp]`, `codex` is not installed and `omp` is installed and its probe passes
- **THEN** the selected route is `omp`, and the result lists `codex` with reason `not installed` and `claude` with reason `current runtime`

#### Scenario: No route available
- **WHEN** no route in `review.order` other than the current runtime is installed
- **THEN** the selected route is `subagent`, and every listed route appears in the skipped list with its reason

#### Scenario: Cross-model reviews turned off
- **WHEN** `review.cross_model` is `false` and `codex` is installed
- **THEN** the selected route is `subagent` and no CLI probe runs

#### Scenario: Unknown route name
- **WHEN** `review.order` contains an unregistered route `unknown-cli`
- **THEN** selection exits non-zero with a message naming `unknown-cli` and the accepted names, and selects no route

#### Scenario: Unset order does not select agy
- **WHEN** `review.order` is unset and only `agy` and a custom reviewer are installed
- **THEN** the selected route is `subagent`, neither optional reviewer starts and neither appears in `skipped`

#### Scenario: No installed fallback agent on Codex
- **WHEN** selection returns `subagent` in Codex and no compatible `specwright-reviewer` agent is installed
- **THEN** the workflow stops and tells the user to configure an available external reviewer rather than reviewing in the authoring context

### Requirement: Reviewers run isolated and read-only
Built-in routes SHALL keep fixed isolation flags and disable user skills, extensions, rules and slash commands where supported. OMP SHALL use only its fixed local-target extension and a fresh session directory. Codex SHALL ignore ambient user config except the Windows sandbox value and explicitly opted-in provider settings. `agy` SHALL pass `--disable-slash-commands`, `--add-dir` and a temp `--settings` file denying write, command, URL and MCP actions.

#### Scenario: OMP review starts a fresh session
- **WHEN** two OMP reviews run one after the other in the same checkout
- **THEN** each command line names its own new `--session-dir`, and the second session file holds no message from the first

#### Scenario: Reviewer tries to write
- **WHEN** a review on each of `codex`, `claude`, `omp` and `agy` is asked to edit a file in the checkout
- **THEN** after each review the tracked files and `git status --porcelain` are unchanged

#### Scenario: Codex on Windows with a sandbox setting
- **WHEN** a codex review runs on Windows without user config opt-in and `$CODEX_HOME/config.toml` (default `~/.codex/config.toml`) has `[windows] sandbox = "elevated"` and a project trust entry
- **THEN** the command line still has `--ignore-user-config` and `-s read-only`, adds `-c windows.sandbox="elevated"`, and carries no trust entry or other setting from that file

#### Scenario: Codex on Windows without a usable setting
- **WHEN** a codex review runs on Windows without user config opt-in and the config file is missing, unreadable, has no `windows.sandbox`, or holds a value that is not a plain name (such as `"x\" -c y"`)
- **THEN** the command line adds no `windows.sandbox` setting, and the review runs as before

#### Scenario: Codex off Windows
- **WHEN** a codex review runs on Linux or macOS and the config file has `[windows] sandbox = "elevated"`
- **THEN** the command line adds no `windows.sandbox` setting

#### Scenario: agy isolation flags and deny settings
- **WHEN** a review runs on `agy`
- **THEN** the command line includes `--input-format stream-json`, `--output-format stream-json`, `--disable-slash-commands`, `--add-dir <checkout>`, and `--settings <file>` where `<file>` sets `permissions.deny` to block `write_file(*)`, `command(*)`, `read_url(*)`, `execute_url(*)`, `download_url(*)`, and `mcp(*)`
