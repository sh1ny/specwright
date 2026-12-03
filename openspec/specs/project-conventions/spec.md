# project-conventions Specification

## Purpose
Projects can choose how Specwright names change branches and formats workflow commit subjects without changing the installed skills or losing the evidence used by later workflow steps.

## Requirements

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

### Requirement: Subject format is presentation only

`commit.subject_format` SHALL accept a single-line literal template ending in exactly one `{summary}`, with optional `{type}` and `{change}` fields. It SHALL format OpenSpec change commits without making readers interpret the template or treat the configured subject as evidence. With no format, existing subjects and evidence stay unchanged.

#### Scenario: Ticket-style commit
- **WHEN** a change uses `commit.subject_format: 'PROJ-42 [{change}] {summary}'` and records task `2.1` with text `Test export`
- **THEN** the subject is `PROJ-42 [fix-export] Test export` for change `fix-export`, and the final Git trailers record the exact task and change independently

#### Scenario: Invalid format
- **WHEN** a format contains a newline, an unknown field, or no final `{summary}`
- **THEN** Specwright reports `commit.subject_format` before making a change commit

#### Scenario: Metadata remains distinct from user content
- **WHEN** task text resembles a trailer, or a custom subject resembles the default evidence format for another task
- **THEN** only Git trailers generated for the task count as custom evidence

#### Scenario: Workflow message fields
- **WHEN** `commit.subject_format` is configured, Specwright formats the following OpenSpec change commits. `{change}` is always the exact change name; `Specwright-Change` accompanies each formatted commit.

| Kind | `{type}` | `{summary}` | Other generated evidence |
|---|---|---|---|
| Task | Change commit type | Task text | `Specwright-Task: X.Y` |
| Group | Change commit type | Group heading text | `Specwright-Group: N`, followed by each `Specwright-Task: X.Y` |
| Planning | Change commit type | `add planning artifacts` | None |
| Single-change archive | Change commit type | `archive change` | `Specwright-Archive: <change>` |
| Local merge | `merge` | `merge change` | `Specwright-Merge: <change>` |
| Pre-ship fix | Change commit type | `address pre-ship review` | Existing round trailer |
| PR feedback | `fix` | `address review feedback` | Existing round trailer |
| Amendment | Change commit type | `amend <artifact>` | Existing amendment and round trailers, when applicable |
| User checks | Change commit type | `record user checks <ids>` | Existing user-task trailers |

- **THEN** each subject expands the specified fields literally and preserves the existing round and user-task evidence. The change commit type is the first component of the branch prefix, with `bugfix` mapped to `fix`; use `chore` when the component cannot be used as a legacy commit type. Bulk archives and GitHub-generated merge subjects keep their existing formats.

#### Scenario: Formatted archive and local merge
- **WHEN** `fix-export` is on `bugfix/fix-export` and `commit.subject_format` is `'{type} EXPORT-42 {summary}'`
- **THEN** its archive is `fix EXPORT-42 archive change` with `Specwright-Archive: fix-export`, and its local merge is `merge EXPORT-42 merge change` with `Specwright-Merge: fix-export`

### Requirement: The commit subject limit is configurable

`commit.subject_limit` SHALL be a positive integer and SHALL default to 72. Specwright SHALL count characters across the complete subject. It SHALL retain the complete fixed portion and at least one whole word of the summary, or stop without committing. A subject already within the limit SHALL be unchanged.

#### Scenario: Longer subject limit
- **WHEN** a task subject has 80 characters and `commit.subject_limit` is 90
- **THEN** the entire subject is committed

#### Scenario: First word does not fit
- **WHEN** the fixed portion and first word exceed `commit.subject_limit`
- **THEN** Specwright reports the configured limit and leaves the message and staged work untouched

#### Scenario: Invalid limit
- **WHEN** the limit is zero or a quoted string
- **THEN** Specwright reports `commit.subject_limit` without making a commit
