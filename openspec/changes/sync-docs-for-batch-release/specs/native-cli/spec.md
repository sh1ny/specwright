## ADDED Requirements

### Requirement: Release usage lists current commands and options
The top-level usage SHALL list the release subcommands. Release usage SHALL show the options each release subcommand accepts, distinguish the main refs accepted by batch status, and name the preparation login required by fenced ship.

#### Scenario: Top-level usage
- **WHEN** `sw` runs with no arguments
- **THEN** stderr lists release `prepare`, `ship` and `prove-main` as available subcommands, and the exit status is 2

#### Scenario: Release usage with no subcommand
- **WHEN** `sw release` runs with no subcommand in a version-matched project
- **THEN** it exits 2 with a JSON `usage` document that names the shared leading `--dir <repo>` and presents these options:
  - `prepare`: batch only, with `--to`, `--prefix`, `--store`, `--store-main`, `--store-prefix` and `--login`. Use the configured store main or its tracking ref. Without a configured branch, default selection tries `main` then `master`, and an explicit ref can name either branch or its tracking ref.
  - `ship`: batch with PR finish, with `--version`, `--commit`, `--main`, `--destination`, `--binding` and the preparation `--login`, required for fenced ship and omitted in ambient mode.
  - `status`: `--version`, `--main`, `--base`, `--login`, `--store`, `--store-main` and `--store-prefix`, with `--base` and the store options for per-change store notes and batch main limited to the selected local main or its tracking ref.
  - `prove-main`: `--main` and `--login`.
  - `untagged`: `--main`, `--local`, `--proof` and `--login`.
  - `publish`: `--version`, `--main`, `--base`, `--proof`, `--login`, `--store`, `--store-main` and `--store-prefix`. `--base` names the selected main branch; `--main` supplies a history ref only without GitHub proof. Store options apply to per-change notes.
  - `check`: `--main` and `--branch`; `bump`: `--to`, per-change only, with `prepare` for batch; `notes`: `--proposal` relative to the invocation directory even when `--dir` is supplied.
  - `--login` overrides are for fenced mode only.

#### Scenario: Notes proposal path with a separate release directory
- **WHEN** `sw release --dir <repo> notes --proposal proposal.md` runs from a version-matched project directory with a different `proposal.md` from the one in `<repo>`
- **THEN** it reads the proposal in the invocation directory and reports that proposal's notes

### Requirement: VCS and fence argument errors name the native commands
Usage and argument-count diagnostics from `sw vcs` and `sw as` SHALL identify the native commands, without referring to a retired script or its line numbers.

#### Scenario: Recognized VCS subcommand missing a required option
- **WHEN** `sw vcs state` runs in a version-matched project without `--repo` or `--role`
- **THEN** the JSON usage message names `sw vcs`, `--repo` and `--role`, and the exit status is 2

#### Scenario: Fence invocation with missing or extra arguments
- **WHEN** `sw as` runs in a version-matched project without arguments, with only a login, or with an extra argument after `--resolve`
- **THEN** stderr names `sw as` without shell source locations; the exit statuses remain 1, 2 and 2 respectively, and no authentication is attempted
