## ADDED Requirements

### Requirement: Batch publishers can edit notes before preparation

In batch mode, `prepare --to V --preview` SHALL run preparation's pre-branch checks without changing the index or creating a candidate. It SHALL return `ok`, `preview: true`, `version`, `prepared_main`, `draft`, `range` and `warnings`, and no candidate branch, commit or handoff. The UTF-8 `draft` SHALL contain the preparation comment and generated body, meet the import limits, and be usable unchanged with the same main, version and options.

#### Scenario: Preview generates an editable draft without preparing a candidate
- **WHEN** a publisher previews a valid batch from clean current main
- **THEN** the draft contains that main commit and the generated notes, and no release branch, version or notes write, index change or ship handoff is produced

#### Scenario: An unchanged draft round-trips
- **WHEN** a publisher saves the decoded `draft` as UTF-8 and imports it with the same main, version and options
- **THEN** prepare commits the previewed document unchanged alongside the version files

#### Scenario: Preview fails a normal pre-branch gate
- **WHEN** preview runs on a checkout with a skip-worktree entry
- **THEN** it refuses without returning a successful draft or changing the checkout

### Requirement: Preparation validates an edited batch draft before writing

`prepare --notes-file PATH` SHALL resolve relative paths from the invocation directory. Require a regular file, not a symlink, between 1 byte and 1 MiB. Check the full read, decode UTF-8, normalize CRLF, and apply committed-notes format checks. Require the draft's main to equal proved main. Refuse before branch creation on failure, naming the path and reason. Refuse a missing or empty path or both options as usage errors. Do not edit the draft.

#### Scenario: Edited draft is committed with the bump
- **WHEN** a publisher adds an introduction and a fix, removes a generated line, saves with CRLF and passes the draft back from the invocation directory
- **THEN** the prepared commit contains the bumped version and the edited notes with LF, the returned notes match that body, and the draft on disk is unchanged

#### Scenario: Stale or invalid draft leaves the checkout unchanged
- **WHEN** current main has advanced since preview, the draft cannot be read as a regular file, or the draft fails the size, encoding or format checks
- **THEN** prepare names the draft and problem and does not create a release branch or change version files, notes or the index

#### Scenario: Conflicting options or absent paths are refused
- **WHEN** both options are supplied, or `--notes-file` has no value, an empty value, or `--preview` instead of a value
- **THEN** prepare reports a usage error without creating a candidate

### Requirement: The edited batch draft uses the existing release handoff

Prepare SHALL commit the accepted edited body with the version files, keeping the usual archive range and warnings. Default preparation SHALL keep generating and committing the notes. Only the resulting commit gets the ordinary handoff. Ship, status and publish SHALL keep their commit and notes rules. The draft's comment binds main only, not the version, range and options, preceding tag, store head or destination. No new ordering or retry check is added.

#### Scenario: Shipping an edited batch uses the prepared commit
- **WHEN** prepare commits an edited draft and returns a PR handoff
- **THEN** ship checks and pushes exactly that commit and verifies the PR's head at that commit

#### Scenario: Publishing an edited batch uses the committed body
- **WHEN** the edited notes and version first reach main together
- **THEN** batch status reads that body, and publication uses the exact body without the preparation comment for the tag annotation and GitHub release
