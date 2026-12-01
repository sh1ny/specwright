## REMOVED Requirements

### Requirement: finish.sh runs no network command
**Reason:** The shell entry point and the eval that scanned it no longer exist.
**Migration:** The native planner and its checks are covered by "The undo planner runs no network command".

## ADDED Requirements

### Requirement: The undo planner runs no network command
`sw finish undo-archive-plan` SHALL use only local repository reads, resolve no GitHub login, and SHALL NOT run `git fetch`, `git pull`, `git push`, `git ls-remote` or `gh`. Network steps of the finish workflow are separate from the planner. When the GitHub identity fence is enabled, those steps SHALL use `sw as` directly or through `sw vcs`, with each command's existing bounds.

#### Scenario: Plan with an unreachable origin
- **WHEN** `sw finish undo-archive-plan` runs for a committed archive in a repo whose `origin` URL is unreachable, with a `gh` on `PATH` that never answers
- **THEN** it exits 0 and prints its plan without calling `gh` or attempting to reach `origin`

#### Scenario: A network command added to the sw finish source
- **WHEN** a non-comment line of a Dart file under `cli/lib/src/finish/` names `fetch`, `pull`, `push`, `ls-remote` or `gh` as a command word
- **THEN** the eval that scans those files fails, naming the file and the line
