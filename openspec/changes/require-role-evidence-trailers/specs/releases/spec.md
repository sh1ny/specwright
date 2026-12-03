## MODIFIED Requirements

### Requirement: Store-backed notes use the code-merge proof
A store archive SHALL contribute notes only if it is on selected store main, includes code work and has in-range code-merge evidence. For `finish: local` or a batch without a supported PR interface, use the local evidence rules below. For a PR, use the code repo's own recorded branch, or the legacy derived branch if absent. Prefer remote store main to local main.

A first-parent commit with a `Specwright-Change`, `Specwright-Archive` or `Specwright-Merge` trailer SHALL count as local evidence only if it has at least two parents and a single `Specwright-Merge` trailer naming the change. Any `Specwright-Change` trailer SHALL be single and agree. With none of those markers, the legacy merge subject SHALL qualify, even with identity trailers.

#### Scenario: Code PR merged in the range
- **WHEN** store-backed `add-x` is archived on the store's main and its code PR from `feat/add-x` merged in the range
- **THEN** the notes list `add-x`

#### Scenario: Batch with no supported PR interface
- **WHEN** a project uses `finish: pr` but the selected code remote has no supported PR interface, and an archive on store main matches an in-range `merge: add-x` commit without any of the three markers
- **THEN** batch preparation includes `add-x` in the notes and returns no PR handoff

#### Scenario: Legacy local merge with identity attribution
- **WHEN** a store archive matches an in-range first-parent commit with the legacy merge subject and only identity trailers
- **THEN** the local release notes list the change

#### Scenario: First-parent merge with role evidence
- **WHEN** an in-range first-parent merge has a single `Specwright-Merge` trailer naming the archived change and any `Specwright-Change` trailer agrees
- **THEN** the local release notes list the change regardless of the subject

#### Scenario: Marked commit lacks merge evidence
- **WHEN** an in-range first-parent commit has the legacy merge subject and a matching `Specwright-Change` trailer or a `Specwright-Archive` trailer, but no `Specwright-Merge` trailer
- **THEN** the commit is not local code-merge evidence and the notes leave the archive out unless another commit proves its merge

#### Scenario: Merge marker on a commit with one parent
- **WHEN** an in-range first-parent commit with only one parent carries a `Specwright-Merge` trailer
- **THEN** the commit is not local code-merge evidence

#### Scenario: PR from another prefix
- **WHEN** a merged PR from `docs/add-x` has its merge commit in the range and `add-x`'s branch is `feat/add-x`
- **THEN** that PR is not proof, and the notes leave `add-x` out unless `feat/add-x` merged in the range

#### Scenario: Prefix changed after the code PR merged
- **WHEN** the archive records `teams/core/fix-export`, its merged code PR from that branch is in range, and branch settings now select `fix/fix-export`
- **THEN** the old PR contributes notes and a PR with only the same final path segment does not

#### Scenario: Code still pending
- **WHEN** `add-y` is archived on store main but its code PR is still open
- **THEN** the notes leave `add-y` out, and a later release whose range holds its merge lists it

#### Scenario: PR discovery fails
- **WHEN** merged-PR discovery exits nonzero during per-change publication
- **THEN** publish stops before creating the tag and names the failed call

#### Scenario: Batch preparation cannot discover merged PRs
- **WHEN** the same lookup fails during batch preparation
- **THEN** prepare names the failed call and creates no release branch or commit; batch publication does not repeat that lookup

#### Scenario: Store and code use separate named remotes
- **WHEN** code fetch returns `publishing/main`, plans use `plans/main`, and an older `origin/main` has different archive contents
- **THEN** release queries merged code PRs with base `main` and uses archive contents from `plans/main`, not `origin/main`

#### Scenario: Local-store archive has not reached store main
- **WHEN** the in-range code PR merged and the user has manually archived the change on the retained local store branch but not brought it to store main
- **THEN** release can proceed, but the archive contributes no notes to the range being read
