## MODIFIED Requirements

### Requirement: The project chooses change branch prefixes

`branch.prefixes` maps literal prefixes to lists of change-name keywords. `branch.default_prefix` chooses the fallback. Each configured prefix SHALL use only ASCII letters and digits, `.`, `_`, `-` and `/`, and SHALL satisfy Git ref constraints. Specwright SHALL match the first token of the change name and create `<prefix>/<change-name>` in both repositories of a store-backed change. Without a prefix map it SHALL keep the existing map and default to `feat`.

The branch gate SHALL pass repository-derived values as individual, literal arguments when invoking commands. When Bash is the only command tool, it SHALL encode each dynamic argument as one Bash literal, never paste raw values into shell source. Before using a configured main, the gate SHALL require Git to accept its exact branch name. For a fetched archive lookup it SHALL use the full commit object ID, not the configured tracking ref. The configured-prefix character rule SHALL NOT invalidate an existing recorded Git branch name.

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
