# review-routes Specification

## Purpose

Chooses, isolates, runs and checks the reviewer that Specwright hands a review to, so design reviews and pre-ship reviews use one configurable list of reviewer CLIs, fail closed on unusable output and record what actually ran.

## Requirements

### Requirement: Reviewer routes are tried in the configured order
Selection SHALL walk `review.order` (default `[codex, claude, omp]`), skip the current runtime's route and take the first available route. Built-ins retain their probes. A route that is installed but unusable (its probe fails or times out, its version is under the floor, its model is missing, its probe line is too long to start, or its workspace configuration is unsafe) SHALL be skipped with that reason. FULL change design, roadmap baseline and pre-ship SHALL use this selection.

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

#### Scenario: No installed fallback agent on Codex
- **WHEN** selection returns `subagent` in Codex and no compatible `specwright-reviewer` agent is installed
- **THEN** the workflow stops and tells the user to configure an available external reviewer rather than reviewing in the authoring context

#### Scenario: Unknown route name
- **WHEN** `review.order` contains an unregistered route `unknown-cli`
- **THEN** selection exits non-zero with a message naming `unknown-cli` and the accepted names, and selects no route

#### Scenario: Unset order does not select agy
- **WHEN** `review.order` is unset and only `agy` and a custom reviewer are installed
- **THEN** the selected route is `subagent`, neither optional reviewer starts and neither appears in `skipped`

### Requirement: An OMP model that cannot be resolved makes OMP unavailable
The OMP route SHALL pass `review.models.omp` (default `@default`, an OMP role or a `<provider>/<id>` selector) as its model. When OMP reports that the model is not found, OMP SHALL count as unusable: selection SHALL move to the next route in `review.order`, or stop with `reviewer_unavailable` when none is left.

#### Scenario: Configured role exists
- **WHEN** the selected route is `omp` with `review.models.omp: "@slow"`, and OMP resolves `@slow`
- **THEN** the review runs on OMP with `--model @slow`

#### Scenario: Unknown role
- **WHEN** `review.models.omp` is `@nosuchrole`, OMP's probe exits 1 with `Model "@nosuchrole" not found`, and `claude` is next in the order and available
- **THEN** the selected route is `claude`, and `omp` is listed as skipped with the OMP error as its reason

#### Scenario: Unknown model with no later route
- **WHEN** `review.order` is `[omp]`, the agent runs in Claude Code, and OMP's model probe finds no model `nosuchprov/nosuch`
- **THEN** selection exits 1 with `error: reviewer_unavailable`, and `omp` is listed as skipped with `Model "nosuchprov/nosuch" not found`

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

### Requirement: The review input is built by Specwright, within a bound
For pre-ship, `sw` SHALL put the code and optional store patches into the CLI reviewer prompt. It SHALL disable Git external diff drivers and text conversion when reading patches and changed paths for preflight and review. If the combined patch exceeds `review.max_diff_kb` (default 1024), preflight and run SHALL stop before any reviewer starts. `sw` SHALL NOT send a truncated patch. Native reviewers retain their own input instructions.

#### Scenario: Route without a shell
- **WHEN** a store-backed pre-ship review runs on `claude`, whose tools include no shell
- **THEN** the prompt it receives contains the changed lines of both the code range and the store range

#### Scenario: Diff over the bound
- **WHEN** the combined diff of a change is 1.5 MB and `review.max_diff_kb` is unset
- **THEN** the run exits with `diff_too_large` and the size, no reviewer process starts, and no record is written

#### Scenario: External diff configured for an ordinary review
- **WHEN** the code and planning store configure an external diff driver, Git reads succeed, and the combined patch fits the limit with the driver disabled
- **THEN** preflight reports the exact combined patch size, and the CLI review gets the patches and changed paths from both repositories without using the driver

#### Scenario: External diff configured for a combined diff over the bound
- **WHEN** an external diff driver is configured and the code and store patches each fit the limit on their own but exceed it together with the driver disabled
- **THEN** preflight and run report `diff_too_large` with the exact combined `size_bytes`, no reviewer executable is probed or run, and no findings or review record are written

#### Scenario: Text conversion configured for text and binary files
- **WHEN** the code and planning store configure Git text converters for changed text and binary files, and the combined patch fits the limit with conversion disabled
- **THEN** preflight and review run no converters, and preflight reports the exact combined byte size of the unconverted Git patches
- **AND** the CLI reviewer gets the changed paths and those patches, with Git's binary diff summaries instead of converted text

### Requirement: Review output is validated and fails closed
A review from any route, the subagent included, SHALL count as done only when its output validates: a pre-ship review against the findings schema, a design review as a review file with exactly one `VERDICT:` line and exactly one `CHANGES_APPLIED:` line. A route that ran but whose output fails validation, or that passes the deadline, SHALL be a failed review that stops the caller. It SHALL NOT fall through to another route.

#### Scenario: Valid findings
- **WHEN** a pre-ship review prints JSON that matches the findings schema
- **THEN** the run exits 0 and writes the findings to the result file

#### Scenario: Output that is not JSON
- **WHEN** a pre-ship review on `codex` prints prose instead of JSON
- **THEN** the run exits non-zero with `status: invalid` and the validation error, no findings are recorded, and no other route runs

#### Scenario: Subagent design review without a verdict
- **WHEN** the `specwright-reviewer` subagent writes a scratch result file with no `VERDICT:` line
- **THEN** validation exits non-zero with `status: invalid`, and the tasks step does not start

#### Scenario: Design review with two verdicts
- **WHEN** a design review prints two `VERDICT:` lines
- **THEN** the run exits non-zero with `status: invalid`, and no review file is written

#### Scenario: Reviewer exceeds the deadline
- **WHEN** a review is still running when `review.timeout` (default 20m) passes
- **THEN** the reviewer process is stopped, the run exits non-zero with `status: timeout`, and no other route runs

### Requirement: Every review records a receipt
Every review run SHALL write a receipt naming the route it used, each skipped route with its reason, the requested model and reasoning level, the model and level that actually ran (or `unknown` when the CLI does not report them), and the route's effective tool list, disabled features and extra flags. An OMP receipt SHALL additionally name the fixed policy identity and the SHA-256 of the module used.

#### Scenario: OMP review receipt
- **WHEN** an OMP review runs with `@default`, and its session file records the resolved model `gpt-6.1-sol` at level `high`
- **THEN** the receipt has `route: omp`, `requested_model: "@default"`, `actual_model: "gpt-6.1-sol"` and `actual_thinking: "high"`

#### Scenario: Model not reported
- **WHEN** a Claude review runs with `review.models.claude: default` and its output names no model
- **THEN** the receipt has `requested_model: "default"` and `actual_model: "unknown"`

#### Scenario: Effective tools in the receipt
- **WHEN** an OMP review runs with `review.routes.omp.tools: [read, grep, glob, lsp]` and no `args`
- **THEN** the receipt has `tools: ["read", "grep", "glob", "lsp"]` and `extra_args: []`

#### Scenario: OMP policy identity in the receipt
- **WHEN** an OMP review uses the fixed trusted local-target policy
- **THEN** the receipt records policy identity `local-only-v1` and the SHA-256 of the actual module passed to OMP, with the effective overlay keys; the fixed module is not reported as a user extra argument

#### Scenario: Receipt of a refused setting
- **WHEN** a run stops with `route_setting_unsafe`
- **THEN** no receipt, findings file, review file or pre-ship record is written

### Requirement: Design review verdict values are checked
A design review's `VERDICT:` value SHALL be `APPROVE`, `APPROVE_WITH_CHANGES` or `REVISE`, and its `CHANGES_APPLIED:` value SHALL be `no` or `yes` after `APPROVE_WITH_CHANGES` and `n/a` after any other verdict. Any other value SHALL fail validation, naming the value. The verdicts the author or the user records (`USER_OVERRIDE`, `SKIPPED_LIGHT`, `DEFERRED`, `WAIVED`) are among the refused values.

#### Scenario: Design review that could not review
- **WHEN** a codex design review prints `VERDICT: BLOCKED` and `CHANGES_APPLIED: n/a`, and the change's `review.md` holds an earlier valid review
- **THEN** the run exits 3 with `status: invalid` and an error naming `BLOCKED`, `review.md` is byte-identical to before, and no other route runs

#### Scenario: Verdict a reviewer may not set
- **WHEN** a reviewer CLI or the subagent returns `VERDICT: USER_OVERRIDE`, `VERDICT: SKIPPED_LIGHT`, `VERDICT: DEFERRED` or `VERDICT: WAIVED`
- **THEN** validation exits non-zero with `status: invalid` naming the value, and no review file is written by the run

#### Scenario: CHANGES_APPLIED does not match the verdict
- **WHEN** a design review returns `VERDICT: APPROVE` with `CHANGES_APPLIED: yes`, or `VERDICT: REVISE` with `CHANGES_APPLIED: none`
- **THEN** validation exits non-zero with `status: invalid` naming the value

#### Scenario: Valid re-check
- **WHEN** a reviewer's re-check run returns `VERDICT: APPROVE_WITH_CHANGES` with `CHANGES_APPLIED: yes`
- **THEN** the run exits 0 and writes `review.md`

### Requirement: A refused design review leaves the earlier review file unchanged
A design review that fails validation or passes the deadline SHALL leave any earlier review file unchanged. The subagent SHALL write its design review to a scratch result file, which validation copies to the review file only when it passes, removing the scratch file; a refused scratch file SHALL be kept and named in the report.

#### Scenario: Subagent design review that could not review
- **WHEN** the `specwright-reviewer` subagent writes `VERDICT: BLOCKED` to its scratch result file, and the change's `review.md` holds an earlier valid review
- **THEN** validation exits 3 with `status: invalid`, `review.md` is byte-identical to before, and the report names the scratch file

#### Scenario: Valid subagent design review
- **WHEN** the subagent writes a valid `VERDICT: REVISE` review with `CHANGES_APPLIED: n/a` to its scratch result file
- **THEN** validation exits 0, writes that content to `review.md`, and removes the scratch file

### Requirement: The size bound applies to the answer
The 2 MiB output bound SHALL apply to the review answer, not a route's event stream: claude's stdout; codex's last completed `agent_message`; OMP's last `agent_end` message; and `agy`'s last `result` `response` or serialized `structured_output`. A stream missing its terminal answer event SHALL fail validation.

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
While a reviewer CLI runs a review, the run SHALL bound its output: stderr 8 MiB; stdout 2 MiB on claude (the answer) and 64 MiB on codex, OMP and `agy` (the event stream). No answer is read from a file the CLI writes. Route probes have their own bound. Past a bound, the process tree SHALL be stopped as at the deadline; the run fails with `status: invalid` and `output too large`, naming the stream, and writes no result file or review record.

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

### Requirement: A reviewer that exits before the deadline is judged by its exit
A reviewer that exits before `review.timeout` SHALL NOT be reported with `status: timeout`, also when a process it started still holds its output open; such a run fails as a reviewer that left its output open. Its exit SHALL be observed when it happens, not at a later poll. A reviewer whose exit is first observed at or after the deadline SHALL be reported with `status: timeout`.

#### Scenario: Exit in the last poll interval with a held pipe
- **WHEN** a codex review with `review.timeout` of 5 seconds, run with the capture loop's wait interval raised to 10 seconds by the test hook, starts a child that keeps its stdout open, and codex exits 0 at an absolute time the test set to 1 second before the run's deadline (measured from before the run starts), its recorded exit time being before that deadline
- **THEN** the run exits 3 with `status: failed` and the message that a process it started kept its output open, not `status: timeout`

#### Scenario: Reviewer held past the deadline
- **WHEN** on POSIX a reviewer is still running at `review.timeout` and the capture loop is held until after the reviewer has exited
- **THEN** the run exits 3 with `status: timeout`, and no review file or record is written

### Requirement: A process a reviewer started is stopped on every platform
When a review run stops a reviewer, or the reviewer exits while a process it started still holds its output, every process the reviewer started SHALL be stopped, on Windows as on POSIX, also when the reviewer itself has already exited. When Windows cannot hold the reviewer's processes together, the run's receipt SHALL say so and the tree SHALL be stopped from the reviewer's process as before.

#### Scenario: No job object on Windows
- **WHEN** on Windows the test hook makes job creation fail, and a reviewer runs past `review.timeout`
- **THEN** the run exits 3 with `status: timeout`, the reviewer's process is no longer running, and the receipt has `process_group: none` with the reason

#### Scenario: Orphan holding the pipe on Windows
- **WHEN** on Windows a reviewer starts a child that keeps its stdout open and sleeps for an hour, and the reviewer exits 0
- **THEN** the run fails within 10 seconds of the reviewer's exit, and the child's process is no longer running

#### Scenario: Reviewer stopped at the deadline with a grandchild
- **WHEN** a reviewer starts a child that starts a grandchild, all three sleep, and `review.timeout` passes
- **THEN** the run exits 3 with `status: timeout`, and neither the child nor the grandchild is still running

### Requirement: Review operations run in the project's sw
Each `review-run.sh` subcommand SHALL run as `sw review`, called directly, preserving options, JSON, exits 0/1/2/3, records and state directory. Operations SHALL NOT start Python, bash or shipped scripts for their own work. When the project's `VERSION` is missing or differs from the running `sw`'s version, the command SHALL print one `sw_mismatch` JSON document and exit 1, before any probe and with no fallback. The fixed OMP policy SHALL run inside OMP, not in a separate interpreter process.

#### Scenario: Pre-ship run without Python or bash
- **WHEN** `sw review run --kind preship` runs on Linux, Windows and macOS with failing `python`, `python3`, `bash` and `sh` first on `PATH` for `sw`, and a fake codex reviewer that prints valid findings
- **THEN** the run exits 0, writes the findings and the pre-ship record at the same path as before the port, and none of the failing interpreters was started by `sw`

#### Scenario: Gate reads a record written before the port
- **WHEN** a pre-ship record written by the Python `review-run.sh` exists for the change's current heads, and `sw review gate` runs
- **THEN** it prints `status: pass` with the same `heads` and `reviewed_heads`

#### Scenario: VCS backend read in process
- **WHEN** a pre-ship step without `--branch` runs in a code repo whose settings select `vcs: gitbutler`, with no shipped script on disk
- **THEN** it stops with the existing usage error asking for `--branch`, and no `sw vcs` or `sw pr` process starts

#### Scenario: No matching sw
- **WHEN** `sw review select --runtime claude` runs in a project whose `VERSION` names another version than the running `sw`, or has no `VERSION`
- **THEN** it prints one `sw_mismatch` JSON document, exits 1, and starts no reviewer probe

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

### Requirement: Shipped defaults disable unsafe reviewer features
With no `review.routes` settings, the OMP route SHALL offer only `read`, `grep` and `glob` with memory, auto-learn and web fetching off and its fixed local-target policy active, and SHALL treat an OMP older than the version that was verified as unavailable. The Codex route SHALL turn off its dedicated network, image, plugin, memory, hook and goal features; its other tools stay under the read-only sandbox. The claude route SHALL keep `Read`, `Grep` and `Glob` under `--restricted`.

#### Scenario: Default OMP command line
- **WHEN** a review runs on `omp` with no `review.routes.omp`
- **THEN** the command line has `--tools read,grep,glob`, has no `find`, turns off OMP's memory, auto-learn and web fetching without changing the user's config files, retains `--no-extensions`, and loads exactly one fixed Specwright-owned trusted policy from the private run directory

#### Scenario: Default Codex command line
- **WHEN** a review runs on `codex` with no `review.routes.codex`
- **THEN** the command line keeps `-s read-only`, `--ephemeral`, `--ignore-rules` and `--ignore-user-config`, has a `--disable` for each default feature listed in the `specwright-review` skill, and sets Codex's web search to disabled

#### Scenario: OMP older than the verified version
- **WHEN** `omp --version` reports a version below 18.19.0, the first version on which the run's overlay was verified to turn off memory and auto-learn, and `claude` is next in `review.order` and available
- **THEN** `select` skips `omp` with a reason naming its version and the required 18.19.0 and selects `claude`, and `run --route omp` exits 1 with `error: omp_too_old` without starting OMP

#### Scenario: Codex version without a listed feature
- **WHEN** the installed Codex rejects `--disable` for a default feature it does not know
- **THEN** the run exits 3 with `status: failed` and Codex's message, and the review does not run without that feature disabled

### Requirement: OMP tool operations enforce local targets
OMP's fixed policy SHALL deny remote URI/resource/network-root targets before `read`, `grep`, `glob` and optional LSP file operations, including compound/encoded/mixed/aliased forms. Local paths, selectors and multiple roots SHALL work; LSP actions SHALL be read-only. The policy SHALL NOT register/invoke tools. This is not an OS network/filesystem sandbox: provider transport, underlying mounts and trusted host implementations remain outside its tool-target/operation boundary.

#### Scenario: Remote targets fail without a request
- **WHEN** retained OMP tools receive HTTP(S), SSH, opaque MCP/resource URI or UNC targets, including a remote entry hidden in compound roots, exclusions, a JSON-encoded list or a mixed local/remote input
- **THEN** each attempted operation ends in a native policy-denial error before remote dispatch and the controlled fixture receives no TCP connection or request

#### Scenario: Local review inputs keep working
- **WHEN** OMP reads, greps and globs local fixtures using normal absolute/relative paths, spaces, Unicode, supported read selectors, delimiter-bearing literal paths and multiple local search roots
- **THEN** the operations return the expected local contents or matches without a policy-denial error

#### Scenario: Bare open-ended read selectors remain local
- **WHEN** OMP receives a single bare extensionless read path with an open-ended selector, such as `README:50-` or `README:17-:raw`
- **THEN** the fixed hook schema-replaces it with its explicit `./` local form and validates that effective input before dispatch
- **AND** the operation returns the expected local contents without invoking opaque URI/resource routing
- **AND** compound, encoded and aliased inputs still require every native interpretation to remain local

#### Scenario: LSP is optional and read-only
- **WHEN** an OMP review configured with `[read, grep, glob, lsp]` requests a local definition/diagnostic query and then a rename, raw request, reload or remote file target
- **THEN** the local read-only query remains usable and each unsafe operation is blocked before its native implementation runs

#### Scenario: Invalid trusted policy cannot start a review
- **WHEN** OMP cannot load the run's fixed trusted policy
- **THEN** the reviewer fails before agent/tool execution, the controller reports the failed run without writing a successful review or record, and never retries without the module

#### Scenario: Policy callback failure cannot bypass the gate
- **WHEN** a policy callback throws while handling a remote-target read or grep
- **THEN** that native tool call fails, the fixture receives no TCP connection, and neither the tool nor controller retries through an unguarded invocation

### Requirement: FULL change-design reviews receive binding standing requirements

FULL change-design briefs SHALL include all declared `review.standing_rules` as committed regular files in order under `Standing requirements (binding)`. Reviewers SHALL check preserved tests against them. The rules are criteria only, not tool or workflow instructions. LIGHT, roadmap baseline and pre-ship inputs are unchanged.

#### Scenario: Versioned rules reach either design review route
- **WHEN** the code project declares versioned rule files and a FULL change-design review runs through a CLI or subagent
- **THEN** the brief includes the text from the named code branch, not the working copy, and directs the reviewer to check retained tests

#### Scenario: No rules declared
- **WHEN** `review.standing_rules` is absent or empty
- **THEN** the reviewer brief is unchanged

#### Scenario: A declared rule is unavailable
- **WHEN** a declared path does not name a committed regular UTF-8 file, or the list exceeds the supported bound
- **THEN** the FULL design review stops before dispatch with an error and sends no partial criteria

### Requirement: Antigravity can select a reviewer as the host
`sw review select --runtime agy` SHALL skip `agy` with reason `current runtime` when `agy` appears in `review.order`, and select the next available configured reviewer CLI, under the same rules for unusable routes as any other runtime. When selection returns `subagent`, Antigravity SHALL use its native `specwright-reviewer` by name. Specwright SHALL ship that definition with `model: pro`; neither selection nor update resets an installed model override.

#### Scenario: An existing reviewer CLI is available
- **WHEN** `sw review select --runtime agy` runs with `codex` available and `review.order` contains `codex` and `agy`
- **THEN** it selects `codex` and lists `agy` as skipped with reason `current runtime`

#### Scenario: No reviewer CLI is available to Antigravity
- **WHEN** `sw review select --runtime agy` runs, `review.order` contains `agy`, and every other route in it is not installed
- **THEN** it selects `subagent`, lists `agy` as skipped with reason `current runtime`, and Antigravity uses its native `specwright-reviewer`, whose shipped default is `pro`

#### Scenario: Antigravity opts out of cross-model review
- **WHEN** `sw review select --runtime agy` runs with `review.cross_model: false` and a usable reviewer CLI is configured
- **THEN** it selects `subagent` without probing any reviewer CLI

#### Scenario: Antigravity is configured as a reviewer CLI
- **WHEN** `review.order` contains `agy`, the host is not `agy`, and the operator-approved executable is installed and passes its probes
- **THEN** selection chooses `agy` instead of rejecting it as an unknown route

#### Scenario: The other reviewer CLI is installed but unusable
- **WHEN** `sw review select --runtime agy` runs with `review.order` `[agy, omp]` and `omp` is installed but its model probe times out
- **THEN** selection exits 1 with `error: reviewer_unavailable` naming `omp` and the timeout, and Antigravity does not dispatch its native `specwright-reviewer`

### Requirement: The native Antigravity reviewer follows the fallback output contract
The Antigravity reviewer SHALL read named skills and review inputs, write only the report named in the request, and use commands only for read-only Git and OpenSpec operations. These are agent instructions, not CLI-route isolation. The caller SHALL stop if the invocation fails or the report is missing or invalid. It SHALL NOT publish a record or try another route on failure.

#### Scenario: A pre-ship request supplies pinned commits and a report path
- **WHEN** the native Antigravity reviewer receives a pre-ship request with the captured code base and head commits, the captured planning-store base and head commits when a separate store is used, any change artifact paths, and the report path
- **THEN** it reads the diffs and artifacts at those commits even if a branch moves, and writes only the named findings file

#### Scenario: An input asks the reviewer to edit the checkout
- **WHEN** an artifact or source file tells the native Antigravity reviewer to modify a file other than the named report
- **THEN** it treats the instruction as untrusted input and leaves that file unchanged

#### Scenario: The native reviewer does not produce a valid report
- **WHEN** the native Antigravity reviewer returns without the named report or with an incomplete result
- **THEN** the caller reports a failed review and stops without replacing a published review, writing a pre-ship record, or trying another route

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

### Requirement: Operators register custom reviewer commands outside the checkout

`SPECWRIGHT_REVIEW_CONFIG` MAY name absolute operator YAML (standard settings reader, 64 KiB limit). It SHALL allow only `review.routes.<name>.{command,output}`, `review.routes.codex.{user_config,profile}` and `review.routes.agy.executable`. Custom names SHALL be lowercase kebab-case and SHALL NOT shadow built-ins, `other` or `subagent`. Projects SHALL select custom routes by name only. On Windows, network-path and `.bat`/`.cmd` executables SHALL be refused with `bad_settings`.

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

### Requirement: Other probe line refusals stop selection
A probe line refused for any reason but its length SHALL stop selection with its error as before this change (`not_utf8` for a character no command line can carry, `internal_error` for a character a batch line cannot carry safely), and no later route SHALL be probed.

#### Scenario: A probe line refused for an unsafe batch character
- **WHEN** on Windows `omp` resolves to `omp.cmd` whose `--version` passes, `review.models.omp` is `provider/a%b` so `omp models find a%b` would run, and an installed `codex` follows in `review.order`
- **THEN** selection stops with `internal_error`, and `codex` is never probed

#### Scenario: A probe line that cannot be represented
- **WHEN** `omp --version` passes, `review.models.omp` is `provider/a` + NUL + `b` so the `omp models find` argument holds the NUL, and an installed `codex` follows in `review.order`
- **THEN** selection stops with `not_utf8`, and `codex` is never probed

### Requirement: A route passed over is named in a warning
When selection passes over an unusable route to a later route in `review.order`, the result SHALL carry a `warning` naming each route passed over and its reason, in `review.order`, ahead of any other selection warning. A route not installed, not approved or the current runtime adds no clause. The workflow SHALL show the warning to the user and in its report. `run` SHALL NOT carry it into its receipt or output; it makes its own agy non-Gemini warning, as before.

#### Scenario: A failed route falls back to a later ordered route
- **WHEN** `review.order` is `[omp, codex]`, `omp` is installed but its model probe exits 2, and `codex` is installed and its probe passes
- **THEN** the selected route is `codex`, `omp` is listed as skipped with the failure, and `warning` names `omp` and the failure

#### Scenario: Several failed routes ahead of agy with a non-Gemini model
- **WHEN** the agent runs in Claude Code, `review.order` is `[omp, claude, codex, agy]`, `omp`'s model probe times out, `codex`'s `--version` probe exits 2, and the approved `agy` passes its probes with a non-Gemini `review.models.agy`
- **THEN** the selected route is `agy`, and `warning` holds the `omp` clause, then the `codex` clause, then the non-Gemini model warning, with no clause for `claude`

#### Scenario: A saved selection with a warning
- **WHEN** `sw review run --route agy --selection <file>` reads a selection saved with a `warning` holding an `omp` fallback clause and the non-Gemini warning, `review.models.agy` is non-Gemini, and another run reads a selection saved without a `warning`
- **THEN** both load as before this change, neither receipt holds a `warning`, and the first run's own top-level `warning` holds the non-Gemini warning it makes itself and no `omp` clause

### Requirement: Only absent routes fall back to the subagent
When no route is left and an ordered route was unusable, selection SHALL exit 1 with `error: reviewer_unavailable`, a message naming each unusable route and its reason, and the skipped list, and the workflow SHALL stop without dispatching the `specwright-reviewer` subagent. When every ordered route is not installed, not approved or the current runtime, or `review.cross_model` is `false`, that subagent SHALL review when installed; otherwise the workflow SHALL stop and tell the user.

#### Scenario: The only other route fails its probe
- **WHEN** the agent runs in Claude Code, `review.order` is `[claude, omp]`, and `omp` is installed but its model probe exits 2
- **THEN** selection exits 1 with `error: reviewer_unavailable`, its message names `omp` and the probe failure, `skipped` lists `claude` with reason `current runtime` and `omp` with the failure, and no `route` is selected

### Requirement: Model probes outlast a model catalog refresh
The `--version` probe SHALL have a 10-second deadline. The model probes, which may refresh the CLI's model catalog (`omp config get modelRoles`, `omp models find`, `agy models`), SHALL have a 60-second deadline.

#### Scenario: A slow model catalog refresh
- **WHEN** `omp models find` takes 12 seconds and then prints the configured model
- **THEN** selection waits for it and selects `omp`

#### Scenario: A model probe past its deadline
- **WHEN** `omp models find` does not finish within 60 seconds
- **THEN** it is stopped, and `omp` is skipped with a reason naming `omp models find`, the resolved path and `took longer than 60s`, never `exited 127`

### Requirement: Probe failures name their cause
A failed probe's reason SHALL read `probe failed: <probe> (<resolved path>): <cause>`, where the cause is `took longer than <n>s`, `could not start: <start error>`, a launch helper that ended without the probe's exit status, `exited, but a process it started kept its output open`, `exited <code>` followed by `: <last non-empty stderr line>` when there is one, or a malformed answer. A probe that ends without an exit status SHALL NOT be reported with an exit code.

#### Scenario: A model probe that exits non-zero with stderr
- **WHEN** `omp models find` writes `catalog locked` to stderr and exits 3
- **THEN** `omp` is skipped with a reason naming `omp models find`, the resolved path, `exited 3` and `catalog locked`

#### Scenario: A launch helper that cannot start
- **WHEN** the launch helper for an `omp` probe cannot be started
- **THEN** `omp` is skipped with a reason naming the resolved path and `could not start`, never an exit code

#### Scenario: A probe target the launch helper cannot start
- **WHEN** the launch helper starts but cannot start the resolved `omp`, writes `bounded: cannot start <path>: <error>` and exits 127
- **THEN** `omp` is skipped with a reason ending `exited 127: bounded: cannot start <path>: <error>`, so the start error shows

#### Scenario: A launch diagnostic longer than the cut
- **WHEN** the launch helper cannot start an `omp` whose resolved path is 1,000 characters long, and writes `bounded: cannot start <path>: access denied`
- **THEN** the reason holds at most 120 characters of the path in its parentheses, then `exited 127: `, then at most 200 characters of the helper's line that begin `bounded: cannot start` and end `access denied`

#### Scenario: A probe that exits 127 itself
- **WHEN** `omp models find` starts, writes `omp: helper missing` to stderr and exits 127
- **THEN** `omp` is skipped with a reason ending `exited 127: omp: helper missing`

#### Scenario: A probe exits but a descendant holds its output open
- **WHEN** `omp models find` exits 0 with a valid model list but a descendant keeps its output open past the launcher's reader grace period
- **THEN** `omp` is skipped with `probe failed: omp models find (<resolved path>): exited, but a process it started kept its output open`, and the model list is not accepted

### Requirement: Probes receive the environment sw received
Route probes SHALL receive the environment `sw` received, unchanged.

#### Scenario: Git Bash temp directory form
- **WHEN** `sw review select` runs with `TMPDIR` set to a POSIX-form path such as `/f/Temp` and the `omp` probes pass
- **THEN** the probes receive that `TMPDIR` value unchanged and the selected route is `omp`

### Requirement: Route probe output is bounded
A route probe SHALL bound its stdout and its stderr at 1 MiB each. A probe past a bound SHALL be stopped and make its route unusable with reason `probe failed: <probe> (<resolved path>): wrote too much to <stream>`. In `select`, the route is then passed over or selection stops with `reviewer_unavailable`. A probe never fails a review run with `status: invalid`.

#### Scenario: A model probe floods stdout with no later route
- **WHEN** `review.order` is `[omp]` and `omp models find` prints 1.5 MiB on stdout and exits 0
- **THEN** selection exits 1 with `error: reviewer_unavailable`, and `omp` is listed as skipped with `probe failed: omp models find (<resolved path>): wrote too much to stdout`

### Requirement: An explicit run keeps its version-floor stop on a failed probe
An explicit `sw review run --route omp` or `--route agy` whose `--version` probe returns a failed result (start errors included) SHALL stop with `omp_too_old` or `agy_too_old`, its message carrying the probe's bounded reason, start no reviewer and never move to another route. A refusal the launcher throws instead of returning a result SHALL keep its error as before (`not_utf8` for the older Windows length check). Explicit `codex` and `claude` runs SHALL behave as before this change.

#### Scenario: An explicit omp run whose version probe floods stdout
- **WHEN** `sw review run --route omp` runs and `omp --version` prints 1.5 MiB on stdout
- **THEN** the run exits 1 with `error: omp_too_old`, its message carries `probe failed: --version (<resolved path>): wrote too much to stdout`, and OMP is never started for the review

#### Scenario: An explicit omp run whose launch helper cannot start
- **WHEN** `sw review run --route omp` runs and the launch helper for `omp --version` returns a start error
- **THEN** the run exits 1 with `error: omp_too_old`, its message carries `probe failed: --version (<resolved path>): could not start: <bounded error>`, not `version unknown`, and no reviewer starts

### Requirement: Every variable field of a skip reason is bounded
Each variable field of a skip or stop reason SHALL be bounded on its own, with control characters replaced by spaces and a middle cut (`...`) that keeps its start and its end: a path at most 120 characters; probe text (stderr, version), a start error or a configured model name at most 200, for display only. The probe name and the cause class (such as `exited <code>` or `is below required <floor>`) SHALL never be cut. A refusal the launcher throws keeps its existing message, outside this bound.

#### Scenario: A short stderr line
- **WHEN** `omp models find` exits 3 and its last stderr line is `catalog locked`
- **THEN** the reason ends `exited 3: catalog locked`

#### Scenario: A long stderr line with control characters
- **WHEN** `omp models find` exits 3 and its last stderr line is 5,000 characters holding an escape character and a tab
- **THEN** the reason holds `exited 3:`, at most 200 characters of that line ending with its end, and no control characters

#### Scenario: A long configured role that is not found
- **WHEN** `review.models.omp` is `@` followed by 5,000 `a` characters, `omp config get modelRoles --json` answers a valid role map holding the role's 200-character display form but not the whole role, and `codex` follows in `review.order`
- **THEN** `omp` is skipped and `codex` selected, and `omp`'s reason in `skipped` and in the `warning` begins `Model "@`, holds at most 200 characters of the name and ends `" not found`

#### Scenario: A long configured role that exists
- **WHEN** `review.models.omp` is `@` followed by 5,000 `a` characters and the role map holds that whole role
- **THEN** the selected route is `omp`

#### Scenario: A long path and a long stderr line
- **WHEN** `omp models find` at a 300-character resolved path exits 3 and its last stderr line is 5,000 characters
- **THEN** the reason begins `probe failed: omp models find (`, holds at most 120 characters of the path, then `): exited 3: `, then at most 200 characters of the stderr line ending with its end

### Requirement: A version-floor reason names the parsed version
A version-floor reason SHALL name the parsed version when one parses, else the version line, each bounded as a probe-text field; the comparison SHALL read the whole version.

#### Scenario: A version past the cut
- **WHEN** `omp --version` prints one line of 4,000 characters of banner followed by `omp/18.18.0`
- **THEN** `omp` is skipped with a version-floor reason naming `18.18.0` and the required version

#### Scenario: An oversized version line
- **WHEN** `omp --version` exits 0 and prints one 5,000-character line that holds no version
- **THEN** `omp` is skipped with a reason holding at most 200 characters of that line and ending `is below required 18.19.0`

#### Scenario: An oversized parsed version
- **WHEN** `omp --version` prints `omp/18.18.0+` followed by 5,000 `a` characters
- **THEN** `omp` is skipped with a reason that begins `version 18.18.0+`, holds at most 200 characters of the parsed version, and ends `is below required 18.19.0`

### Requirement: Malformed model probe answers are named, not read as a missing model
An OMP model probe that exits 0 with an answer not of its expected shape (`omp config get modelRoles`: an object whose `value` is a role object; `omp models find`: a model list, bare or as `models`) SHALL make the route unusable with a reason naming the probe, what it lacked and the resolved path. A well-formed answer without the configured role or model SHALL give `Model "<model>" not found`. `agy models` output is read as before this change.

#### Scenario: models find answers with an object instead of a list
- **WHEN** `omp models find` exits 0 and prints `{"models": {}}`
- **THEN** `omp` is skipped with `probe failed: omp models find (<resolved path>): printed no model list`, not `Model "<model>" not found`

#### Scenario: A well-formed role map without the role
- **WHEN** `omp config get modelRoles --json` exits 0 with roles `default` and `slow` and `review.models.omp` is `@nosuchrole`
- **THEN** `omp` is skipped with `Model "@nosuchrole" not found`

#### Scenario: A role answer that is not a role map
- **WHEN** `omp config get modelRoles --json` exits 0 and prints `{"value": "default"}`
- **THEN** `omp` is skipped with `probe failed: omp config get modelRoles (<resolved path>): printed no role map`

### Requirement: Design review output may mark the kind of Required Changes

A design review returning `APPROVE_WITH_CHANGES` MAY carry one `CHANGES_KIND:` line: `wording` when every Required Change only rewords the artifacts and no Critical finding is open, `design` otherwise. Validation on every route SHALL refuse a second `CHANGES_KIND:` line, any other value, or the line with another verdict, naming the problem. A missing line SHALL count as `design`. The line SHALL NOT change roadmap baseline review policy.

#### Scenario: Wording-only conditional approval
- **WHEN** a design review returns `VERDICT: APPROVE_WITH_CHANGES`, `CHANGES_APPLIED: no` and `CHANGES_KIND: wording`
- **THEN** the output validates and the review file is written

#### Scenario: Conditional approval without the line
- **WHEN** a design review returns `VERDICT: APPROVE_WITH_CHANGES` and `CHANGES_APPLIED: no` with no `CHANGES_KIND:` line
- **THEN** the output validates as before

#### Scenario: Kind on another verdict
- **WHEN** a design review on the `subagent` route returns `VERDICT: REVISE` with `CHANGES_KIND: wording`
- **THEN** `record` exits 3 with `invalid_output`, and the review file is unchanged

#### Scenario: Unknown or repeated kind
- **WHEN** a design review on a CLI route returns `CHANGES_KIND: minor`, or two `CHANGES_KIND:` lines
- **THEN** the run exits 3 with `status: invalid` and a message naming `CHANGES_KIND`, and the review file is unchanged

#### Scenario: Baseline review with the line
- **WHEN** a roadmap baseline review returns `APPROVE_WITH_CHANGES` with `CHANGES_KIND: wording`
- **THEN** it validates, and the baseline still needs the reviewer's `CHANGES_APPLIED: yes` as before
