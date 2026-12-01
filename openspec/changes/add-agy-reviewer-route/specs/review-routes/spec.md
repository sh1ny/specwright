# Spec Delta

## ADDED Requirements

### Requirement: The agy route probes version, sign-in, and model
Selection SHALL skip `agy` when it is missing, below `1.5.21` or unparseable, the checkout has workspace hooks/plugins/MCP config (`hooks.json`, `mcp_config.json`, `plugins.json`, or `plugins/` under `.agents/`/`.agent/`/`_agents/`/`_agent/`), `agy models` fails or is empty, or `review.models.agy` is unlisted. Direct `run --route agy` SHALL exit 1 before launch for `agy_too_old` (< 1.5.21) or `agy_workspace_config` (in the reviewed dir, tip snapshot, or store).

#### Scenario: agy older than the verified version
- **WHEN** `agy --version` reports `1.5.20` and `claude` is next in `review.order` and available
- **THEN** `select` skips `agy` with a reason naming `1.5.20` and `1.5.21` and selects `claude`, and `run --route agy` exits 1 with `error: agy_too_old` without starting the reviewer

#### Scenario: Workspace has agy hooks, plugins, or MCP servers
- **WHEN** the checkout contains `.agents/hooks.json`, `.agents/mcp_config.json`, or `.agents/plugins/` and `claude` is next in `review.order` and available
- **THEN** `select` skips `agy` with a reason naming that path and selects `claude`, and `run --route agy` exits 1 with `error: agy_workspace_config` without starting `agy`

#### Scenario: Pre-ship tip adds workspace hooks not in HEAD
- **WHEN** the reviewed branch tip contains `.agents/hooks.json` while the working checkout `HEAD` does not
- **THEN** `run --kind preship --route agy` exits 1 with `error: agy_workspace_config` on the tip snapshot without starting `agy`

#### Scenario: agy is not signed in
- **WHEN** `agy --version` reports `1.5.21`, `agy models` exits non-zero with an authentication error, and `claude` is next in `review.order` and available
- **THEN** `select` skips `agy` with the probe failure reason and selects `claude`

#### Scenario: agy models returns empty stdout
- **WHEN** `agy --version` reports `1.5.21`, `agy models` exits 0 with empty stdout, and `claude` is next in `review.order` and available
- **THEN** `select` skips `agy` with a reason noting no models were returned and selects `claude`

#### Scenario: Configured agy model is absent
- **WHEN** `review.models.agy` is `no-such-model`, `agy models` exits 0 without listing `no-such-model`, and `claude` is next in `review.order` and available
- **THEN** `select` skips `agy` with a reason naming `no-such-model` and selects `claude`

#### Scenario: Configured agy model is present
- **WHEN** `review.models.agy` is `gemini-4-neon-medium` and `agy models` lists `gemini-4-neon-medium`
- **THEN** `select` chooses `agy` with `model: "gemini-4-neon-medium"`

#### Scenario: agy selects a non-Gemini model
- **WHEN** `review.models.agy` is `claude-opus-5-5-medium` and `agy models` lists it
- **THEN** `select` and `run` include a warning that `claude-opus-5-5-medium` may not be cross-model, and the review still runs

### Requirement: The agy route sends stream-json input and fails closed on denied or empty results
The `agy` route SHALL send one `user` event on stdin (`--input-format stream-json --output-format stream-json`), pass `--json-schema` for pre-ship, record `init.model` as `actual_model` (else `unknown`), and count permission-denied `TOOL_ERROR` steps in `receipt.denied_attempts`. Any tool step outside `read_file`, `view_file`, `grep_search`, `find_by_name`, `list_dir`, `list_permissions`, `finish` without a permission denial, or missing/invalid `result`, SHALL exit 3 (`status: invalid`).

#### Scenario: Valid agy design review
- **WHEN** an `agy` design review streams an `init` event with `model: "gemini-4-neon-medium"` and a `result` event with `status: "SUCCESS"` and a valid `VERDICT: APPROVE` / `CHANGES_APPLIED: n/a` response
- **THEN** `run` exits 0, writes the review file, and records `actual_model: "gemini-4-neon-medium"`, `denied_attempts: 0`, and the six fixed `permissions.deny` rules in `receipt.disabled`

#### Scenario: Valid agy pre-ship review with structured output
- **WHEN** an `agy` pre-ship review streams a `result` event with `status: "SUCCESS"` and a valid `structured_output` object matching the findings schema
- **THEN** `run` exits 0, writes the findings file and pre-ship record, and records `route: "agy"` in the receipt

#### Scenario: Permission-denied tool attempt followed by valid result
- **WHEN** an `agy` review emits a `step_update` for `run_command` that ends in `state: "ERROR"` with `TOOL_ERROR` (`Permission denied for command(echo hi). Matches user-configured deny rule.`) and then emits a valid `SUCCESS` result
- **THEN** `run` exits 0, writes the review output, and records `denied_attempts: 1` in the receipt

#### Scenario: Unblocked non-read-only tool used during review
- **WHEN** an `agy` review emits a `step_update` executing `search_web` or `list_resources` without `Matches user-configured deny rule`
- **THEN** the `agy` process tree is stopped without waiting for its result event, `run` exits 3 with `status: invalid` naming that tool, the JSON names `route: agy` and includes a receipt, no review file, findings file, or pre-ship record is written, and no other route runs

#### Scenario: agy exits 0 with empty SUCCESS and denied_actions
- **WHEN** an `agy` review exits 0 with a `result` event having `status: "SUCCESS"`, an empty `response`, and a non-empty `denied_actions` list
- **THEN** `run` exits 3 with `status: invalid`, writes no review file, findings file, or pre-ship record, and runs no other route

#### Scenario: agy stream has no result event
- **WHEN** an `agy` review exits 0 after emitting only an `init` event and no `result` event
- **THEN** `run` exits 3 with `status: invalid` naming the missing result event, and writes no review file or record

## MODIFIED Requirements

### Requirement: Reviewer routes are tried in the configured order
Selection SHALL walk `review.order` (default `[codex, claude, omp]`), skip the route of the harness the agent runs in, and take the first route whose CLI is installed and whose probe passes. When no route is left, or `review.cross_model` is `false`, the `specwright-reviewer` subagent SHALL review. Design reviews (FULL tier and the roadmap baseline) and the pre-ship review SHALL use this selection.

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
- **WHEN** `review.order` contains `unknown-cli`
- **THEN** selection exits non-zero with a message naming `unknown-cli` and the accepted names (`codex`, `claude`, `omp`, `agy`), and selects no route

#### Scenario: Unset order does not select agy
- **WHEN** `review.order` is unset and only `agy` is installed
- **THEN** the selected route is `subagent`, no `agy` probe runs, and `agy` does not appear in `skipped`

### Requirement: Reviewers run isolated and read-only
Each route SHALL retain fixed isolation flags alongside its effective tools, disabled features and extra flags. It SHALL disable user skills, extensions, rules and slash commands where supported. OMP SHALL use only its fixed trusted local-target extension, no user extensions, and a new empty session directory, never continuing a prior session. Windows Codex SHALL ignore user config, explicitly forwarding only that file's configured plain-name `windows.sandbox` value. The `agy` route SHALL pass `--disable-slash-commands`, `--add-dir` for the checkout (and store when store-backed), and a temporary `--settings` file whose `permissions.deny` rules block `write_file(*)`, `command(*)`, `read_url(*)`, `execute_url(*)`, `download_url(*)`, and `mcp(*)`.

#### Scenario: OMP review starts a fresh session
- **WHEN** two OMP reviews run one after the other in the same checkout
- **THEN** each command line names its own new `--session-dir`, and the second session file holds no message from the first

#### Scenario: Reviewer tries to write
- **WHEN** a review on each of `codex`, `claude`, `omp` and `agy` is asked to edit a file in the checkout
- **THEN** after each review the tracked files and `git status --porcelain` are unchanged

#### Scenario: Codex on Windows with a sandbox setting
- **WHEN** a codex review runs on Windows and `$CODEX_HOME/config.toml` (default `~/.codex/config.toml`) has `[windows] sandbox = "elevated"` and a project trust entry
- **THEN** the command line still has `--ignore-user-config` and `-s read-only`, adds `-c windows.sandbox="elevated"`, and carries no trust entry or other setting from that file

#### Scenario: Codex on Windows without a usable setting
- **WHEN** a codex review runs on Windows and the config file is missing, unreadable, has no `windows.sandbox`, or holds a value that is not a plain name (such as `"x\" -c y"`)
- **THEN** the command line adds no `windows.sandbox` setting, and the review runs as before

#### Scenario: Codex off Windows
- **WHEN** a codex review runs on Linux or macOS and the config file has `[windows] sandbox = "elevated"`
- **THEN** the command line adds no `windows.sandbox` setting

#### Scenario: agy isolation flags and deny settings
- **WHEN** a review runs on `agy`
- **THEN** the command line includes `--input-format stream-json`, `--output-format stream-json`, `--disable-slash-commands`, `--add-dir <checkout>`, and `--settings <file>` where `<file>` sets `permissions.deny` to block `write_file(*)`, `command(*)`, `read_url(*)`, `execute_url(*)`, `download_url(*)`, and `mcp(*)`

### Requirement: The size bound applies to the answer
The 2 MiB output bound SHALL apply to the review's answer, not to a route's event stream: claude's printed output; for codex the text of the last completed `agent_message` item in its `--json` event stream; for OMP the final message of the last `agent_end` event; and for `agy` the `response` (design) or serialized `structured_output` (pre-ship) of the last `result` event. A codex stream with no completed `agent_message` item, an OMP stream with no `agent_end` event, or an `agy` stream with no `result` event SHALL fail validation.

#### Scenario: Large OMP event stream with a small answer
- **WHEN** an OMP design review's event stream on stdout is 3 MiB and its final `agent_end` message is a 19 KB valid review
- **THEN** the run exits 0 and writes that 19 KB review

#### Scenario: OMP answer over the bound
- **WHEN** an OMP review's final `agent_end` message is larger than 2 MiB
- **THEN** the run exits non-zero with `status: invalid` and `output too large`, and no review file is written

#### Scenario: OMP stream without a final message
- **WHEN** an OMP review exits 0 but its event stream has no `agent_end` event
- **THEN** the run exits non-zero with `status: invalid`, and no review file is written

#### Scenario: Codex answer taken from the event stream
- **WHEN** a codex design review exits 0 after printing two completed `agent_message` items, the second a valid 19 KB review
- **THEN** the run exits 0 and writes that 19 KB review, and no file other than its own work files and the review file was written

#### Scenario: Codex answer over the bound
- **WHEN** a codex review's last completed `agent_message` item holds more than 2 MiB of text
- **THEN** the run exits non-zero with `status: invalid` and `output too large`, and no review file is written

#### Scenario: Codex stream without an answer
- **WHEN** a codex review exits 0 but its event stream has no completed `agent_message` item
- **THEN** the run exits non-zero with `status: invalid` naming the missing answer, and no review file is written

#### Scenario: agy answer over the bound
- **WHEN** an `agy` design review's `result` event holds a `response` larger than 2 MiB
- **THEN** the run exits non-zero with `status: invalid` and `output too large`, and no review file is written

### Requirement: Reviewer output is bounded while the CLI runs
While a reviewer CLI or probe runs, the review run SHALL bound its output: stderr 8 MiB; stdout 2 MiB on the claude route (the answer) and 64 MiB on codex, OMP, and `agy` (the event stream holding the answer). No route's answer is read from a file the CLI writes itself. Once one passes its bound, the process tree SHALL be stopped as at the deadline. The run fails with `status: invalid` and `output too large`, naming the stream, and writes no result file and no review record.

#### Scenario: Output within the bounds
- **WHEN** an OMP design review streams 3 MiB of events on stdout and 100 KB on stderr, and ends with a valid 19 KB answer
- **THEN** the run exits 0 and writes that review

#### Scenario: Runaway stdout
- **WHEN** a claude pre-ship review keeps printing to stdout and passes 2 MiB well before `review.timeout`
- **THEN** the reviewer process tree is stopped within 5 seconds of passing the bound, the run exits 3 with `status: invalid` and `output too large` naming stdout, no findings file or pre-ship record is written, and no other route runs

#### Scenario: Runaway stderr
- **WHEN** a codex review prints more than 8 MiB to stderr and nothing on stdout
- **THEN** the reviewer is stopped, the run exits 3 with `status: invalid` naming stderr, and the review file is byte-identical to before

#### Scenario: Codex event stream over the bound
- **WHEN** a codex review keeps printing events and its stdout passes 64 MiB while codex is still running
- **THEN** the reviewer is stopped within 5 seconds of passing the bound, and the run exits 3 with `status: invalid` and `output too large` naming stdout, writing no review

#### Scenario: Codex answer file over the bound
- **WHEN** the review run builds the codex command line for a design or pre-ship review
- **THEN** it has `--json` and no `-o` or `--output-last-message` argument, so codex writes no answer file and its answer is bounded as part of stdout

### Requirement: Each route's tools, features and extra flags are settings
A `review.routes.<route>` block for `codex`, `claude`, `omp`, or `agy` SHALL set that route's reviewer: `tools` (claude and OMP) replaces the default tool list, `disable` (codex) adds Codex features to turn off, and `args` adds flags after the fixed ones. An unset key SHALL keep the shipped default. Values SHALL be checked when settings are read, before any probe or reviewer starts.

#### Scenario: OMP tool list from settings
- **WHEN** `review.routes.omp.tools` is `[read, grep, glob, lsp]` and a review runs on `omp`
- **THEN** the OMP command line has `--tools read,grep,glob,lsp` and keeps `--no-skills`, `--no-extensions`, `--no-rules` and a new `--session-dir`

#### Scenario: Extra Codex feature disabled
- **WHEN** `review.routes.codex.disable` is `[apps]` and a review runs on `codex`
- **THEN** the command line has `--disable apps` in addition to every default `--disable` and keeps `-s read-only` and `--ignore-user-config`

#### Scenario: Extra flag passed
- **WHEN** `review.routes.claude.args` is `["--no-session-persistence"]` and a review runs on `claude`
- **THEN** the command line has `--no-session-persistence` after the fixed flags and before any prompt argument

#### Scenario: Key on the wrong route
- **WHEN** `review.routes.codex.tools` or `review.routes.agy.tools` is set, or `review.routes` names a route other than `codex`, `claude`, `omp`, or `agy`
- **THEN** `select` and `run` exit 1 with `error: bad_route_setting` naming the key and the keys that route accepts, and no probe or reviewer starts

#### Scenario: Wrong value type
- **WHEN** `review.routes.omp.tools` is the string `"read,grep"` instead of a list
- **THEN** `select` and `run` exit 1 with `error: bad_route_setting` naming `review.routes.omp.tools` and the expected list of names

### Requirement: A route setting that weakens isolation is refused
A route setting SHALL be refused when it names a tool on that route's refused list (tools that run code, edit or write files, reach the network, start agents or keep memory), names a Codex feature in `args` through `--enable`, or adds a flag that Specwright sets itself or that changes the sandbox, permissions, session, skills, rules, extensions, hooks or settings sources. The refusal SHALL be a stop before any probe or reviewer starts.

#### Scenario: Shell tool for claude
- **WHEN** `review.routes.claude.tools` is `[Read, Grep, Glob, Bash]`
- **THEN** `select` and `run` exit 1 with `error: route_setting_unsafe` naming `Bash` and `review.routes.claude.tools`, and no reviewer starts

#### Scenario: OMP write and memory tools
- **WHEN** `review.routes.omp.tools` names a refused write, execution, agent or memory tool, including `edit`, `write`, `bash`, `learn`, `manage_skill`, `find`, `eval`, `ast_edit`, `debug`, `github`, `checkpoint`, `rewind` or `retain`
- **THEN** the run exits 1 with `error: route_setting_unsafe` naming that tool

#### Scenario: Sandbox override in Codex args
- **WHEN** `review.routes.codex.args` contains `-s`, `--sandbox`, `--dangerously-bypass-approvals-and-sandbox`, its `--yolo` alias, `--approve-for-me`, its `--not-so-yolo` alias, `--enable`, `--profile` or `-c` with a `sandbox` key
- **THEN** the run exits 1 with `error: route_setting_unsafe` naming the flag, and no reviewer starts

#### Scenario: Protected Codex key set through its parent table or quoting
- **WHEN** `review.routes.codex.args` contains `-c` with `features={apps=true}`, `"features"."apps"=true`, `windows={sandbox="none"}` or ` sandbox_mode = "danger-full-access"`
- **THEN** the run exits 1 with `error: route_setting_unsafe` naming the protected key, and no reviewer starts

#### Scenario: Flag Specwright sets itself
- **WHEN** `review.routes.omp.args` contains `--session-dir`, `--continue`, `--resume` or `--tools`
- **THEN** the run exits 1 with `error: route_setting_unsafe` naming the flag and the setting to use instead where there is one

#### Scenario: User-supplied OMP trusted module
- **WHEN** `review.routes.omp.args` contains `--trusted-extension`, including its `--trusted-extension=<path>` form
- **THEN** `select` and `run` exit 1 with `error: route_setting_unsafe` naming that flag before any probe or reviewer starts, and write no receipt, result or record

#### Scenario: Protected flag in agy args
- **WHEN** `review.routes.agy.args` contains `-p`, `--print`, `--prompt`, `-i`, `--prompt-interactive`, `--settings`, `--dangerously-skip-permissions`, `--mode`, `--sandbox`, `--add-dir`, `--model`, `--effort`, `--agent`, `-c`, `--continue`, `-r`, `--conversation`, `--resume`, `--project`, `--new-project`, `--remote-agent`, `--remote-control`, `--input-format`, `--output-format`, `--json-schema`, `--disable-slash-commands`, `--log-file`, or `--print-timeout`
- **THEN** `select` and `run` exit 1 with `error: route_setting_unsafe` naming the flag before any probe or reviewer starts, and write no receipt, result or record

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
- **WHEN** `review.order` contains `agy`, the host is not `agy`, and `agy` is installed and passes its probe
- **THEN** selection chooses `agy` instead of rejecting it as an unknown route
