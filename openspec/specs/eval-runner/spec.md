# eval-runner Specification

## Purpose

Runs the eval suites as a whole, in parallel, with one pass or fail result and each suite's wall time, and keeps a record of those times so a slowdown is noticed.

## Requirements

### Requirement: The runner runs each test file as its own process
`python evals/run.py [suite ...]` SHALL discover the `test_*.py` files of each named suite under `evals/` (every suite when none is named) and run each file as its own `python -m unittest` process, up to `--jobs N` at a time (default: the CPU count). It SHALL use only the Python standard library. It SHALL exit 0 only when every file's process exits 0, and 1 otherwise.

#### Scenario: All files pass
- **WHEN** `python evals/run.py git-workflow finish` runs and every test file of both suites passes
- **THEN** it exits 0 and prints one line per suite with its number of files, tests run, tests skipped (from unittest's `skipped=N`, 0 when none) and wall time in seconds

#### Scenario: Skips are counted per suite
- **WHEN** a suite's files pass and two of its tests are skipped
- **THEN** that suite's line names `2 skipped`, and the run still exits 0

#### Scenario: A file fails
- **WHEN** one test file of a named suite has a failing test
- **THEN** the runner prints that file's name, its exit code, the last 200 lines of its output and the path of its full output, which is kept after the run; it still runs the remaining files and exits 1

#### Scenario: Unknown suite
- **WHEN** `python evals/run.py no-such-suite` runs
- **THEN** it exits 2 with an error naming `no-such-suite` and the suites that exist, and runs no test

#### Scenario: A file's process crashes
- **WHEN** a test file's process exits non-zero without unittest output (an import error, a crash)
- **THEN** the runner counts that file as failed, prints its exit code, the last 200 lines of its output (its stderr included) and the kept output's path, and exits 1

#### Scenario: A file times out
- **WHEN** a test file is still running when `--timeout S` seconds have passed
- **THEN** the runner stops that file's whole process tree, reports it as `timeout after S s` with the kept output's path, still runs the other files, and exits 1

### Requirement: Faster suites keep every test
Each suite SHALL run the same tests after the speed-up as before, with the same assertions: no test is removed, skipped or weakened to save time. Every suite's test count SHALL stay the same, or grow by the regression tests a change adds.

#### Scenario: Counts after the change
- **WHEN** a suite's tests are counted before and after a change that cuts process launches
- **THEN** the count after is at least the count before, and every test name present before is still present

#### Scenario: A shared fixture is not shared state
- **WHEN** two tests copy the same cached fixture repo and one of them commits, tags or deletes a branch in its copy
- **THEN** the other test's copy and the cached original are unchanged

### Requirement: Suite wall times are recorded
`evals/timings.md` SHALL record, for each suite of a change that aims to cut eval time, a before and an after wall time on the same Windows machine with each test count, the source and date of each, the after run's machine, git and Python versions, and whether every test ID from before is still present. The before time MAY be an earlier recorded measurement. The after run SHALL be made with no other load from that work. The after total SHALL be lower than the before total.

#### Scenario: Before and after recorded
- **WHEN** `fix-eval-gaps` is ready to ship
- **THEN** `evals/timings.md` lists `pr-pair`, `update`, `review-routes`, `git-workflow`, `release` and `finish` with the #127 before time and an after time each, both test counts, states that every base test ID is still present, and the after total is lower than the before total

#### Scenario: A test ID went missing
- **WHEN** the test IDs listed after the change lack an ID listed at the base commit
- **THEN** the record names the missing ID and the change is not ready to ship

#### Scenario: A suite that did not get faster
- **WHEN** one suite's after time is not lower than its before time
- **THEN** the record shows both times as measured and names that suite in a note, and the after total is still compared with the before total

### Requirement: The suite map covers every tracked file
Every tracked file SHALL match a rule of `evals/suites.json` or its no-eval list, never both: no-eval covers only paths no rule matches. Every suite and test file the map names SHALL exist under `evals/`. A test in `evals/runner` SHALL check all three.

#### Scenario: A complete map
- **WHEN** every tracked file matches a pattern or the no-eval list and every named suite exists
- **THEN** the map test passes

#### Scenario: A new file no pattern covers
- **WHEN** a tracked file is added that matches no pattern and is not in the no-eval list
- **THEN** the map test fails and names that file

#### Scenario: A pattern names a missing suite or file
- **WHEN** the map sends a pattern to a suite that has no directory with `test_*.py` files under `evals/`, or to a test file that does not exist
- **THEN** the map test fails naming that target, and `--changed` exits 2 naming it before running any test

#### Scenario: A no-eval pattern overlaps a rule
- **WHEN** a no-eval pattern matches a tracked file that a rule also matches
- **THEN** the map test fails naming that file and the no-eval pattern, and `--changed` still selects the rule's targets for that file

#### Scenario: A path under a removed suite
- **WHEN** a changed path is under `evals/<name>/` and `<name>` is no longer a suite (it was renamed or removed)
- **THEN** the path counts as uncovered and the runner runs every suite

### Requirement: CI runs every suite on Linux, Windows and macOS for each pull request
`.github/workflows/evals.yml` SHALL run on every pull request, opened or updated, and on a manual dispatch. It SHALL take the suites from `python evals/run.py --list-suites` and run each with `python evals/run.py <suite>` under `bash` on `ubuntu-24.04`, `windows-latest` and `macos-latest`, one job per suite and OS, with `fail-fast: false` and the OpenSpec CLI in `OPENSPEC_VERSION`. A job SHALL pass only when its setup and its run both succeed.

#### Scenario: All suites pass
- **WHEN** a pull request is opened or a new commit is pushed to it and every suite passes on every OS
- **THEN** one check per suite and OS reports success on that head, three per suite

#### Scenario: A suite fails
- **WHEN** one suite has a failing test file on Linux
- **THEN** that suite's Linux check fails with the runner's failure output in its log, and the other suites' checks still report their own results

#### Scenario: A suite fails on one OS
- **WHEN** one suite has a failing test file on Windows only
- **THEN** that suite's Windows check fails with the runner's failure output in its log, its Linux and macOS checks and every other job still run to completion and report their own results

#### Scenario: A new suite appears
- **WHEN** a directory with `test_*.py` files is added under `evals/` and the workflow file is not edited
- **THEN** `--list-suites` includes it and the next pull request gets a check for that suite on each of the three OSes

#### Scenario: The suite list cannot be read
- **WHEN** `python evals/run.py --list-suites` exits non-zero in the workflow
- **THEN** the job that lists the suites fails, no suite job starts on any OS, and the pull request shows a failed check rather than a passing one

#### Scenario: A job runs past its timeout
- **WHEN** a suite's run on one OS exceeds that OS's job timeout
- **THEN** that job fails as timed out and the other jobs still report their own results

### Requirement: The instructions say which suites to run when
`AGENTS.md` (which `CLAUDE.md` imports) and `CONTRIBUTING.md` SHALL tell contributors to rely on the CI workflow for every suite during a change, to run locally only the test module being written and the `evals/runner` map test after adding files, and at a milestone close to rely on a green manual run of the workflow on `main`. Neither they nor `README.md` nor the Markdown pages directly under `docs/` SHALL tell the reader to run a whole suite locally. A test in `evals/runner` SHALL check this.

#### Scenario: Both files carry the rule
- **WHEN** the runner tests run
- **THEN** both `AGENTS.md` and `CONTRIBUTING.md` name the CI workflow `.github/workflows/evals.yml`, the single-module run, the `evals/runner` map test and the milestone close, `CLAUDE.md` holds the line `@AGENTS.md`, and the test passes

#### Scenario: One file drops the rule
- **WHEN** `CONTRIBUTING.md` no longer names the CI workflow, or `AGENTS.md` no longer names the milestone close, or `CLAUDE.md` no longer imports `AGENTS.md`
- **THEN** the instructions test fails naming that file

#### Scenario: A file brings back a local suite run
- **WHEN** `AGENTS.md`, `CONTRIBUTING.md`, `README.md` or a Markdown page directly under `docs/` holds `python evals/run.py --changed main` or `python -m unittest discover evals/` (for example `python -m unittest discover evals/pr-pair`)
- **THEN** the instructions test fails naming that file and the command

### Requirement: Suites that need jj run with a pinned jj in CI
The CI workflow SHALL install the jj release in `JJ_VERSION` on every OS from that OS's release archive (Linux x86_64 musl, macOS arm64, Windows x86_64), check the archive against the SHA-256 pinned for that OS before unpacking or running it, and run every suite with it on PATH. A test that needs jj SHALL skip with `jj not installed` when jj is missing and `SPECWRIGHT_REQUIRE_JJ` is unset, and fail when it is `1`, as CI sets.

#### Scenario: CI run
- **WHEN** a pull request runs the `vcs` suite in CI on any of the three OSes
- **THEN** the job installs that OS's pinned jj archive, `jj --version` prints the version in `JJ_VERSION`, and no test in the suite is skipped for a missing jj

#### Scenario: Checksum mismatch
- **WHEN** the downloaded jj archive on one OS does not match the SHA-256 pinned for that OS
- **THEN** that job's setup step fails before the archive is unpacked or the binary is run, and the job does not report success

#### Scenario: Runner with no pinned archive
- **WHEN** a job runs on an OS and architecture with no pinned jj archive and checksum
- **THEN** the setup step fails naming that OS and architecture, and downloads nothing

#### Scenario: Local run without jj
- **WHEN** a developer runs `python evals/run.py vcs` with no jj on PATH and `SPECWRIGHT_REQUIRE_JJ` unset
- **THEN** each jj test is reported skipped with `jj not installed`, and the run does not count as a failure

#### Scenario: Required but missing
- **WHEN** `SPECWRIGHT_REQUIRE_JJ=1` and no jj is on PATH
- **THEN** each jj test fails, naming the missing jj

### Requirement: Suites that need GitButler run with a pinned `but` in CI
Only Linux jobs of suites with tests that need a real `but` SHALL install `but`: the build in `BUT_VERSION` from its versioned release URL, failing setup unless its SHA-256 equals the pinned hash and `but --version` names that version. Only Linux jobs SHALL set `SPECWRIGHT_REQUIRE_BUT=1`. A test needing `but` SHALL skip with `but not installed` when `but` is missing and that variable is unset, and fail when it is `1`. GitButler tests SHALL run only in scratch repos they create.

#### Scenario: CI run
- **WHEN** a pull request runs the `vcs` suite in CI on Linux
- **THEN** the job downloads the pinned build, its SHA-256 matches, `but --version` names the version in `BUT_VERSION`, and no test in the suite is skipped for a missing `but`

#### Scenario: macOS and Windows jobs
- **WHEN** a pull request runs the `vcs` suite in CI on macOS or Windows
- **THEN** the job installs no `but`, `SPECWRIGHT_REQUIRE_BUT` is unset, each GitButler test is reported skipped with `but not installed`, and the job's result does not depend on them

#### Scenario: Upstream released a new version
- **WHEN** GitButler publishes a newer build than `BUT_VERSION`
- **THEN** the Linux `vcs` job still installs the pinned build and passes setup

#### Scenario: Downloaded bytes differ
- **WHEN** the file at the pinned URL no longer matches the pinned SHA-256
- **THEN** the setup step of the Linux `vcs` job fails before the file is run, and the jobs of the other suites and OSes are unaffected

#### Scenario: Local run without `but`
- **WHEN** a developer runs `python evals/run.py vcs` with no `but` on PATH and `SPECWRIGHT_REQUIRE_BUT` unset
- **THEN** each GitButler test is reported skipped with `but not installed`, and the run does not count as a failure

#### Scenario: Required but missing
- **WHEN** `SPECWRIGHT_REQUIRE_BUT=1` and no `but` is on PATH
- **THEN** each GitButler test fails, naming the missing `but`

### Requirement: Windows jobs and evals start Git Bash
On Windows, every `bash` a CI job or an eval starts SHALL be Git for Windows' Git Bash. An eval SHALL NOT start bash by its bare name: it SHALL start the bash that `evals/bashexe.py` resolves.

#### Scenario: Windows runs the POSIX userland of Git Bash
- **WHEN** a Windows job runs a step or a test that starts `bash`, `cygpath` or `sed`
- **THEN** it gets Git for Windows' `bash` and `usr/bin` tools, never another `bash` on the runner (such as the WSL launcher in `System32`), and the job's log names the `bash` it resolved

#### Scenario: A test starts bash by bare name
- **WHEN** an eval under `evals/` starts a process whose argument list begins with the bare name `"bash"`
- **THEN** a runner test fails naming that file and line, since Windows would resolve that name in `System32` before PATH

### Requirement: A test skipped on one OS names its issue
An eval test skipped on some OSes only (its skip condition reads `os.name`, `sys.platform` or `platform.system()`) SHALL have a reason that names an issue (`#<number>`) for the gap, or starts with `platform:` when it tests a mechanism that exists only on the other OSes. A test in `evals/runner` SHALL check every `test_*.py` under `evals/`. Skips that depend on a tool or interpreter on PATH are outside this check; the runner's per-suite skip count shows them.

#### Scenario: A per-OS skip with its issue
- **WHEN** a test is skipped when `os.name == "nt"` with a reason that names `#<number>`
- **THEN** the runner test passes

#### Scenario: A mechanism that exists on one OS only
- **WHEN** a test of Windows job objects is skipped elsewhere with the reason `platform: job objects are Windows only`
- **THEN** the runner test passes

#### Scenario: A per-OS skip with neither
- **WHEN** a test file skips a test on one OS with a reason that names no issue and does not start with `platform:`
- **THEN** the runner test fails naming that file and line

#### Scenario: A skip inside an OS branch
- **WHEN** a test calls `self.skipTest(...)` inside an `if` whose condition reads `os.name`, with a reason that names no issue and does not start with `platform:`
- **THEN** the runner test fails naming that file and line

### Requirement: A stopped test file's nested sessions are stopped too
The runner SHALL start and stop test files through its own process helper under `evals/`, loading no file from `skills/`. When it stops a test file (timeout, interrupt, or the leftover sweep after the file exits), it SHALL also stop every process group that the file or its descendants started through that helper or `sw run --bounded`, on Linux, macOS and Windows. Outside the runner, `sw run --bounded` SHALL start and stop processes as before.

#### Scenario: Timed-out file with a nested bounded session
- **WHEN** a test file starts a sleeper through `sw run --bounded` (its own session on POSIX) and is still running at `--timeout 4`
- **THEN** the runner reports `timeout after 4 s`, and once it exits neither the file's process nor the sleeper is alive

#### Scenario: Interrupted run
- **WHEN** the run is interrupted while a file holds a nested bounded session
- **THEN** the sleeper is no longer alive when the runner exits

#### Scenario: Outside the runner
- **WHEN** `sw pr` runs a `gh` call through its bounded helper with no runner around it
- **THEN** no spawn record is written, and the call's process is its own session as before

#### Scenario: No shipped bounded.py
- **WHEN** the runner runs a suite in a tree with no `skills/specwright-pr/scripts/bounded.py`
- **THEN** it starts, times out and stops test files as above, and its own process helper is the one it loads

### Requirement: Suites that need sw run against a binary built from the tree in CI
Each CI job of a suite with `sw` tests SHALL build `sw` from the checked-out `cli/` with the Dart SDK `mise.toml` pins, and point `SPECWRIGHT_SW` at that binary. A test that needs `sw` SHALL skip with `sw not built` when `SPECWRIGHT_SW` is unset and `SPECWRIGHT_REQUIRE_SW` is unset, and fail when it is `1`, as CI sets.

#### Scenario: CI run
- **WHEN** a pull request runs the `cli` suite in CI on any of the three OSes
- **THEN** the job builds `sw` from the tree, `SPECWRIGHT_SW` names it, and no test in the suite is skipped for a missing `sw`

#### Scenario: Build fails
- **WHEN** `sw` does not compile in a job
- **THEN** that job's setup step fails and the job does not report success

#### Scenario: Local run without sw
- **WHEN** a developer runs a `cli` test module with `SPECWRIGHT_SW` and `SPECWRIGHT_REQUIRE_SW` unset
- **THEN** each `sw` test is reported skipped with `sw not built`, and the run does not count as a failure

#### Scenario: Required but missing
- **WHEN** `SPECWRIGHT_REQUIRE_SW=1` and `SPECWRIGHT_SW` is unset or names no file
- **THEN** each `sw` test fails, naming the missing binary

### Requirement: A stopped test file's sw process groups are stopped too
On POSIX, when `SPECWRIGHT_TEST_SPAWN_DIR` names a directory, `sw run --bounded` SHALL create an empty file named after each process group it starts in that directory before the command runs, so the runner's existing sweep stops `sw` sessions when it times out, interrupts or finishes a test file. Without the variable it SHALL write nothing.

#### Scenario: Runner timeout during a hung sw test
- **WHEN** the runner stops a `cli` test file on Linux or macOS while `sw` runs a command that hangs with a child
- **THEN** after the sweep no process from that `sw` session is alive

#### Scenario: Variable unset
- **WHEN** `sw run --bounded` runs without `SPECWRIGHT_TEST_SPAWN_DIR`
- **THEN** no file is created anywhere

#### Scenario: Unwritable spawn directory
- **WHEN** `SPECWRIGHT_TEST_SPAWN_DIR` names a directory `sw` cannot write
- **THEN** the command still runs and its result is unchanged

### Requirement: Dart tests run locally only for the module being written
`AGENTS.md` and `CONTRIBUTING.md` SHALL tell contributors to run Dart tests locally only for the test file being written, through the SDK `mise.toml` pins (`mise exec -- dart test <file>`), and to rely on CI for the full Dart test run on the three OSes. Neither SHALL tell the reader to run the whole Dart test set locally. A test in `evals/runner` SHALL check this.

#### Scenario: Both files carry the rule
- **WHEN** the runner tests run
- **THEN** `AGENTS.md` and `CONTRIBUTING.md` each name `mise exec -- dart test` with a single test file and say CI runs the rest

#### Scenario: A file tells the reader to run every Dart test
- **WHEN** `AGENTS.md` or `CONTRIBUTING.md` tells the reader to run `dart test` with no file, or `mise run test`, locally during a change
- **THEN** the runner test fails, naming the file and the line

### Requirement: Suites call sw through one eval helper
Evals SHALL run every Specwright command through a shared helper under `evals/` that starts the binary named by `SPECWRIGHT_SW` with its arguments as a list. They SHALL start no shipped script and load no file from `skills/*/scripts/`. A fixture project that runs a project command SHALL carry an `openspec/.specwright/VERSION` that equals the version the binary under test reports.

#### Scenario: A test runs a project command
- **WHEN** a suite's test runs `vcs state` in a fixture project through the helper
- **THEN** the helper starts `SPECWRIGHT_SW` with `vcs state` and the test's arguments, the fixture's `VERSION` equals that binary's version, and the command prints its state document

#### Scenario: No scripts in the tree
- **WHEN** CI runs every suite on a tree with no `skills/*/scripts/` directory
- **THEN** no test fails or skips for a missing script, and no test starts a `.sh` or `.py` file under `skills/`

### Requirement: Recording shells are not shells an eval starts
A recording `bash` or `sh` that an absence eval puts first on `PATH` (on Windows a `.cmd` wrapper beside its script) SHALL be exempt from the rule that every bash an eval starts is Git Bash: the eval never starts it, and it records any start by `sw` and exits 1. Everything else such an eval starts by name SHALL still follow that rule.

#### Scenario: The fenced shell control on Windows
- **WHEN** on Windows the absence eval runs `sw as <login> bash -c 'exit 7'` with the recording `bash.cmd` first on `PATH`
- **THEN** the recorder logs one start and exits 1, the test passes, and the bash-resolution check reports no violation for it

### Requirement: Frozen-oracle evals are migrated before the cutover
Every eval that runs a frozen script, a shim or the shipped scripts directory SHALL be moved, in the commits before the cutover, to one of: recorded CLI runs of the frozen side; recorded state in both directions; or outcome checks that run what `sw` prints. A CI check SHALL then fail on any eval naming a removed script.

#### Scenario: Feedback records both ways after the cutover
- **WHEN** the feedback-record interoperability cases run on the script-free tree
- **THEN** the native reader resumes from the recorded bytes the frozen writer produced; a native-written record is UTF-8 with LF line ends, its generated owner id, write time, checkout and host are checked for form and for their relation to the run, and its other parsed fields equal the frozen-reader-accepted fixture once those are normalized; and no case starts a frozen script

#### Scenario: Finish parity becomes outcome checks
- **WHEN** the finish and GitButler undo parity cases run on the script-free tree
- **THEN** each runs the printed `steps` and checks the resulting refs, index and files, each refusal case checks its error and exit status, and none compares a document with the frozen planner's

#### Scenario: An eval left on a removed script
- **WHEN** after the cutover an eval still copies or runs `vcs.sh`, `as.sh`, `sw-path.sh`, `bounded.py` or a frozen script that needs them
- **THEN** the CI check fails, naming the eval file and the script

### Requirement: Changed paths select mapped targets
`python evals/run.py --changed <base>` SHALL run only the suites and test files that `evals/suites.json` maps the changed paths to; a rule's target is a whole suite or one `suite/test_*.py` file. Changed paths are those differing between the merge base of `<base>` and `HEAD` and the working tree, untracked files included. It SHALL first print each selected target with the paths that selected it.

#### Scenario: Renamed, deleted and untracked paths count
- **WHEN** since the merge base a file was renamed, another deleted, and a new file created but not added (and not ignored)
- **THEN** both sides of the rename, the deleted path and the untracked file each select the targets the map gives them

#### Scenario: A change to the native release command
- **WHEN** the only changed path is `cli/lib/src/commands/release.dart`
- **THEN** with the checked-in map, the runner lists `cli`, `release` and `update`, each with that path as the reason, runs exactly those suites, and returns their combined result

#### Scenario: A rule that targets one test file
- **WHEN** the only changed path is `openspec/changes/<name>/tasks.md` and the map sends `openspec/**` to `git-workflow/test_specs_strict.py`
- **THEN** the runner runs only that test file, not the rest of `git-workflow`

#### Scenario: An uncommitted file counts
- **WHEN** the branch has no commit since `<base>` and `cli/lib/src/commands/finish.dart` is modified but not staged
- **THEN** with the checked-in map, the runner lists `cli`, `finish`, `update` and `vcs`, each with that path as the reason, and runs exactly those suites

#### Scenario: A path the map does not cover
- **WHEN** a changed path matches no pattern in the map and is not in its no-eval list
- **THEN** the runner prints that path as uncovered, runs every suite, and exits as that run does

#### Scenario: Only paths that need no eval
- **WHEN** every changed path is in the map's no-eval list (for example `docs/adr/0015-release-notes-come-from-each-proposal.md`)
- **THEN** the runner prints `no eval suite covers these changes`, runs no test, and exits 0

#### Scenario: A base that does not resolve
- **WHEN** `--changed no-such-ref` runs, or `<base>` has no merge base with `HEAD`
- **THEN** the runner exits 2 with an error naming the base, and runs no test

#### Scenario: Suites named together with --changed
- **WHEN** `python evals/run.py --changed main release` runs
- **THEN** the runner exits 2 with an error saying `--changed` and suite names cannot be combined, and runs no test
