## ADDED Requirements

### Requirement: Public guides run no retired script through bash or sh
The README, `CONTRIBUTING.md` and the Markdown pages directly under `docs/` SHALL give no shipped script or Python helper after `bash` or `sh` as a command, no `bash` or `sh` command on a `scripts/` path, and no `vcs` or `gate` command without `sw` in front. They may name a retired script, with its old arguments, when they say what replaced it, and may write `sw` without the `<sw>` path.

#### Scenario: A docs page runs a retired script
- **WHEN** a Markdown page directly under `docs/` gives `bash vcs.sh state` in a code span
- **THEN** the sw-call test in `evals/git-workflow` fails naming that page

#### Scenario: A docs page gives a bare vcs command
- **WHEN** a Markdown page directly under `docs/` gives `vcs state --repo .` in a code span
- **THEN** the sw-call test fails naming that page and the span

#### Scenario: A docs page says what replaced a script
- **WHEN** a Markdown page directly under `docs/` says that `pr-pair.sh cleanup-plan` became `sw pr cleanup-plan`
- **THEN** the sw-call test passes for that page

## MODIFIED Requirements

### Requirement: Skills run sw directly
Shipped skills, the schema and the agent definitions SHALL tell the agent to run `<sw> <command> [arguments]`, where `<sw>` is `<home>/.specwright/bin/<project VERSION>/sw` (`sw.exe` on Windows) and `<home>` is `SPECWRIGHT_HOME` when set, else the user's home. They SHALL name no shipped script, give no bash-only command, and never use an `sw` on `PATH`.

#### Scenario: A skill step names sw
- **WHEN** the shipped skill text is searched for the commands it gives the agent
- **THEN** each Specwright command starts with `<sw>`, and no command names `vcs.sh`, `as.sh`, `pr-pair.sh`, `pr-snapshot.sh`, `pr-reply.sh`, `sw-path.sh`, `task-cover.sh`, `fit-subject.sh`, `finish.sh`, `review-run.sh`, `release.sh`, `update.sh` or a `.py` file

#### Scenario: The binary is not there
- **WHEN** the agent runs `<sw>` for a project whose `VERSION` reads `0.38.0` and `<home>/.specwright/bin/0.38.0/` holds no `sw`
- **THEN** the skill tells the agent to stop the step and tell the user to rerun the install prompt, and never to try another version's binary or one on `PATH`
