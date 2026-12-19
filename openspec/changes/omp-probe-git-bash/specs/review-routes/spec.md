# Spec Delta

## MODIFIED Requirements


### Requirement: Reviewer routes are tried in the configured order
Selection SHALL walk `review.order` (default `[codex, claude, omp]`), skip the current runtime's route and take the first available route. Built-ins retain their probes. A route that is installed but cannot be used (its probe fails or times out, its version is below the floor, its configured model is not found, its probe line is too long to start, or its workspace configuration is unsafe) SHALL be skipped with that reason. A probe line refused for any other reason SHALL stop selection with its error as before this change (`not_utf8` for a character no command line can carry, `internal_error` for a character a batch line cannot carry safely), and no later route SHALL be probed. When selection passes over such a route to a later route in `review.order`, the result SHALL carry a `warning` naming each route passed over and its reason, in `review.order`, ahead of any other selection warning; a route skipped as not installed, not approved or the current runtime adds no clause. The warning belongs to the `select` output: the workflow SHALL show it to the user and in its report, and `run` SHALL NOT carry it into its receipt or its own output. `run` SHALL make its own agy non-Gemini warning beside the receipt, from its own settings, as before this change. When no route is left and at least one ordered route was skipped as unusable, selection SHALL exit 1 with `error: reviewer_unavailable`, a message naming each unusable route and its reason, and the skipped list, and the workflow SHALL stop and tell the user without dispatching the `specwright-reviewer` subagent. When no route is left only because every ordered route is not installed, not approved or the current runtime, or `review.cross_model` is `false`, the `specwright-reviewer` subagent SHALL review when installed. Otherwise the workflow SHALL stop and tell the user. FULL change design, roadmap baseline and pre-ship SHALL use this selection.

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

#### Scenario: The only other route fails its probe
- **WHEN** the agent runs in Claude Code, `review.order` is `[claude, omp]`, and `omp` is installed but its model probe exits 2
- **THEN** selection exits 1 with `error: reviewer_unavailable`, its message names `omp` and the probe failure, `skipped` lists `claude` with reason `current runtime` and `omp` with the failure, and no `route` is selected

#### Scenario: A failed route falls back to a later ordered route
- **WHEN** `review.order` is `[omp, codex]`, `omp` is installed but its model probe exits 2, and `codex` is installed and its probe passes
- **THEN** the selected route is `codex`, `omp` is listed as skipped with the failure, and `warning` names `omp` and the failure

#### Scenario: Several failed routes ahead of agy with a non-Gemini model
- **WHEN** the agent runs in Claude Code, `review.order` is `[omp, claude, codex, agy]`, `omp`'s model probe times out, `codex`'s `--version` probe exits 2, and the approved `agy` passes its probes with a non-Gemini `review.models.agy`
- **THEN** the selected route is `agy`, and `warning` holds the `omp` clause, then the `codex` clause, then the non-Gemini model warning, with no clause for `claude`

#### Scenario: A probe line refused for an unsafe batch character
- **WHEN** on Windows `omp` resolves to `omp.cmd` whose `--version` passes, `review.models.omp` is `provider/a%b` so `omp models find a%b` would run, and an installed `codex` follows in `review.order`
- **THEN** selection stops with `internal_error`, and `codex` is never probed

#### Scenario: A probe line that cannot be represented
- **WHEN** `omp --version` passes, `review.models.omp` is `provider/a` + NUL + `b` so the `omp models find` argument holds the NUL, and an installed `codex` follows in `review.order`
- **THEN** selection stops with `not_utf8`, and `codex` is never probed

#### Scenario: A saved selection with a warning
- **WHEN** `sw review run --route agy --selection <file>` reads a selection saved with a `warning` holding an `omp` fallback clause and the non-Gemini warning, `review.models.agy` is non-Gemini, and another run reads a selection saved without a `warning`
- **THEN** both load as before this change, neither receipt holds a `warning`, and the first run's own top-level `warning` holds the non-Gemini warning it makes itself and no `omp` clause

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

### Requirement: Reviewer output is bounded while the CLI runs
While a reviewer CLI runs a review, the review run SHALL bound its output: stderr 8 MiB; stdout 2 MiB on the claude route (the answer) and 64 MiB on codex, OMP, and `agy` (the event stream holding the answer). No route's answer is read from a file the CLI writes itself. Route probes are bounded separately (Route probe output is bounded). Once one passes its bound, the process tree SHALL be stopped as at the deadline. The run fails with `status: invalid` and `output too large`, naming the stream, and writes no result file and no review record.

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

## ADDED Requirements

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

