## MODIFIED Requirements

### Requirement: The project chooses change branch prefixes

`branch.prefixes` maps prefixes to first-token keywords; `branch.default_prefix` sets the fallback. No map: use the built-ins and `feat`. Configured prefixes SHALL follow Git ref rules and use only ASCII letters, digits, `.`, `_`, `-`, `/`.

The gate SHALL use `<prefix>/<change-name>` in both repos, pass values as literal arguments even in Bash, check the exact main with Git, and use the full fetched commit ID for archive lookup. Existing branch records SHALL remain readable.

#### Scenario: Nested prefix
- **WHEN** `branch.prefixes` maps `teams/core` to `[fix]` and the change is `fix-export`
- **THEN** the branch gate selects `teams/core/fix-export`, and a separate store uses the same branch name

#### Scenario: Unmatched name
- **WHEN** an explicitly configured map has no keyword matching the name and `branch.default_prefix` names a prefix in the map
- **THEN** the branch gate announces and uses that fallback

#### Scenario: Ambiguous or invalid map
- **WHEN** a keyword is assigned to two prefixes, the fallback is absent from an explicit map, or a prefix cannot form a safe Git branch ref
- **THEN** the branch gate reports the setting and creates no branch or change files

#### Scenario: Unsupported character in a configured prefix
- **WHEN** a configured prefix contains a character outside the supported set, whether the prefix would be selected by keyword, used as the fallback, or not selected
- **THEN** the branch gate reports the allowed characters and stops before creating a branch in either repository or writing change files

#### Scenario: Configured main and fetched archive
- **WHEN** a configured Git main contains punctuation or the fetched commit has a matching change archive
- **THEN** the gate passes the exact main name literally and checks the fetched commit by object ID; a matching archive stops creation

#### Scenario: Invalid main branch name
- **WHEN** Git rejects the selected main name or resolves it to a different name
- **THEN** the gate reports the invalid main and stops before creating a branch or writing change files

#### Scenario: Existing conventional branch
- **WHEN** a project adds custom prefixes with a conventional branch still in flight
- **THEN** update still checks changes on the conventional branch, and finish can resume it without renaming it

#### Scenario: Existing recorded branch uses an unsupported configuration character
- **WHEN** a branch has a valid recorded Git name whose prefix would not be accepted as new configuration
- **THEN** readers still recognize the recorded branch without revalidating it against the current configuration

#### Scenario: Branch outside update's configured prefixes
- **WHEN** a local branch outside the conventional and configured prefixes holds a same-named change directory but has no matching recorded branch
- **THEN** update does not treat it as a change branch

#### Scenario: Another prefix already holds the change
- **WHEN** a local branch in either repository ends in `/<change-name>` and its tree holds the active change directory, but a new setting selects a different branch
- **THEN** the gate creates neither branch and offers to resume the existing change, choose another name or abort

#### Scenario: Custom branch has no record at archive
- **WHEN** the current branch does not match the recorded branch, or no branch was recorded and the current branch differs from the legacy derived branch, and this is not an archive recovery
- **THEN** archiving stops before moving files or committing, and reports the change and branch
