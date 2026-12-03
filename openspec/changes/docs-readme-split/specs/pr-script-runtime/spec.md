## MODIFIED Requirements

### Requirement: Prerequisites are stated and checked at install
The install guide's prerequisites (`docs/install.md`) and install Step 1 SHALL list `git` as the core requirement and `gh` 2.48+ as a requirement of the PR skills. They SHALL list no bash, no POSIX userland and no Python for Specwright's own work. Install SHALL check each listed tool. A missing `git` SHALL stop the install. A missing PR requirement SHALL be reported as `PR workflow not ready: <missing>` without blocking the install. `specwright-pr` SHALL state the same dependencies.

#### Scenario: All prerequisites present
- **WHEN** install runs where `git` and `gh` 2.48 are available, and no `bash`, `python3` or `python` is on `PATH`
- **THEN** Step 1 passes and the final report shows no `PR workflow not ready` line

#### Scenario: git missing
- **WHEN** install runs where `git` is not on `PATH`
- **THEN** the install stops at Step 1 and tells the user to install `git`

#### Scenario: Python missing
- **WHEN** install runs where neither `python3` nor `python` is on `PATH`, and `git` is present
- **THEN** Step 1 passes and the install asks for no Python

#### Scenario: gh missing
- **WHEN** install runs where `gh` is missing or older than 2.48, and `git` is present
- **THEN** the install completes and its report includes `PR workflow not ready: gh 2.48+`

#### Scenario: No bash or Python prerequisite in the docs
- **WHEN** the install guide's prerequisites, install Step 1 and `specwright-pr` are searched for the tools they require
- **THEN** none names bash, a POSIX userland or Python as a requirement
