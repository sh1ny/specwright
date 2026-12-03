# Spec delta

## MODIFIED Requirements

### Requirement: Task evidence is a subject or a trailer
A task SHALL count as committed when a commit since main supplies the exact task ID. A commit with `Specwright-Change` SHALL use only Git-parsed trailers and SHALL name this change once. Otherwise the existing task subject and `Specwright-Task` trailer match rules apply. The read-only check SHALL report each task's group, tick and covering commits, duplicates, and trailers outside the commit's group.

#### Scenario: Exact match
- **WHEN** a commit carries `Specwright-Task: 1.10` and `tasks.md` has tasks 1.1 and 1.10
- **THEN** the check reports 1.10 covered and 1.1 not covered by that commit

#### Scenario: Task ID inside other text
- **WHEN** a group 2 commit's subject is `fix(add-greeting): group 2 Fix task 1.1 regressions`, or a task 2.1 subject reads `fix(add-greeting): task 2.1 Revert task 1.1 output`
- **THEN** neither commit counts as coverage of task 1.1

#### Scenario: Task covered twice
- **WHEN** task 1.2 has a per-task commit and is also named by a group 1 trailer
- **THEN** the check reports 1.2 as covered twice, naming both commits

#### Scenario: Trailer outside its group
- **WHEN** a commit with subject `... group 1 ...` carries `Specwright-Task: 10.1`
- **THEN** the check reports 10.1 as a cross-group trailer on that commit

#### Scenario: Formatted task commit
- **WHEN** a commit has the custom format, `Specwright-Change: fix-export`, and `Specwright-Task: 2.1`
- **THEN** the check reports 2.1 covered for `fix-export`, regardless of the subject

#### Scenario: Formatted commit has the wrong change or group
- **WHEN** a custom subject looks like task 1.1 and its trailers name another change
- **THEN** the check ignores the commit for 1.1 even though its subject matches the old format
- **AND** for a custom group 2 commit, coverage reports a trailer naming 1.1 as cross-group

## ADDED Requirements

### Requirement: Custom task and group commits record Git trailers

With `commit.subject_format`, Specwright SHALL record `Specwright-Change: <change>` and one `Specwright-Task: X.Y` per task; a group commit SHALL also record `Specwright-Group: N`. Generated trailers SHALL precede the user's trailers, if any, in the final trailer block. A resumed task or group pair SHALL reuse the recorded message rather than format it again.

#### Scenario: No user trailer
- **WHEN** a custom group commit has no user trailers
- **THEN** it commits the generated trailers alone in a final trailer block

#### Scenario: User trailers follow the generated trailers
- **WHEN** a custom group commit has the user trailer `Co-authored-by: A <a@example.com>`
- **THEN** Git reads the final block in order as `Specwright-Change`, `Specwright-Group`, each `Specwright-Task`, then `Co-authored-by`

#### Scenario: Resume after settings changed
- **WHEN** the custom code half committed but the store half did not, and the project subsequently changes its format
- **THEN** the store receives the code commit's subject and evidence trailers; no duplicate code commit is made
