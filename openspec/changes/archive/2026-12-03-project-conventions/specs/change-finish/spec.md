# Spec delta

## MODIFIED Requirements

### Requirement: Finish resumes from git evidence
When finish runs again for an archived change, it SHALL derive completed steps from the archive commit, the change's first-parent local merge evidence on main, and whether the branch exists. An existing branch counts as merged only when its tip is on main. Finish SHALL continue from the first step not done and SHALL NOT repeat a done step.

#### Scenario: Interrupted after the archive commit, local mode
- **WHEN** a repo-local change in `finish: local` has its archive commit on the change branch, the branch is not merged, and finish runs again
- **THEN** no second archive commit is made, main gets one merge commit for the change, and the change branch is deleted

#### Scenario: Interrupted after the merge, before the branch deletion
- **WHEN** main already has `merge: <change-name>` and the change branch still exists, fully merged
- **THEN** finish makes no new merge commit and deletes the branch with `git branch -d`

#### Scenario: Resumed on the branch it deletes
- **WHEN** finish resumes with the change branch checked out, and that branch is fully merged into main
- **THEN** finish checks out main before running `git branch -d`, and the branch is deleted

#### Scenario: Archive-recovery branch after the change merged
- **WHEN** main has `merge: <change-name>` from the change's earlier merge, and `chore/archive-<change-name>` holds an archive commit that is not on main
- **THEN** finish does not treat that repo as merged and does not delete the branch: it continues with that branch's next step (ship in `finish: pr`, merge in `finish: local`)

#### Scenario: Store merged by hand, code PR still open
- **WHEN** a store-backed change in `finish: pr` has its store branch merged by hand (a store with no GitHub origin), and the code branch's PR is still open
- **THEN** finish does not merge the code branch or delete it, and ships it: the open code PR is reported

#### Scenario: Interrupted after the archive commit, pr mode
- **WHEN** a change in `finish: pr` has its archive commit on the change branch, not yet pushed, and finish runs again
- **THEN** no second archive commit is made, and ship pushes the branch and reports the PR

#### Scenario: Every repo already done
- **WHEN** every repo of the change has `merge: <change-name>` on main and no change branch left
- **THEN** finish reports `Nothing to finish - archive is on <main>` and makes no commit, merge or branch deletion

#### Scenario: Archive commit not found
- **WHEN** finish runs for a change that has no change directory, no archive commit on its branch and no archive on main
- **THEN** finish makes no commit or merge and reports that it found no archive of the change

#### Scenario: Archive committed on the branch but archive paths dirty
- **WHEN** the archive commit is on the change branch and a file under the archive directory has uncommitted changes
- **THEN** finish merges nothing, lists that file, and asks the user

## ADDED Requirements

### Requirement: Archive and local merge evidence survive subject changes

Custom archive and local merge commits SHALL name the exact change in `Specwright-Archive` and `Specwright-Merge` Git trailers, respectively. Finish SHALL recognize that evidence independently of the current subject settings and keep reading legacy evidence. A custom merge counts only on a first-parent merge commit.

#### Scenario: Format changes after a local merge
- **WHEN** finish is interrupted after a custom local merge and the project then removes its subject format
- **THEN** finish recognizes the existing merge and completes only the remaining cleanup

#### Scenario: Marker on a non-merge
- **WHEN** a one-parent commit on main has a `Specwright-Merge` trailer for the change
- **THEN** finish does not count it as a local merge
