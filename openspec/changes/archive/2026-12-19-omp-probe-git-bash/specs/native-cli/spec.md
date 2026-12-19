# Spec Delta

## MODIFIED Requirements

### Requirement: sw reports its version and interface version
`sw version --json` SHALL print exactly one JSON object on stdout with `version`, the Specwright version the binary was built from (the `VERSION` file at build time), and `interface`, a positive integer that changes whenever a command's arguments, JSON output or exit codes change incompatibly. It SHALL exit 0. This change sets `interface` to 4: `sw review select` now exits 1 with `reviewer_unavailable` where it returned `subagent`.

#### Scenario: Version report of a CI build
- **WHEN** `sw version --json` runs on a binary CI built from a tree whose `VERSION` reads `0.23.0`
- **THEN** stdout is one JSON object with `"version": "0.23.0"` and `"interface": 4`, stderr is empty and the exit status is 0

#### Scenario: Unknown command or flag
- **WHEN** `sw` runs with no arguments, an unknown command such as `sw frobnicate`, or `sw version --bogus`
- **THEN** it prints a usage line naming the valid commands on stderr, prints nothing on stdout and exits 2

### Requirement: Skills check the project version before running sw
Before building the `<sw>` path, a skill SHALL check that the project's `VERSION` is `x.y.z` with an optional pre-release or build suffix and stop otherwise. Before the first other command of a run it SHALL run `<sw> version --json` with a 10-second tool timeout, and stop unless it exits 0 in time with one JSON object naming the project's version and interface 4.

#### Scenario: VERSION is not a version
- **WHEN** a skill reads `VERSION` holding `../../planted/.specwright/bin/0.38.0`
- **THEN** the skill tells the agent to stop before building any path and to tell the user to rerun the install prompt, and no process is started from that value

#### Scenario: The version probe hangs or floods
- **WHEN** the binary at `<sw>` does not answer `version --json` within 10 seconds, prints something other than one JSON object, or exits non-zero even with a matching JSON object
- **THEN** the skill tells the agent to stop the probe, run no other `sw` command, and tell the user to rerun the install prompt

#### Scenario: An older project with newer skills
- **WHEN** user-level skills of this version serve a project whose binary reports interface 3 (a release before this change), a project at `0.38.0` whose binary reports interface 2, or a project at `0.37.0` whose binary reports interface 1
- **THEN** the skill tells the agent to stop before any other `sw` command and to tell the user to update that project, and no command but `version --json` reaches the older binary


### Requirement: Long Windows arguments reach native tools whole
On Windows a native tool SHALL receive every argument whole up to the OS command-line limit of 32,767 UTF-16 units, the terminating NUL included, so the longest accepted line has 32,766 units before its NUL. A command line over that limit SHALL be refused before the tool or the helper that would carry it starts. A line an older check refused and a line only the newer checks refuse SHALL keep their distinct outcomes, as the scenarios below give them.

#### Scenario: A 20,000-character argument on Windows
- **WHEN** on Windows a 20,000-character argument with spaces, quotes and trailing backslashes is passed to a native tool
- **THEN** the tool receives the whole value unchanged

#### Scenario: Over the Windows command-line limit
- **WHEN** on Windows the quoted command line for a native tool exceeds 32,766 UTF-16 units before its terminating NUL
- **THEN** the caller reports the refusal with its usual error and exit status, and neither the tool nor the helper starts

#### Scenario: The last accepted and first refused lengths
- **WHEN** on Windows a direct launch's quoted command line is exactly 32,766 units, and then exactly 32,767 units, before its NUL
- **THEN** the first is started and the second is refused before the tool starts

#### Scenario: Under the limit alone, over it behind the helper
- **WHEN** on Windows a bounded launch has a tool command line within the limit but a helper command line, serialized as it would be started, over it
- **THEN** neither the tool nor the helper starts, and the caller reports the failed helper start it reports before this change (for `sw run --bounded`, `bounded: cannot start <cmd>: cannot start the helper: ...`; for `sw pr reply`'s pending check, that diagnostic and exit 127)

#### Scenario: A batch launch behind the helper
- **WHEN** on Windows a captured `.cmd` launch's raw `cmd.exe` line fits alone but the helper's command line is over the limit
- **THEN** neither the tool nor the helper starts, and the caller reports the failed helper start it reports before this change

#### Scenario: An inherited batch launch through the identity fence
- **WHEN** on Windows `sw as <login> tool.cmd <args>` passes the fence's checks and the raw `cmd.exe` line for `tool.cmd`, its NUL included, is over the limit
- **THEN** it exits 2 with `as.sh: unrepresentable` naming the command, and neither `cmd.exe` nor `tool.cmd` starts

#### Scenario: A reviewer run behind the helper
- **WHEN** on Windows a review run's reviewer command line fits on its own but is over the limit behind the helper
- **THEN** the review reports `reviewer_failed`, exit 3, with `exit_code: 127` beside its receipt, as before this change, and neither the helper nor the reviewer starts; the reviewer's `--version` probe may run first

#### Scenario: A reviewer line of exactly 32,767 units
- **WHEN** on Windows a review run's resolved reviewer command line is exactly 32,767 units before its NUL
- **THEN** the review reports `reviewer_failed`, exit 3, with `exit_code: 127` beside its receipt, as before this change, and neither that invocation nor its helper starts; the reviewer's `--version` probe may run first

#### Scenario: A base-branch read behind the helper
- **WHEN** on Windows the local `git show-ref` probe for the base fits through the helper and finds nothing, and the remote probe fits on its own but not through the helper
- **THEN** the review reports `no_base`, as before this change, and the remote probe never starts

#### Scenario: A reviewer argument that cannot be represented
- **WHEN** a review run's reviewer command holds an argument with a NUL character
- **THEN** the run reports `not_utf8`, as before this change, with a message naming the argument

#### Scenario: An explicit omp run whose version probe is over the limit
- **WHEN** on Windows `sw review run --route omp` runs and the `omp --version` probe's command line is more than 32,767 visible units as given, or once `omp` resolves to a native executable
- **THEN** the review reports `not_utf8`, exit 1, with `cannot start <resolved executable>: its command line cannot be represented`, holding the whole executable path without the probe formatter's display cut, not `omp_too_old`, and the review invocation never starts

#### Scenario: An explicit omp run whose resolved version probe is exactly at the limit
- **WHEN** on Windows `sw review run --route omp` runs and the resolved native `omp --version` probe line is exactly 32,767 visible units
- **THEN** the probe is refused before start as a failed start, the review reports `omp_too_old` as a failed version probe did before this change, and the review invocation never starts

#### Scenario: An explicit omp run whose batch version probe is over the limit
- **WHEN** on Windows `omp` resolves to a short `omp.cmd` whose raw `cmd.exe` line for `--version` is over the limit
- **THEN** the probe does not start and the review reports `omp_too_old`, as before this change

#### Scenario: A line of exactly 32,767 units before lookup
- **WHEN** on Windows a command given as a line of exactly 32,767 units resolves to a `.cmd` or `.bat` shim, and its resolved batch payload is over the batch line limit
- **THEN** the caller reports the batch-line refusal it gives before this change, not an unrepresentable command line

#### Scenario: A line of exactly 32,767 units that resolves shorter
- **WHEN** on Windows a native command given as a line of exactly 32,767 units resolves to a path that makes the started line 32,766 units or fewer, launched directly rather than behind the bounded-run helper
- **THEN** the command starts and receives its arguments unchanged; a bounded launch also needs its helper line to fit

#### Scenario: A review's Git read over the limit
- **WHEN** on Windows a Git read the review run makes, such as its `git show-ref` base lookup, has a command line of more than 32,767 units as given, or once `git` resolves to a native executable
- **THEN** the review reports that refusal as `not_utf8`, as before this change, not as a missing base

#### Scenario: A review's Git read the old checks admitted
- **WHEN** on Windows a review's Git read resolves to a native executable and its line is exactly 32,767 visible units, so it is over the limit only with its terminating NUL
- **THEN** the read is refused before start and the review reports what a failed start gave before this change (`no_base` when no other base ref is found, `not-a-repo` for the first repository read)

#### Scenario: A review's Git read through a batch shim over the limit
- **WHEN** on Windows `git` resolves to a `.cmd` shim, the read's batch payload fits, and its raw `cmd.exe` line or its helper line is over the limit
- **THEN** the read is refused before start and the review reports what a failed start gave before this change (`no_base` when no other base ref is found, `not-a-repo` for the first repository read)

#### Scenario: A route probe through a batch shim over its limit
- **WHEN** on Windows `omp` resolves to `omp.cmd` and the configured model puts the `omp models find` probe's batch line over 8,191 units
- **THEN** `omp models find` never starts, `omp` is skipped with a reason naming the unrepresentable command line, and selection continues in `review.order` to the first eligible route, or stops with `reviewer_unavailable` when none is, not `internal_error`

#### Scenario: A route probe behind the helper
- **WHEN** on Windows the `omp` route's configured model makes the `omp models find` probe's line too long, either for a check that existed before this change (the line as given more than 32,767 visible units) or only for a check this change adds (a resolved native line of exactly 32,767 visible units, or a helper line over the limit)
- **THEN** `omp models find` never starts, `omp` is skipped with the reason `unrepresentable command line: <resolved path>` for the older check and with a failed-probe reason that names the refusal and the resolved path (`probe failed: omp models find (<resolved path>): could not start: <refusal>`) for a newly refused line, the exact 32,767 boundary included, and selection continues in `review.order` to the first eligible route, or stops with `reviewer_unavailable` when none is
