# planning-stores Specification

## Purpose
Lets Specwright's git workflow (branching, planning, task and archive commits, finishing, pull requests and roadmap status) work when a project keeps its OpenSpec planning in a standalone store repo rather than in the code repo.

## Requirements

### Requirement: Planning root comes from OpenSpec
Every Specwright skill SHALL take the planning root from OpenSpec's resolved root (`root.path` in `--json` output), resolved by a command that stays valid after the change is archived, not from a fixed `./openspec/` path. A root in a different git repository from the code repo SHALL count as a store. A root inside the code repo's own checkout SHALL count as repo-local.

#### Scenario: Store selected by a project pointer
- **WHEN** the code repo's `openspec/config.yaml` declares `store: team-plans` and that store is registered at a path in another git repository
- **THEN** Specwright treats the change as store-backed and reads and writes planning files under the store's path

#### Scenario: Repo-local project is unchanged
- **WHEN** the resolved root is the code repo itself
- **THEN** Specwright runs every git step in the code repo only, with the same branches and commit subjects it produced before this change

#### Scenario: Root found after archive
- **WHEN** finish starts in a fresh session after `openspec archive` moved the change directory into the archive
- **THEN** Specwright still resolves the planning root and finds the archived directory `openspec/changes/archive/<archived-name>/` under it

#### Scenario: Date-prefixed change name found after archive
- **WHEN** a fresh finish session starts after `openspec archive` archived the change `2026-10-07-add-greeting`
- **THEN** Specwright finds `<root>/openspec/changes/archive/2026-10-07-add-greeting/` and does not look for a second date prefix

#### Scenario: Declared store cannot be resolved
- **WHEN** the project declares a store that is not registered on this machine, so OpenSpec reports an error starting with `Declared in` or `Invalid store declaration in`
- **THEN** Specwright stops before any git or file write and shows the user OpenSpec's `message` and `fix`

#### Scenario: Root in another worktree of the code repo
- **WHEN** the resolved root is in a different worktree of the code repo's git repository than the current checkout
- **THEN** Specwright stops before any write, names both worktrees, and no planning commit lands on either worktree's branch

### Requirement: Planning paths are relative to the resolved root
Specwright SHALL build every planning path (changes, archive, main specs, schema, config) from the resolved root, and convert it to a path relative to the checkout that holds it before staging or reading git trees. A root nested inside the code repo's checkout SHALL be handled as one repository with its root-relative paths. An archived change SHALL be found under `<archived-name>`, the name OpenSpec assigns: the change name if it starts with `YYYY-MM-DD-`, else `YYYY-MM-DD-<change-name>`.

#### Scenario: Root nested in the code repo
- **WHEN** a registered store resolves to `<code repo>/planning/` and is committed in the code repo's checkout
- **THEN** the archive commit stages `planning/openspec/changes/archive/...` paths in the code repo, one branch and one PR exist, and roadmap status finds archives under `planning/openspec/changes/archive/`

#### Scenario: Path outside every repository
- **WHEN** the resolved root is not inside any git work tree
- **THEN** Specwright stops before any write and asks whether to initialise git there or to abort

### Requirement: Store branch mirrors the code branch
When a new change will live in a store, `specwright-branch` SHALL run its gate on the store as well as the code repo: each must be a git work tree on its main branch with a clean tree. Only after both pass SHALL it create `<prefix>/<change-name>` in both, before any change file exists. If either check fails, it SHALL create neither branch.

#### Scenario: Both repos clean on main
- **WHEN** a change starts for a store-backed project and both the code repo and the store are clean and on their main branches
- **THEN** both repos are switched to a new branch `<prefix>/<change-name>` with the same name, and the announcement names both repos

#### Scenario: Store is dirty
- **WHEN** the code repo is clean but the store has uncommitted changes outside `openspec/changes/<change-name>/`
- **THEN** Specwright stops, shows the store's `git status --short`, offers commit, stash or abort, and leaves both repos on their original branches

#### Scenario: Store checkout busy with another change
- **WHEN** the store's checkout is on another change's branch because a second change is in progress against the same store
- **THEN** Specwright stops, names the branch the store is on, says that one store holds one change in progress at a time on this machine, does not switch the store off that branch (the other change's work would be lost) and leaves both repos on their original branches; the user finishes or abandons that change first

### Requirement: A change name is used once
`specwright-branch` SHALL stop before creating any branch when the planning repo's main or its selected remote's fetched main archives the same change name (`<P>/changes/archive/<change-name>/` or `<P>/changes/archive/YYYY-MM-DD-<change-name>/`). Offer another name or abort. PR discovery, the planning-only marker and roadmap merge proofs match by name, so a match could refer to the earlier change.

#### Scenario: Name of an archived change
- **WHEN** a store-backed change `add-csv-export` starts and the store's main holds `openspec/changes/archive/2026-09-01-add-csv-export/`
- **THEN** Specwright creates no branch in either repo, scaffolds nothing, leaves no gate lock, says the name was already used by an archived change and offers another name or abort

#### Scenario: Archived from another checkout
- **WHEN** the store uses `planning_store.remote: plans` and only `plans/main` holds the earlier archive because it was merged from another checkout
- **THEN** Specwright fetches main from `plans`, finds the archive there and stops the same way, without moving the local main

### Requirement: The store gate is exclusive
`specwright-branch` SHALL run the store checks and the branch creation while holding an exclusive gate lock on the store, taken with `sw gate lock`, so two sessions cannot both pass against the same store checkout. A lock left by an interrupted session SHALL be removed only with the user's confirmation, through `sw gate unlock --stale`.

#### Scenario: Two sessions start changes against one store at once
- **WHEN** two sessions in separate code checkouts run the branch gate for different changes against the same store at the same time, with the store clean on main
- **THEN** exactly one session creates its branches, and the other stops before creating any branch in either repo, reporting the store as busy or locked

#### Scenario: Gate lock left by an interrupted session
- **WHEN** the branch gate finds the store's gate lock held and no Specwright session is running its gate
- **THEN** Specwright creates no branch, shows when the lock was taken, and removes it with `sw gate unlock --stale` only after the user confirms

#### Scenario: The user does not confirm
- **WHEN** the branch gate finds the store's gate lock held and the user does not confirm that it is stale
- **THEN** Specwright runs no `sw gate unlock`, creates no branch in either repo, and the lock and its owner file are unchanged

### Requirement: Planning commits go to the store
For a store-backed change, `specwright-commit` SHALL commit planning artifacts and drift amendments in the store, on the store's change branch, staging only the change's directory. Task code SHALL be committed in the code repo. It SHALL NOT stop because the planning root is in another repository.

#### Scenario: Planning artifacts committed before the first task
- **WHEN** apply starts on a store-backed change with uncommitted artifacts under `<store>/openspec/changes/<change-name>/`
- **THEN** the store has a commit `<type>(<change-name>): add planning artifacts` on its change branch containing only those paths, and the code repo has no planning commit

#### Scenario: Task commit for a store-backed change
- **WHEN** a task is ticked `[x]` in `<store>/openspec/changes/<change-name>/tasks.md` after code files changed
- **THEN** the code files are committed in the code repo as `<type>(<change-name>): task X.Y ...`, and the `tasks.md` update is committed in the store with the same subject

#### Scenario: Group commit for a store-backed change
- **WHEN** `commit_granularity` is `group` and every task of group 1 is ticked in the store's `tasks.md` after code files changed
- **THEN** the code files are committed in the code repo first, then `tasks.md` in the store, both with the identical message: subject `<type>(<change-name>): group 1 ...` and one `Specwright-Task:` trailer per covered task

#### Scenario: Group with no code
- **WHEN** `commit_granularity` is `group` and group 3 is complete but changed no code file
- **THEN** the store gets the group 3 commit with a `Code-Changes: none` line before the trailers, and the code repo gets no commit for group 3

#### Scenario: Store on the wrong branch
- **WHEN** a planning or task commit is due and the store's current branch is not `<prefix>/<change-name>`
- **THEN** Specwright makes no commit in either repo and stops, naming the store's current branch

### Requirement: Task commit pairs are reconciled before new work
Before ticking or committing a task or group, and before any planning commit, `specwright-commit` SHALL find every ticked task with no store evidence (a store commit with a subject starting `<type>(<change-name>): task X.Y ` or a `Specwright-Task: X.Y` trailer), except ticks this session made and is committing now. If they have a code commit, it SHALL commit their `tasks.md` change in the store with that commit's message. A store commit SHALL never include a tick its message does not name.

#### Scenario: Normal code task
- **WHEN** this session ticks task 1.2 after changing code files and commits it
- **THEN** the code commit and the store commit for 1.2 are made without asking whether 1.2 was a no-op

#### Scenario: Store commit failed, apply resumes
- **WHEN** task 1.1's code commit succeeded, its tick is uncommitted in the store after the store commit failed, and apply restarts
- **THEN** before task 1.2 is ticked, the store gets a commit whose subject starts with `<type>(<change-name>): task 1.1 ` and whose `tasks.md` diff ticks only 1.1

#### Scenario: Group store half failed, apply resumes
- **WHEN** in group mode the code commit for group 1 (trailers 1.1, 1.2, 1.3) succeeded, the store commit failed with those ticks uncommitted, and apply restarts
- **THEN** before any group 2 task is ticked, the store gets one commit with the code commit's subject and trailers whose `tasks.md` diff ticks exactly 1.1, 1.2 and 1.3, and the code repo gets no second group 1 commit

#### Scenario: Group code half interrupted, apply resumes
- **WHEN** in group mode tasks 1.1 to 1.3 are ticked in the store, group 1's code files are uncommitted in the code repo, neither repo has a group 1 commit, and apply restarts
- **THEN** 1.1 to 1.3 are verified again, the code repo gets one group 1 commit, then the store one with the same message, and no tick is lost

#### Scenario: Reconciliation cannot isolate the tick
- **WHEN** the uncommitted `tasks.md` ticks more than one task that lacks a store commit, and no single code commit's message names exactly those tasks
- **THEN** Specwright makes no commit, lists the tasks involved and asks the user how to record them

### Requirement: A tick without a code commit is confirmed
When reconciliation finds ticked tasks with no store evidence and no code commit, not ticked by the current session, Specwright SHALL NOT infer that they changed no code. In task mode it SHALL stop and ask whether the task was a code no-op before any commit or tick. In group mode it SHALL ask the same about the group when the code repo has no uncommitted change the group's tasks account for.

#### Scenario: Restart before a task's code commit
- **WHEN** task 1.3 was ticked, the session stopped before its code commit, and apply restarts in a fresh session
- **THEN** Specwright makes no commit until the user says whether 1.3 changed code; if it did, the code files are committed first and then the tick in the store

#### Scenario: No-op task's store commit failed
- **WHEN** a verification-only task 2.3 was ticked with no code commit, its store commit failed, and apply restarts in a fresh session
- **THEN** Specwright makes no commit and ticks nothing until the user confirms whether task 2.3 changed no code, then commits the tick in the store with the original subject and `Code-Changes: none`

#### Scenario: Group ticked, code tree clean
- **WHEN** in group mode every task of group 3 is ticked in the store, neither repo has a group 3 commit, the code tree is clean, and apply restarts
- **THEN** Specwright makes no commit until the user says whether group 3 changed code; on no, the store gets the group 3 commit with `Code-Changes: none`

### Requirement: Completion check covers both repos
For a store-backed change, the "every task is `[x]`" check SHALL require, for every ticked task, exactly one code-repo commit naming it or a store commit for it with `Code-Changes: none`, and exactly one store commit naming it, by a subject starting with `<type>(<change-name>): task X.Y ` or a `Specwright-Task: X.Y` trailer. It SHALL also require clean trees in both repos, apart from files that were already there before apply.

#### Scenario: All tasks committed in both repos
- **WHEN** every task is ticked and each has a matching commit in both repos and both trees are clean
- **THEN** Specwright reports `<N> tasks, <M> task-work commits, tree clean` separately for the code repo and the store

#### Scenario: Store has uncommitted tasks.md
- **WHEN** every task is ticked but the store still has an uncommitted `tasks.md` change
- **THEN** Specwright reconciles it as above, or reports the gap, and does not hand off to archive or PR until it is closed

#### Scenario: Group pair complete
- **WHEN** in group mode five ticked tasks are named by two code commits and two store commits with matching trailers, and both trees are clean
- **THEN** Specwright reports `code: 5 tasks, 2 task-work commits, tree clean` and `store: 5 tasks, 2 task-work commits, tree clean`

### Requirement: Planning-only changes are recorded in the archive
When a store-backed change is planning-only at archive time, `specwright-finish` SHALL write `specwright-change.yaml` with `code_changes: none` into the archived change directory, as part of the archive commit. A change is planning-only when its code branch has no commits after the code main branch and no code PR from that branch into the code main branch exists in any state. Specwright SHALL NOT write the file otherwise, including on an archive recovery branch.

#### Scenario: Planning-only archive
- **WHEN** finish commits the archive of a store-backed change whose code branch has no commits
- **THEN** the store's archive commit contains `openspec/changes/archive/<archived-name>/specwright-change.yaml` with `code_changes: none`

#### Scenario: Planning-only archive of a date-prefixed change
- **WHEN** finish commits the archive of the planning-only change `2026-10-07-add-greeting`
- **THEN** the archive commit contains `openspec/changes/archive/2026-10-07-add-greeting/specwright-change.yaml`

#### Scenario: Old PR into another base
- **WHEN** finish archives a store-backed change whose code branch has no commits and whose only code PR from that branch targets `integration`, not the code main branch
- **THEN** the change is planning-only and the archive commit contains `specwright-change.yaml`

#### Scenario: Code work appears after the marker
- **WHEN** a feedback fix adds a code commit to a change whose archived directory already has `specwright-change.yaml`
- **THEN** the same feedback pass deletes `specwright-change.yaml` in a store commit before the code fix is pushed

### Requirement: Archive commit goes to the store
For a store-backed change, `specwright-finish` SHALL make the archive commit in the store, on the store's change branch. That commit SHALL hold the removed change directory, the archive directory and each main spec file the archive touched, staged by file. It SHALL NOT stage these paths in the code repo.

#### Scenario: Archive committed in the store
- **WHEN** `openspec archive` succeeds for a store-backed change
- **THEN** the store has a commit `<type>(<change-name>): archive change` containing exactly the archive paths, and the code repo's `git status --porcelain` shows no archive path

#### Scenario: Archive ran with the store on main
- **WHEN** archive ran while the store was on its main branch and the archive is uncommitted there
- **THEN** Specwright makes no commit on the store's main branch and offers to create `chore/archive-<change-name>` in the store to carry the archive, with no code branch or code PR for it

#### Scenario: Archive recovery while the code PR is open
- **WHEN** archive ran with the store on main and the change's code PR is still open
- **THEN** the archive commit on `chore/archive-<change-name>` contains no `specwright-change.yaml`, and roadmap status keeps reporting the change as code pending

### Requirement: Local finish merges the repos that have work
With `finish: local`, a store-backed change SHALL be merged into main with `--no-ff` in the store, then in the code repo if its branch has commits, and each merged branch deleted with `git branch -d`. An empty code branch SHALL be deleted unmerged with `-d`. If the store merge conflicts, the code repo SHALL be left unmerged. Nothing SHALL be pushed.

#### Scenario: Both merges succeed
- **WHEN** finish runs in local mode, the code branch has commits, and neither repo has a merge conflict
- **THEN** each repo's main has a merge commit `merge: <change-name>`, both change branches are deleted, and the report names both merge commits and says nothing was pushed

#### Scenario: Planning-only change in local mode
- **WHEN** finish runs in local mode and the code branch has no commits
- **THEN** only the store's main gets `merge: <change-name>`, the code branch is deleted, and the report says the change had no code changes

#### Scenario: Store merge conflicts
- **WHEN** the store's merge into main conflicts
- **THEN** Specwright stops, lists the conflicting store files, offers manual resolution or `git merge --abort`, and leaves the code repo on its change branch with no merge commit

#### Scenario: Code merge conflicts after the store merged
- **WHEN** the store merge succeeded and the code merge then conflicts
- **THEN** Specwright stops, lists the conflicting code files, and reports that the store's main has the change while the code repo does not

#### Scenario: Interrupted between the store merge and the code merge
- **WHEN** the store's main has `merge: <change-name>` and the store branch is deleted, the code branch has commits after main, the code main has no `merge: <change-name>`, and finish runs again
- **THEN** finish does not report `Nothing to finish`, makes no store commit or merge, merges the code branch into the code main as `merge: <change-name>`, and deletes the code branch

### Requirement: Commands run where they resolve correctly
Every git or `gh` command that acts on the store SHALL run with the store's checkout toplevel as the working directory. OpenSpec commands without root selection (`openspec templates`, `openspec schema validate`) SHALL run with the resolved root as the working directory. Authenticated pushes SHALL go through the identity wrapper started inside the target checkout, as the resolved store login.

#### Scenario: Store push with a repository-local auth header
- **WHEN** the store has a repository-local URL-scoped `http.extraHeader` that the code repo lacks, and `planning_store.login` is unset while `github.login` is set
- **THEN** the store push runs the identity wrapper from inside the store, the header is scrubbed, and the push authenticates as `github.login`

#### Scenario: Store login override
- **WHEN** `planning_store.login` names a different account from `github.login`
- **THEN** store pushes and store PR operations authenticate as `planning_store.login`, and code pushes authenticate as `github.login`

#### Scenario: Schema lookup with a root nested in the store repo
- **WHEN** the resolved root is `<store checkout>/planning/`, and the `specwright` schema exists only under `<store checkout>/planning/openspec/schemas/specwright/`
- **THEN** the reviewer's template lookup and the install's schema validation run in `<store checkout>/planning/` and return paths under that directory

#### Scenario: Private store readable only by the store login
- **WHEN** `planning_store.login` differs from `github.login`, the store remote accepts only the store login's credential, and `rounds` or `pass plan` checks whether a store fix commit is on the remote
- **THEN** the store's `ls-remote` and `fetch` authenticate as `planning_store.login`, the check reports the commit's real state, and no `remote_unreadable` is reported for the store

#### Scenario: Store login has no credential
- **WHEN** `planning_store.login` differs from `github.login` and no `gh` credential exists for it
- **THEN** the call stops with `no_credential` (exit 3) before any store git network command runs, and never retries with the code login

### Requirement: The expected PR set follows the change's work and transport
In store-backed `pr` mode, expect a code PR if it exists in any state or code is ahead of main. Expect a store PR if all selected URLs name one repo on the configured host, distinct from code. Only a proven absent or off-host remote permits handoff; mixed, unknown or unreadable URLs SHALL stop. Ship SHALL determine the set before validating or pushing, and watch only that set. Later phases SHALL recompute it after handoff and retain existing PRs after merge or branch deletion.

#### Scenario: Planning-only change with a GitHub store
- **WHEN** ship runs, the code branch has no commits and has a usable GitHub identity, and the selected planning remote is on the configured GitHub host
- **THEN** only the store PR is opened, and its description says the change has no code changes

#### Scenario: Planning-only change with no GitHub store
- **WHEN** ship runs, the code branch has no commits and the store's selected remote is absent or not on the configured GitHub host
- **THEN** no PR is opened, and the report names the store branch to be shared by hand and says nothing is watched

#### Scenario: Local-only store with code to ship
- **WHEN** the code branch has commits and a usable GitHub remote but the planning store has no `origin` and no explicitly selected remote
- **THEN** ship opens only the code PR, reports that the store is local and to share the planning branch by hand, and sends no store validate, push, PR or watch request

#### Scenario: Code PR required but the code remote is missing
- **WHEN** the code branch has commits and the code repository has no selected remote, even if the store has a usable GitHub remote
- **THEN** ship stops before either push and names the missing code remote

#### Scenario: Store publication still requires code identity
- **WHEN** the code branch has no commits after main and no usable GitHub remote, but the store has a usable GitHub remote
- **THEN** ship stops before either push and reports the missing or unusable code target

#### Scenario: Code fix turns a planning-only change into a pair
- **WHEN** a feedback fix adds the first commit to the code branch of a change whose only PR is the store PR
- **THEN** the next ship step opens the code PR with a link to the store PR, and watch waits on both PRs from then on

#### Scenario: Fresh watch after the code PR merged
- **WHEN** a fresh session runs watch after the code PR was merged and the code main was pulled, so the code branch has no commits after main, while the store PR is still open
- **THEN** the expected set still holds both PRs, and watch reports the split and hands off without archiving or reporting ready

#### Scenario: An unreadable code range is not an empty range
- **WHEN** a change branch exists, its base or range cannot be read, and the store would otherwise be publishable
- **THEN** the workflow reports that the expected set could not be established and sends no push to either repository

#### Scenario: A merged code PR remains expected without a local change branch
- **WHEN** the local code change branch was deleted after merge, but discovery finds its matching merged PR
- **THEN** the code PR remains expected and cleanup does not infer that there was no code PR

#### Scenario: A failed remote lookup does not make the store local
- **WHEN** Git reports an error enumerating remotes or reading the selected store remote's fetch or applicable push URLs
- **THEN** the workflow reports the read error, opens no PR, attempts no push, and does not report the store as local

#### Scenario: Fetch and push disagree about the GitHub host
- **WHEN** the selected planning remote fetches from an off-host mirror and pushes to the configured GitHub host, or fetches from that host and has any off-host push URL
- **THEN** ship reports the disagreement rather than manual sharing and stops before discovery or either push

#### Scenario: Code and store select the same repository
- **WHEN** the two roles select different remote names whose effective URLs identify the same canonical host and case-insensitive owner/name
- **THEN** PR planning reports the role collision before discovery or push and opens no PR

#### Scenario: No GitHub operation is needed
- **WHEN** local checks prove neither repo has a GitHub PR to look up or open and neither side needs publication
- **THEN** ship reports the manual-share outcome without resolving a stored GitHub account

### Requirement: PR finish pairs the store PR with the code PR
When both PRs are expected, each SHALL link its peer in the new description if its URL is known, otherwise in one marker comment updated if the peer changes. Ship SHALL NOT rewrite existing descriptions or merge PRs, SHALL stop if an existing PR targets a base other than that repo's main, and SHALL push and validate each repo using its own settings.

#### Scenario: Ship opens both PRs
- **WHEN** ship runs for a store-backed change, both PRs are expected and neither exists
- **THEN** the store PR is created first and gets one Specwright link comment with the code PR URL, and the code PR's description contains the store PR URL

#### Scenario: Code PR already open without the link
- **WHEN** the code PR already exists with a description that has no store PR link
- **THEN** the code PR's description is unchanged, and the code PR has exactly one Specwright link comment containing the store PR URL

#### Scenario: Ship re-run after an interrupted first run
- **WHEN** ship runs again after a run that opened the store PR but stopped before opening the code PR
- **THEN** no second store PR is created, the code PR is created, and each PR has exactly one link to the other

#### Scenario: Code PR replaced after closing unmerged
- **WHEN** the linked code PR was closed unmerged and ship opens a replacement code PR from the same branch while the store PR is open
- **THEN** the store PR's Specwright link comment names the replacement code PR, and the store PR has exactly one link to its peer

#### Scenario: Existing code PR targets another branch
- **WHEN** ship finds an open code PR whose base is `integration` rather than the code main
- **THEN** Specwright stops, names the PR and its base, and opens or links no PR

#### Scenario: Fetch and push URLs name different repositories
- **WHEN** `planning_store.remote: plans` selects a remote that fetches from `team/plans` but pushes to `publishing/plans`
- **THEN** Specwright stops before pushing either branch, names both repositories, and opens or looks up no store PR

#### Scenario: Matching PR beyond the first page
- **WHEN** thirty newer PRs from forks share the change's branch name and base, and the change's own code PR is older and merged
- **THEN** the code PR is still found, stays in the expected set, and counts as merged-code proof for roadmap status

#### Scenario: Inherited GH_REPO names the code repo
- **WHEN** ship and watch run for a store-backed change with `GH_REPO` set to the code repo or a `gh` default repository other than the selected store remote
- **THEN** every store PR lookup, creation, wait and reply targets the selected store remote's repository, and the store PR and code PR are never the same PR

#### Scenario: Store push rejected
- **WHEN** pushing the store branch fails, for example because of a missing permission or a non-fast-forward rejection
- **THEN** Specwright reports the store push error, does not open or update the store PR, and does not report the change as ready

### Requirement: Watch covers the expected PR set
For a store-backed change in `pr` mode, watch SHALL run one wait per expected open PR and report change readiness only when every expected PR is ready and the planning gates are satisfied. When one expected PR merges or closes while another is open, watch SHALL stop all waits and hand off. A missing expected PR SHALL lead to ship, not manual handoff. Archive-before-merge SHALL publish the store archive only when its PR is expected.

#### Scenario: Code PR green, store PR waiting
- **WHEN** the code PR's checks and required reviews pass but the store PR still has an unresolved required review
- **THEN** watch does not report the change as ready and keeps waiting on the store PR

#### Scenario: Store PR alone is ready
- **WHEN** the change is planning-only and its store PR passes the readiness checks
- **THEN** watch reports the change ready

#### Scenario: One PR of the pair merged
- **WHEN** the store PR is merged while the code PR is still open
- **THEN** watch stops all background waits and reports which PR merged and which is still open, without archiving or re-requesting review

#### Scenario: Archive before merge with no store PR
- **WHEN** all code PR checks and reviews pass under `pr.merge: agent` but the store's selected remote is absent
- **THEN** `pair-state` returns `manual_store_handoff`, not `ready`; watch names the planning branch to share and archive by hand and does not read planning task evidence, prompt for archive, start a store wait, claim change readiness or request merge

#### Scenario: A publishable store PR has not been opened
- **WHEN** the selected store remote is publishable but its expected PR is missing beside a green code PR
- **THEN** `pair-state` returns `ship`, not `manual_store_handoff` or `ready`

#### Scenario: Store snapshot of an old head
- **WHEN** the store snapshot passes every readiness check for head A, while discovery reports the store PR's head as B
- **THEN** `pair-state` reports `wait`, not `ready`, with a `refresh` blocker for the store naming heads A and B

#### Scenario: Snapshot of another PR
- **WHEN** the code snapshot file holds a ready snapshot of PR 7, while discovery reports the code PR as PR 9
- **THEN** `pair-state` reports `wait` with a `refresh` blocker for the code PR naming PRs 7 and 9

#### Scenario: Snapshot without a head
- **WHEN** a snapshot has no `head_oid` or no `number`
- **THEN** `pair-state` treats it as not matching and reports a `refresh` blocker, never `ready`

### Requirement: Feedback rounds span the PR pair
For a store-backed change with a store PR, one feedback pass SHALL cover every expected PR. A fix to `<root>/openspec/**` SHALL be committed on the store branch, and any other fix on the code branch, whichever PR the finding came from. Without a store PR, store feedback SHALL use the manual handoff.

#### Scenario: Spec fix requested on the code PR
- **WHEN** a reviewer on the code PR of a pair asks for a change to a requirement in the change's spec delta
- **THEN** the fix is committed with `Feedback-Round: <n>` and pushed on the store branch, review is re-requested on the store PR, and the reply on the code PR links the store commit

#### Scenario: Round limit across both repos
- **WHEN** `max_fix_rounds` is 2, earlier passes committed `Feedback-Round: 1` on the store branch and `Feedback-Round: 2` on the code branch, and both branches are pushed
- **THEN** the next pass makes no fix in either repo and answers findings per `after_limit`

#### Scenario: Finishing an interrupted final pass
- **WHEN** `max_fix_rounds` is 2 and pass 2 committed in both repos but the store push failed
- **THEN** the next run pushes the store commit, re-requests review on the store PR and answers that pass's findings, without counting a new round or taking the after-limit path

#### Scenario: Recovered partial fix
- **WHEN** `max_fix_rounds` is 2 and round 1 was finished after an interruption by a second `address review feedback` commit carrying `Feedback-Round: 1`
- **THEN** the round count is 1, the limit is not reached, and the next pass is round 2

#### Scenario: Legacy branch without trailers
- **WHEN** the store PR is expected, neither branch has a `Feedback-Round` trailer and the code branch has two `address review feedback` commits
- **THEN** the round count is 2

### Requirement: An interrupted feedback pass is completed first
A feedback pass SHALL record its round, findings, their destination repos, the edits each fix needs and each finding's intended disposition before its first fix. A run that finds a record SHALL finish that pass under its original round before any new fix, even at the round limit, reading each step's progress from git and GitHub so that no action is repeated.

#### Scenario: Interrupted between the two fix commits
- **WHEN** `max_fix_rounds` is 2 and pass 2 committed its code fix but stopped before committing its store fix
- **THEN** the next run makes the store fix recorded for pass 2 with `Feedback-Round: 2`, publishes both, and answers pass 2's findings, without starting pass 3

#### Scenario: Interrupted after both pushes
- **WHEN** pass 2 pushed both fix commits and stopped before re-requesting review and replying
- **THEN** the next run re-requests review on both PRs and posts pass 2's replies, and no new fix is made

#### Scenario: Commit made but not recorded
- **WHEN** pass 2's code fix commit exists on the code branch but the run stopped before anything else
- **THEN** the next run makes no second code fix commit, and pushes and answers pass 2 from that commit

#### Scenario: Reply posted, then its resolution failed
- **WHEN** pass 2's reply to a thread was posted, and resolving the thread failed before the run stopped
- **THEN** the next run posts no second reply to that thread, and lists the thread's pending resolution for the user

#### Scenario: Reviewer follow-up during the interruption
- **WHEN** pass 2 pushed its fixes and stopped before its first reply, and the reviewer then added a follow-up to a pass 2 thread or edited its finding
- **THEN** the next run posts no reply or resolution for that thread from the old pass, and lists the new activity and asks the user

#### Scenario: Interrupted halfway through a spec fix
- **WHEN** a pass 2 fix needs edits to an archived spec delta and its main spec, and the run stopped after editing only the archived delta
- **THEN** the next run edits the main spec as recorded before committing, and answers the finding only after the commit contains both edits

#### Scenario: Review requests disabled
- **WHEN** `github.review_request.body` is empty, `pr.reviewers` is unset, and pass 2's fixes are pushed and its findings answered
- **THEN** the pass record is removed and no review request is posted

#### Scenario: Pass with an open question thread
- **WHEN** pass 2 answered one thread with a question back to the reviewer, without resolving it, and finished its other steps
- **THEN** the pass record is removed and that thread stays unresolved

#### Scenario: Reply posted, reaction not sent
- **WHEN** `pr.react` is true, pass 2's reply to a finding was posted, and the run stopped before its recorded reaction was added
- **THEN** the next plan lists that reaction as to do, `pass done` keeps the record, and the record is removed only after GitHub shows the reaction on the finding

#### Scenario: Reaction already present
- **WHEN** pass 2's reply and its recorded reaction are both on GitHub
- **THEN** the plan lists the reaction as done and adds no second reaction

#### Scenario: Code PR adopted before the pair was linked
- **WHEN** a store-only change's pass 2 made the first code fix, ship opened the code PR, and the run stopped before linking the PRs
- **THEN** the next plan lists a link step as to do, the pass does not complete until each PR links the other, and each PR then has exactly one link to its peer

### Requirement: Cleanup after merge covers every expected PR
After the PRs are merged, `specwright-finish` SHALL, for each repo whose expected PR is MERGED, check out and pull its main under the backend's pull rules, and delete the change branch under the existing merged-head rule. It SHALL delete an empty code branch with `-d`. It SHALL leave the branch of any repo whose expected PR is not merged and report it. Without a store PR, it SHALL leave the store checkout untouched and report the manual handoff.

#### Scenario: Both PRs merged
- **WHEN** both expected PRs are MERGED
- **THEN** both checkouts are on an updated main, both change branches are deleted, and the next branch gate does not report the store as busy

#### Scenario: Only one PR merged
- **WHEN** the code PR is MERGED and the store PR is still open
- **THEN** only the code checkout is cleaned up, the store stays on its change branch, and the report names the open store PR

#### Scenario: Cleanup re-run after the store PR merges
- **WHEN** cleanup runs again after the split above, once the store PR is MERGED and the code branch is already deleted
- **THEN** the store checkout is cleaned up from its selected remote and the code PR is still counted as merged, not as missing

#### Scenario: Code PR merged beside a local-only store
- **WHEN** only the code PR was expected and it has merged
- **THEN** cleanup updates only the code checkout and reports the unchanged planning branch to share and archive by hand

### Requirement: Roadmap status needs proof that the whole change merged
`specwright-roadmap` SHALL count a store-backed change as done only when the store's main holds its archive and either the archive marks it planning-only, or the code side merged as a whole. In `local` mode, use a first-parent custom merge trailer on a merge commit or the legacy merge subject. In `pr` mode, use a merged PR from the code repo's own recorded branch to code main. Use the legacy derived branch only if no record exists.

#### Scenario: Both repos merged
- **WHEN** the store's main has `openspec/changes/archive/<archived-name>/` and the change's code PR is MERGED (pr mode) or code main's first-parent history has `merge: <change-name>` (local mode)
- **THEN** roadmap status reports the change as done

#### Scenario: Date-prefixed change merged
- **WHEN** the store's main has `openspec/changes/archive/2026-10-07-add-greeting/` and the code-side proof for `2026-10-07-add-greeting` holds
- **THEN** roadmap status reports the change as done, and `next` accepts it as a completed prerequisite

#### Scenario: Code partly integrated
- **WHEN** the store's main has the archive and one task commit of the change was cherry-picked onto code main, but the code PR is still open
- **THEN** status reports the change as "planning merged, code pending", and `next` does not treat it as a done prerequisite

#### Scenario: Same branch name merged from a fork
- **WHEN** the change's code PR is open, and a PR from a fork's branch with the same name was merged into the code main
- **THEN** status reports the change as "planning merged, code pending", and ship and watch never treat the fork's PR as the change's code PR

#### Scenario: Code PR merged into another branch
- **WHEN** the store's main has the archive and the change's code PR was merged into `integration`, not the code main
- **THEN** status reports the change as "planning merged, code pending"

#### Scenario: Planning-only change squash-merged
- **WHEN** a planning-only change's store PR was squash-merged and its branch deleted
- **THEN** the store's main still has `specwright-change.yaml` with `code_changes: none` in the archived directory, and status reports the change as done

#### Scenario: Store fetch fails
- **WHEN** roadmap status runs in `pr` mode and `git fetch` in the store fails
- **THEN** status reads the store's local main and says that the store status may be stale

#### Scenario: Custom local merge remains proof
- **WHEN** the store's main holds the archive, a first-parent merge commit on code main carries `Specwright-Merge: fix-export`, and the custom subject setting has been removed
- **THEN** roadmap reports `fix-export` done

#### Scenario: Same final segment on another prefix
- **WHEN** the archived change records `teams/core/fix-export`, its code PR is still open, and a PR from `fix/fix-export` merged to code main
- **THEN** status reports `fix-export` as "planning merged, code pending"

### Requirement: Referenced stores are read-only
When a repo keeps its own `openspec/` root and lists stores under `references:`, Specwright SHALL treat the repo as repo-local. It SHALL NOT branch, commit, push or open PRs in a referenced store. Design and review steps MAY read specs from a referenced store as context.

#### Scenario: Apply in a repo with references
- **WHEN** apply runs in a repo whose `config.yaml` has `references: [team-plans]` and the change lives in the repo's own `openspec/`
- **THEN** every commit lands in the code repo and the `team-plans` store's branch and `git status` are the same as before apply

#### Scenario: Referenced store is not registered
- **WHEN** a design step tries to read a referenced store that is not registered on this machine
- **THEN** the step continues without that context and the artifact or report names the unresolved reference

### Requirement: Install targets the resolved root
The install/update procedure SHALL put the `specwright` schema and the skill-trigger `context:` under the resolved root's `openspec/`, and `specwright.yaml` in the code repo's `openspec/`. It SHALL NOT create `openspec/specs/` or `openspec/changes/` in the code repo when the root is elsewhere, since those would take precedence over the store.

#### Scenario: Install into a store-backed project
- **WHEN** the install prompt runs in a code repo whose planning resolves to a registered store
- **THEN** the store has `openspec/schemas/specwright/` and a `config.yaml` with `schema: specwright` and the trigger `context:`, `openspec schema validate specwright` run in the resolved root passes, and `openspec list --json` from the code repo still reports the store as root

#### Scenario: Store already uses another schema
- **WHEN** the store's `config.yaml` names a schema other than `spec-driven` or `specwright`
- **THEN** the install asks the user before changing it and, if they decline, reports "installed, but not the default schema"

### Requirement: Roadmap branches in a store go through the gate lock
When roadmap **init** or **close** creates its project-file branch in a store, it SHALL take the store's exclusive gate lock (the one `specwright-branch` uses) with `sw gate lock --branch <branch>` before checking the store, and SHALL release only the lock it took, right after the branch exists, with `sw gate unlock` with the token its `sw gate lock` printed. A lock held by another session SHALL stop it before any branch or write.

#### Scenario: Store is free
- **WHEN** close runs against a store that is clean on main with no gate lock
- **THEN** it creates `docs/close-m1` in the store while holding the lock, and the lock no longer exists after the branch is created

#### Scenario: Another session holds the lock
- **WHEN** close runs while the store's gate lock exists, owned by another session's change
- **THEN** `sw gate lock` reports `gate_locked`, close creates no branch in either repo, writes no project file, leaves the lock and its owner file unchanged, and shows the owner

### Requirement: Roadmap store writes check the branch
For store-backed roadmap **init** and **close**, each step that writes project files in the store SHALL first confirm, in a shell call, that the store is on the expected branch. Each store commit SHALL run that check in the same shell call as the commit. On a mismatch it SHALL stop without further writes or commits and name both branches.

#### Scenario: Store stays on the roadmap branch
- **WHEN** the store is on `docs/project-baseline` throughout init
- **THEN** every project-file commit lands on `docs/project-baseline` in the store

#### Scenario: Store switched before a commit
- **WHEN** another session switches the store to `feat/add-csv-export` after close wrote its files but before it commits
- **THEN** close makes no commit, `feat/add-csv-export` gains no commit, and the report names `docs/close-m1` as expected and `feat/add-csv-export` as found

### Requirement: A failed store gate branch leaves no new branch
When a store gate's `git checkout -b <branch>` errors in either repo (`specwright-branch`, or roadmap **init** or **close**), the gate SHALL, in each repo where it ran `git checkout -b` and `<branch>` exists, switch back to that repo's main and delete `<branch>`. It SHALL judge the switch by the repo's current branch, not by the command's exit status. It SHALL then release the gate lock it took with `sw gate unlock --token <its token>` and stop with the error.

#### Scenario: Store hook fails after the branch is created
- **WHEN** close runs store-backed with project files in both repos, and the store's `post-checkout` hook exits non-zero, so `git checkout -b docs/close-m1` errors after creating and switching to the branch
- **THEN** both repos are on their main, `docs/close-m1` exists in neither, the gate lock no longer exists, nothing is committed, and the report shows the hook's error

#### Scenario: Store hook fails after the code branch exists
- **WHEN** `specwright-branch` has created `feat/add-csv-export` in the code repo, and the store's `post-checkout` hook exits non-zero on the store's `git checkout -b`
- **THEN** both repos are on their main, `feat/add-csv-export` exists in neither, the gate lock no longer exists, no change directory exists, and the report shows the hook's error

#### Scenario: Code hook fails after the store branch exists
- **WHEN** close runs store-backed with project files in both repos, has created `docs/close-m1` in the store, and the code repo's `post-checkout` hook exits non-zero on its `git checkout -b docs/close-m1`
- **THEN** both repos are on their main, `docs/close-m1` exists in neither, the gate lock no longer exists, nothing is committed, and the report shows the hook's error

#### Scenario: Branch creation refused outright
- **WHEN** the store's `git checkout -b docs/close-m1` errors without creating the branch
- **THEN** no repo holds `docs/close-m1`, both repos are on their main, and the gate lock no longer exists

#### Scenario: One repo cannot switch back
- **WHEN** after a hook failure the code repo is still on `docs/close-m1` after `git checkout main`, and the store is on `docs/close-m1` too
- **THEN** the store is switched to its main and its `docs/close-m1` deleted, the code repo's `docs/close-m1` is kept, the gate lock no longer exists, and the report names the code repo, `docs/close-m1` and its main

#### Scenario: Gate passes without errors
- **WHEN** both repos' `git checkout -b docs/close-m1` succeed
- **THEN** both repos are on `docs/close-m1` and no rollback runs

### Requirement: Git network reads authenticate as each repo's login
Git network reads of the store (`ls-remote`, `fetch`) made by the PR scripts SHALL authenticate as the resolved store login, and those of the code repo as the code login.

#### Scenario: Store and code logins differ
- **WHEN** `planning_store.login` is `plans-bot`, `github.login` is `code-bot`, and `rounds` reads both remotes
- **THEN** the store's `ls-remote` authenticates as `plans-bot` and the code repo's as `code-bot`

#### Scenario: Code remote accepts only the code login
- **WHEN** `planning_store.login` differs from `github.login`, and the code remote accepts only `github.login`'s credential
- **THEN** the code repo's `ls-remote` authenticates as `github.login` and reports the code branch's real state, never as `planning_store.login`

### Requirement: A snapshot counts only for the PR and head discovery reports
A snapshot SHALL count toward readiness only when its repository, PR number and head commit match the PR that discovery reports at that call.

#### Scenario: Snapshot matches discovery
- **WHEN** the code snapshot is of PR 9 at head B and passes every readiness check, and discovery reports the code PR as PR 9 at head B
- **THEN** `pair-state` counts the code PR as ready

#### Scenario: Code snapshot of an old head
- **WHEN** the code snapshot is of PR 9 at head A and passes every readiness check, while discovery reports PR 9 at head B
- **THEN** `pair-state` reports `wait` with a `refresh` blocker for the code PR naming heads A and B

### Requirement: Fix rounds are counted across both branches
With a store PR expected, each fix commit SHALL carry the trailer `Feedback-Round: <n>`. The round limit SHALL count the highest `n` across both branches and SHALL apply only to starting a new pass. Fix commits without a trailer SHALL be counted by their `address review feedback` subject only when neither branch has a `Feedback-Round` trailer.

#### Scenario: Round below the limit
- **WHEN** the store PR is expected, `max_fix_rounds` is 2 and only the store branch has a fix commit, with `Feedback-Round: 1`
- **THEN** the next pass is round 2, and each of its fix commits carries `Feedback-Round: 2`

#### Scenario: Trailer and legacy commits mixed
- **WHEN** the store PR is expected, its branch has a fix commit with `Feedback-Round: 1` and the code branch has two `address review feedback` commits without a trailer
- **THEN** the round count is 1: the commits without a trailer are not counted

### Requirement: A pass record is removed only when its pass is done
A feedback pass's record SHALL be removed once every applicable step of the pass is done, as limited by the settings and each finding's disposition. A reaction counts as done only when GitHub shows it; a code PR adopted by the pass counts as linked only when both PRs link each other.

#### Scenario: Every step done
- **WHEN** pass 2's fixes are pushed in both repos, review is re-requested on both PRs, and every finding of pass 2 is answered and resolved as recorded
- **THEN** `pass done` removes the pass record

#### Scenario: Reply posted, push missing
- **WHEN** pass 2's replies are posted but its store fix commit is not on the store's remote
- **THEN** `pass done` keeps the record, and the next plan lists the store push as to do

### Requirement: Ship pushes every expected repo before it opens a PR
For a store-backed change, ship SHALL discover existing PRs to determine the expected set and first-PR gate, then validate and push every repo of the set, store first, before opening or updating a PR in either repo. When any push fails, ship SHALL open or update no PR in either repo, SHALL report which repo's push failed with its error, and SHALL NOT report the change ready.

#### Scenario: Both pushes succeed
- **WHEN** ship runs for a store-backed change, both PRs are expected and neither exists
- **THEN** both branches are pushed before the first PR is created, and both PRs exist and are linked at the end

#### Scenario: Code push rejected after the store push
- **WHEN** ship runs for a store-backed change with both PRs expected and neither existing, the store push succeeds and the code push is rejected
- **THEN** no PR exists in either repo, the report names the code repo's push and its error, and the change is not reported ready

#### Scenario: Code push rejected with an existing store PR
- **WHEN** the store PR already exists from an earlier ship, a new store commit is pushed, and the code push is rejected
- **THEN** no PR is opened in the code repo, no description, link comment or review request is added to the store PR, and the report names the code push failure

#### Scenario: Store push rejected
- **WHEN** the store push is rejected
- **THEN** the code repo is not pushed, no PR is opened or updated in either repo, and the report names the store push and its error

### Requirement: A store records its schema version and owner
When the install/update swaps the schema into a store, it SHALL write `<root>/openspec/.specwright/STORE` in the same locked step: the new version and the owner, the code repo whose update wrote it (its `origin` repository, else its checkout path). A rollback SHALL restore the previous record. A store without a record SHALL be claimed by the first project that updates it, and the report SHALL say so. The install SHALL NOT commit the record.

#### Scenario: First update claims the store
- **WHEN** project A updates to 0.6.0 and the store has no `STORE` record
- **THEN** the store's `STORE` names version `0.6.0` and owner A, the file is left uncommitted in the store and listed in the report, and the report says A now owns the store's schema

#### Scenario: Two projects claim at once
- **WHEN** projects A and B both run an update of a store with no `STORE` record, and A's swap takes the store gate lock first
- **THEN** the store's `STORE` names owner A, and B's swap, finding that record under the lock, stops before any write and names owner A

#### Scenario: Unreadable record
- **WHEN** the store's `STORE` exists but has no version or no owner
- **THEN** the update stops before staging, names the file and the missing field, and writes no file in either repo

### Requirement: Only the owner replaces a store's schema
In a store, only the owner's update SHALL replace the schema and the store's `config.yaml` context. Another project's update SHALL install only its code-side files and leave the store unchanged. It SHALL be refused before any write when its target's major or minor version differs from the store's recorded version, naming the store's version, its owner, and the highest release tag with the store's major and minor version.

#### Scenario: Owner updates
- **WHEN** owner A updates from 0.5.0 to 0.6.0, the store is clean on its main, and no change is in flight in the store
- **THEN** the store's schema and `STORE` read 0.6.0, and project B's files are unchanged

#### Scenario: Another project updates within the store's version
- **WHEN** the store records 0.6.0 owned by A, and project B updates from 0.6.0 to 0.6.1
- **THEN** B's skills, agents and `VERSION` move to 0.6.1, `VERSION` is stamped, and the store's schema, `config.yaml` and `STORE` are byte-identical to before

#### Scenario: Another project would leave the store's version
- **WHEN** the store records 0.5.0 owned by A, tag `v0.5.3` exists, and project B asks to update to 0.6.0
- **THEN** the update stops before any write, names the store's version 0.5.0, owner A and `v0.5.3`, and says A updates the store first

### Requirement: The store schema is swapped only on a free store
The owner's swap of the store schema SHALL hold the store gate lock and require the store on its main with no change other than this update's own staging. When the store is busy (on a change branch, or dirty), a patch update whose staged schema is byte-identical to the installed one SHALL swap only the code-side files; any other update SHALL be refused before any write, naming the store's branch.

#### Scenario: Store busy, schema unchanged
- **WHEN** owner A updates from 0.6.0 to 0.6.1, the 0.6.1 schema is byte-identical to 0.6.0's, and the store is checked out on `feat/add-x`
- **THEN** A's skills, agents and `VERSION` move to 0.6.1, `VERSION` is stamped, the store's files, `config.yaml` and `STORE` are unchanged, and the report says the store schema was already current

#### Scenario: Store busy, schema changed
- **WHEN** owner A updates from 0.6.0 to 0.7.0 while the store is checked out on `feat/add-x`
- **THEN** the update stops before any write in either repo, names `feat/add-x`, says to finish that change first, and releases the gate lock it took

#### Scenario: Only this update's staging is untracked
- **WHEN** the store is on its main and its only untracked paths are this update's staging directories
- **THEN** the store counts as free and the swap continues

### Requirement: A store workflow update waits for other projects' changes
The owner's workflow update of a store SHALL be refused before any write while another project's change is in flight in the store (as the install-update rule finds them), naming each. A change is the owner's when the owner's code repo has its local branch `<prefix>/<change-name>`; the owner's own changes are validated as for any workflow update.

#### Scenario: Another project's change in flight
- **WHEN** owner A runs an update from 0.5.0 to 0.6.0 while the store, on its main, has B's local branch `feat/add-y` with an unarchived change and A has no `<prefix>/add-y` branch
- **THEN** the update stops before any write and names `add-y`, the store schema stays 0.5.0, and `add-y` still validates and can ship with B's 0.5.0 skills

#### Scenario: Only the owner's change in flight
- **WHEN** owner A runs an update from 0.5.0 to 0.6.0, the store is on its main, the store's local branch `feat/add-x` holds A's change `add-x` (A has `feat/add-x`), and `add-x` validates against 0.6.0
- **THEN** the update completes and lists `add-x` as validated against 0.6.0

### Requirement: An interrupted store swap is recovered from its own checkout
The update's store gate lock SHALL name the update (`specwright-update <from> -> <to>`) and its code checkout. Only a rerun of the update from that checkout SHALL take over that lock, to discard, resume or roll back, and it SHALL release it. A gate or roadmap lock step that finds it SHALL stop, say to rerun the update from that checkout, and SHALL NOT offer to remove the lock. A rollback SHALL repeat the store checks and stop when they fail.

#### Scenario: Rerun from the same checkout
- **WHEN** owner A's update was killed during the store schema swap, leaving the gate lock with `change: specwright-update 0.5.0 -> 0.6.0` and A's checkout, and the user reruns the update in A
- **THEN** the rerun takes over the lock, resumes or rolls back the swap, reports which, and the lock no longer exists afterwards

#### Scenario: Interrupted after taking the lock, before the first rename
- **WHEN** owner A's swap was killed after it took the gate lock and before its first rename
- **THEN** the rerun in A discards the staging, removes the lock, reports `discarded unfinished update to 0.6.0`, and no lock is left

#### Scenario: Rollback after Step 7 failed, store untouched since
- **WHEN** A's swap completed and released the lock, Step 7 failed, and the store is on main with only A's swapped schema, `STORE` and merged `config.yaml` uncommitted
- **THEN** the rollback takes the lock, restores the previous schema, `config.yaml` and `STORE` record (or removes `STORE` after a claim), releases the lock and reports `rolled back to 0.5.0`

#### Scenario: Another project's gate meets the update lock
- **WHEN** project B starts a change while that lock is held
- **THEN** B's gate creates no branch, names A's checkout and the update, says to rerun the update there, and does not offer to remove the lock

#### Scenario: Rollback after another project moved on
- **WHEN** A's swap finished and released the lock, Step 7 failed, and before A asks to roll back the store is checked out on B's new branch `feat/add-u`
- **THEN** the rollback stops before any rename, names `feat/add-u`, and keeps the swapped state and the journal

### Requirement: Change gate checks the store's version
For a store-backed change, with the gate lock held, `specwright-branch` SHALL compare the project's installed version (`openspec/.specwright/VERSION` in the code repo) with the store's recorded version before it creates any branch. When their major or minor version differs, it SHALL stop, naming both versions and the store's owner, and say which side to update. A store with no `STORE` record SHALL pass the check.

#### Scenario: Versions match
- **WHEN** the project runs 0.6.1 and the store records 0.6.0
- **THEN** the gate continues and creates the branches

#### Scenario: Project behind the store
- **WHEN** the project runs 0.5.0 and the store records 0.6.0 owned by A
- **THEN** the gate creates no branch in either repo, names 0.5.0, 0.6.0 and owner A, and says to update this project to 0.6

#### Scenario: Store behind the project
- **WHEN** the project runs 0.6.0 and the store records 0.5.0 owned by A
- **THEN** the gate creates no branch in either repo and says the owner A updates the store first

#### Scenario: Project has no completed install
- **WHEN** the store records 0.6.0 and the code repo has no `openspec/.specwright/VERSION`
- **THEN** the gate takes no lock, creates no branch in either repo, and says to run the install/update in this project

### Requirement: Store staging belongs to one checkout
An update SHALL stage the store schema in a directory of the store whose name is unique to its code checkout. Stage, discard, finish and rollback SHALL create, read and remove only that checkout's directory. Another checkout's staging directory SHALL count as an untracked path that makes the store busy, never as this update's own staging. A swap refused before its first rename SHALL remove its own staging and journal, so a refused checkout never keeps the store busy.

#### Scenario: Two checkouts stage against one store
- **WHEN** checkouts A and B of projects using one store both run `stage` for 0.6.0
- **THEN** the store holds two separate staging directories, one per checkout, and each journal names only its own

#### Scenario: Discard after a refused swap keeps the other checkout's rollback copy
- **WHEN** A swapped the store schema and kept its old schema in its own staging directory, and B's swap is refused
- **THEN** B's refused swap removes only B's own staging directory and journal, A's staging directory and its old schema are unchanged, and a later `recover --rollback` in A restores the old schema

#### Scenario: Another checkout's staging makes the store busy
- **WHEN** B's swap finds the store on its main with A's staging directory untracked
- **THEN** B's swap is refused before any rename, the message names A's staging directory as the reason the store is busy and says to rerun the update in that checkout, and B's own staging and journal are removed

#### Scenario: Both checkouts staged before either swapped
- **WHEN** checkouts A and B both ran `stage` against one store, and A's swap runs first
- **THEN** A's swap is refused naming B's staging directory and removes A's own staging and journal, B's swap then runs, and a rerun of A's update after B finished is not refused because of staging

#### Scenario: Interrupted update from an earlier version
- **WHEN** a journal written before this change names the shared staging directory `openspec/.specwright-update-schemas`
- **THEN** `recover` discards, resumes or rolls back using the path in that journal

### Requirement: sw gate lock takes the store gate lock
`sw gate lock --store <store toplevel> --branch <name> --code <code toplevel>` SHALL create `<store's git common dir>/specwright-gate.lock` with an exclusive `mkdir`, then place its `owner` file whole by renaming a finished temporary file into it, with lines `time:`, `change:`, `code:` and `token:` (fresh and random). It SHALL print `"ok": true` with the lock path and owner. A held lock SHALL print `"error": "gate_locked"` with the owner, exit 1 and change nothing.

#### Scenario: Free store
- **WHEN** `sw gate lock --store <s> --branch add-x --code <c>` runs and the store has no gate lock
- **THEN** the lock directory exists with an `owner` file naming the time, `add-x`, `<c>` and a token, stdout is one JSON document with `"ok": true` and that token, and the exit status is 0

#### Scenario: Lock already held
- **WHEN** the store's gate lock exists with owner `change: add-y` from checkout `<d>`, and `sw gate lock --store <s> --branch add-x --code <c>` runs
- **THEN** stdout is one JSON document with `"ok": false`, `"error": "gate_locked"` and `owner` holding `add-y`, `<d>` and its time, the exit status is 1, and the lock and its owner file are unchanged

#### Scenario: Two locks at once
- **WHEN** two `sw gate lock` calls for different changes run against the same store at the same time
- **THEN** exactly one prints `"ok": true`, the other prints `gate_locked`, and the owner file names the winner only

#### Scenario: Owner file is never half-written
- **WHEN** `sw gate lock` is killed after its `mkdir` and before the rename of its owner file
- **THEN** the lock directory holds no `owner` file, never a partial one, and `sw gate show` reports it held with an empty owner

#### Scenario: Store is not a repository
- **WHEN** `--store` names a directory inside no Git repository
- **THEN** stdout is one JSON document with `"ok": false` and `"error": "not_a_repo"`, the exit status is 1, and no lock directory is created

### Requirement: sw gate show reports the lock and changes nothing
`sw gate show --store <store toplevel>` SHALL print one JSON document with `"ok": true` and `held` set to whether the store's gate lock exists, and, when held, `owner` with its `time`, `change`, `code` and `token` fields (empty for a missing line or owner file). It SHALL write nothing and exit 0.

#### Scenario: Lock held
- **WHEN** the store's gate lock exists with owner `change: add-x`
- **THEN** stdout has `"held": true` and `owner` naming `add-x`, its `code`, `time` and `token`, the exit status is 0, and the lock is unchanged

#### Scenario: Lock directory without an owner file
- **WHEN** the lock directory exists but holds no `owner` file
- **THEN** stdout has `"held": true` and an `owner` whose fields are empty, and nothing is written

#### Scenario: No lock
- **WHEN** the store has no gate lock
- **THEN** stdout has `"held": false`, the exit status is 0, and no lock is created

### Requirement: sw gate unlock releases only the lock it is given
`sw gate unlock --store <store toplevel> --token <token>`, run with `--project <code>` from a store, SHALL read the lock's owner and remove the lock only when its `token` equals `<token>`; on a mismatch it SHALL print `"error": "gate_not_owner"` with the owner fields, exit 1, and remove nothing. The check and the removal are not atomic, as the inline `rm -r` they replace was not. A match SHALL print `"ok": true`, `"removed": true`; no lock SHALL print `"removed": false`, exit 0.

#### Scenario: Own lock released
- **WHEN** the lock's owner holds token `t1` and `<sw> --project <c> gate unlock --store <s> --token t1` runs
- **THEN** the lock directory no longer exists, stdout has `"removed": true`, and the exit status is 0

#### Scenario: A newer acquisition of the same branch
- **WHEN** a session took the lock for `add-x` with token `t1`, it was removed, the same branch's gate took it again with token `t2`, and `<sw> --project <c> gate unlock --store <s> --token t1` runs
- **THEN** stdout has `"error": "gate_not_owner"` with the owner holding `t2`, the exit status is 1, and the lock with token `t2` still exists at its path

#### Scenario: No lock to release
- **WHEN** the store has no gate lock and `<sw> --project <c> gate unlock --store <s> --token t1` runs from the store
- **THEN** stdout has `"ok": true` and `"removed": false`, and the exit status is 0

### Requirement: A stale gate lock is removed only on the user's word
`sw gate unlock --stale --store <store toplevel>` SHALL remove a lock another session left only with `--token <token>` equal to the owner token `sw gate show` printed for the user, or with `--ownerless` when the lock has no owner token. It SHALL refuse an owner whose `change` starts with `specwright-update` with `"error": "gate_update_held"` naming its `code`, exit 1. Skills SHALL run it only after the user confirms the lock `show` printed is stale.

#### Scenario: Confirmed stale lock
- **WHEN** `<sw> --project <c> gate show --store <s>` printed owner `add-y` with token `t9`, the user confirmed it is stale, and `<sw> --project <c> gate unlock --stale --store <s> --token t9` runs
- **THEN** the lock directory no longer exists, stdout has `"removed": true`, and the exit status is 0

#### Scenario: The lock was replaced after the confirmation
- **WHEN** the user confirmed the lock with token `t9`, another session removed it and a new gate took it with token `t10`, and `<sw> --project <c> gate unlock --stale --store <s> --token t9` runs
- **THEN** stdout has `"error": "gate_not_owner"` naming the owner with `t10`, the exit status is 1, and the lock with `t10` still exists

#### Scenario: Lock held by a store update
- **WHEN** the lock's owner has `change: specwright-update 0.5.0 -> 0.6.0` and `code: <a>`, and `<sw> --project <c> gate unlock --stale --store <s> --token <its token>` runs
- **THEN** stdout has `"error": "gate_update_held"` naming `<a>`, the exit status is 1, and the lock and its owner file are unchanged

#### Scenario: An ownerless lock
- **WHEN** the lock directory holds no owner token (an older version's lock, or a gate killed before its owner rename), the user confirmed it is stale, and `<sw> --project <c> gate unlock --stale --ownerless --store <s>` runs from the store
- **THEN** the lock is removed and stdout has `"removed": true`; the same call on a lock that has a token prints `"error": "gate_not_owner"` and leaves it

### Requirement: The gate lock keeps its on-disk form
`sw gate` SHALL use the same lock directory (`<store's git common dir>/specwright-gate.lock`) and the same `owner` lines (`time:`, `change:`, `code:`, plus a `token:` line as `sw update` writes it), byte-compatible with the inline shell lock of earlier versions and with `sw update`'s lock, so a session on an older version and a `sw update` in progress see and respect a lock taken through `sw gate`, and `sw gate` sees theirs. `sw update`'s own use of the lock SHALL be unchanged.

#### Scenario: Lock taken by an older version
- **WHEN** a session on an earlier version took the lock with `mkdir` and wrote its `owner` file, and `sw gate lock` runs for another change
- **THEN** it prints `gate_locked` with that owner's time, change and code, and changes nothing

#### Scenario: Older version meets an sw gate lock
- **WHEN** `sw gate lock` holds the lock and a session on an earlier version runs its inline `mkdir` of the lock directory
- **THEN** the `mkdir` fails because the directory exists, and its `cat` of `owner` shows the `time`, `change` and `code` lines `sw gate lock` wrote

#### Scenario: Update meets an sw gate lock
- **WHEN** `sw gate lock` holds the lock for `add-x` and an owner's `sw update swap` runs against the store
- **THEN** the swap stops with `store_locked` before any write, naming `add-x` as the holder, and the lock is unchanged

### Requirement: Store-started sw calls name the code checkout
Each `sw` project command a skill runs with a store as its working directory or target SHALL name the code checkout, with a leading `--project <code toplevel>` or the command's own `--code`, so the version check reads the code checkout's `VERSION` and never the store's.

#### Scenario: Fenced store push
- **WHEN** a skill pushes the store branch with `<sw> --project <code> as <store login> git push ...` from the store toplevel, and `<code>`'s `VERSION` matches the running `sw`
- **THEN** the push runs in the store as the store login, and no `sw_mismatch` is printed

#### Scenario: Gate commands from a store with no VERSION
- **WHEN** from the store toplevel, which has no `VERSION`, a skill runs `<sw> --project <code> gate lock --store <s> --branch add-x --code <code>`, then `<sw> --project <code> gate show --store <s>`, then `<sw> --project <code> gate unlock --store <s> --token <its token>`
- **THEN** each passes the version check through `--project`, the lock is taken, shown with its token and released, and no `sw_mismatch` is printed

#### Scenario: Code checkout not named
- **WHEN** an `sw` project command runs from the store toplevel with neither `--project` nor `--code`, and the store has no `openspec/.specwright/VERSION`
- **THEN** it prints the `sw_mismatch` document, exits 1, and does nothing in the store

### Requirement: A store without a PR is a manual handoff
In PR mode, a proven local-only store SHALL hand off its named branch for manual sharing and archive. `pair-state` SHALL report handoff, not readiness. Watch and finish SHALL stop the store before archive prompts or edits; feedback SHALL NOT read store history or ancestry or count store rounds. A handoff SHALL leave the store unchanged and SHALL NOT authorize automated archive or merge. `finish: local` SHALL retain its existing local archive and merge workflow.

#### Scenario: Feedback rounds with an off-host store
- **WHEN** the local store branch has a committed fix trailer, but its selected remote is outside the configured GitHub host
- **THEN** feedback and `rounds` report the named manual handoff without emitting a round decision, reading store trailers, contacting the store remote or its credential helper, committing a store fix or treating the store portion as complete

#### Scenario: PR finish with a local-only store
- **WHEN** PR finish identifies a local-only planning store before archive has run
- **THEN** it reports the planning branch to share and archive by hand without prompting for archive, invoking `openspec archive`, starting a store watch, or making any store write

#### Scenario: Archive edits already exist at PR finish
- **WHEN** PR finish identifies a local-only planning store with archive edits already in its worktree
- **THEN** it reports the same handoff, preserves the edits, and creates no archive commit, recovery branch, push or PR
