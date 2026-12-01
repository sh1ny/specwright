## REMOVED Requirements

### Requirement: Changed paths select the suites
**Reason:** The skill-script example no longer refers to a tracked file.
**Migration:** "Changed paths select mapped targets" keeps the selection rules and gives current paths from the suite map.

## ADDED Requirements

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
