## MODIFIED Requirements

### Requirement: The archive undo plan uses jj on a jj repo
On jj, `sw finish undo-archive-plan` SHALL print ordered steps, not run them. The steps SHALL guard the branch and tip, and check touched paths for edits in `@` for a committed archive. They SHALL move the archived directories back, restore modified main specs with `jj restore --from`, and remove added specs. For a committed archive they SHALL commit only touched paths with `jj commit` and set the branch bookmark to `@-`. They SHALL run no Git write.

#### Scenario: Undo plan on jj
- **WHEN** `sw finish undo-archive-plan` plans the undo of a committed archive on the current jj branch `feat/add-x`
- **THEN** its `steps` list checks the branch, tip, and touched paths before writing, moves the archive back, restores modified main specs from the archive commit's parent, removes added specs, and ends with a named-path `jj commit` and `jj bookmark set feat/add-x -r @-`; no step invokes a Git write

#### Scenario: Archive committed on another branch
- **WHEN** the archive is committed on `feat/add-x`, the current branch is another branch, and `@` is empty
- **THEN** the plan first prints checks of the current branch, the empty `@` and the target tip, then `jj new feat/add-x`, then the target branch, tip and touched-path checks before undoing the archive

#### Scenario: Touched path already changed
- **WHEN** a committed archive is on the current branch and `@` holds an edit under a touched path such as `openspec/changes/archive/2026-10-29-add-x/`
- **THEN** the plan warns about the edit, and its touched-path check stops the undo before any move or restore

#### Scenario: Wrong branch
- **WHEN** `--branch` names a different jj branch holding the committed archive and the current `@` is not empty
- **THEN** planning exits 1 with `dirty_tree`, names the changed paths, and prints no steps

### Requirement: The archive undo plan uses GitButler on a GitButler repo
On GitButler, `sw finish undo-archive-plan` SHALL print ordered steps, not run them. For a committed archive the steps SHALL check the applied branch, tip and touched paths. They SHALL move the archived directories back, restore modified main specs from `git cat-file --filters` reads, and remove added specs. For a committed archive they SHALL finish with `sw vcs commit`, which calls `but commit -b <branch>` for exactly the touched paths. They SHALL run no Git write.

#### Scenario: Undo a deferred archive
- **WHEN** the planner succeeds for an archive committed on the applied `feat/add-c` branch
- **THEN** the printed sequence guards the branch and tip and checks paths, moves the directories, restores modified specs from the archive commit's parent and calls `sw vcs commit --branch feat/add-c` with exactly the touched paths; it runs no `git restore`, `git checkout`, `git add`, `git commit` or other Git write

#### Scenario: Touched path has an uncommitted edit
- **WHEN** the steps for a committed archive are run and there is an uncommitted change under a touched path
- **THEN** the clean-path check stops the undo before any move, restore or commit
