## MODIFIED Requirements

### Requirement: Antigravity users can install skills and agents in either scope
The prompt SHALL offer project and user Antigravity targets for CLI 1.5.19 or later. Explain the shared Codex skill path and that the project copy wins over `~/.gemini/config/skills/`. Name `openspec init --tools antigravity`. Check every requested agent kind in the chosen download before placement or recovery; if missing, ask for a supporting ref or revised targets and check again. Use `--agents agy=<dir>` without probing `agy`. User-level pack refusal still applies.

#### Scenario: Project install with Codex and Antigravity
- **WHEN** the user selects the in-repo targets for Codex and Antigravity and the download provides `agents/agy/`
- **THEN** install passes `--skills .agents/skills/` once and `--agents agy=.agents/agents/` to `sw update`, installs all three agent definitions, and names `openspec init --tools antigravity` for OpenSpec's own skills and `/opsx:*` workflows

#### Scenario: User install with a project skill of the same name
- **WHEN** the user selects Antigravity's user-level targets without enabling packs, the download contains `agents/agy/`, and the project contains a skill of the same name
- **THEN** install uses `~/.gemini/config/skills/` and `~/.gemini/config/agents/`, leaves the project skill untouched, and tells the user that Antigravity prefers that project copy over `~/.gemini/config/skills/`

#### Scenario: Fresh session with both skill copies
- **WHEN** a fresh Antigravity session starts in a project with project and user copies of the same skill
- **THEN** it loads the project copy rather than the user copy

#### Scenario: Enabled packs with a user-level Antigravity skills target
- **WHEN** an enabled pack requires installation and `sw update plan` receives the Antigravity user-level skills target
- **THEN** the plan refuses with `packs_user_level`, and no installed file changes

#### Scenario: Selected release does not supply an Antigravity target
- **WHEN** the user selects an Antigravity agent directory and the downloaded ref has no `agents/agy/`
- **THEN** the prompt names the missing kind and asks the user to choose a supporting tag or `main`, or to revise the targets; it does not place a binary, run `sw update plan`, or change any installed files before that choice

#### Scenario: Rerun with a missing non-Antigravity kind and a pending journal
- **WHEN** the user selects Claude Code and OMP, the chosen download has `agents/claude/` but no `agents/omp/`, and a previous install left a pending journal
- **THEN** the prompt names `omp` as missing and asks for a supporting ref or revised targets; it changes no binary, target or journal and calls neither `sw update plan` nor `sw update recover`

#### Scenario: The user resolves a missing agent target
- **WHEN** an earlier download lacked a requested kind and the user chooses a new ref that supplies it or removes the unsupported target
- **THEN** the prompt checks the new download or revised targets and resumes the normal installer only if every requested kind is present, using only the accepted ref and targets

#### Scenario: Older release still supplies the requested targets
- **WHEN** an installable release at or above the prompt's minimum passes the interface 3 check, has no `agents/agy/`, and provides every selected agent kind
- **THEN** the prompt continues with those targets and does not pass `--agents agy=…` to `sw update`

### Requirement: The install prompt explains what a user-level install shares
With any backend the install prompt SHALL say that a user-level install is shared by every project on the machine. It SHALL say that moving to an in-repo install means updating or removing the old user-level `specwright-*` copies, which serve every project on the machine, and restarting agent sessions first, and that in Claude Code a user-level skill overrides the in-repo one of the same name. Uninstall guidance SHALL preserve shared user-level copies and versioned binaries when other projects use them.

#### Scenario: The install prompt on GitButler
- **WHEN** the install prompt asks for targets and `vcs: gitbutler` is set or chosen
- **THEN** it offers the in-repo directories and the user-level ones, warns that applied branches share in-repo skills, says that a user-level install is shared by every project on the machine and, in Claude Code, overrides in-repo skills of the same name, and says that moving to an in-repo install means removing the user-level `specwright-*` copies once no other project relies on them, or updating them to 0.14.0 or later, and restarting agent sessions, with `scripts_in_workspace` from an older user-level copy as the symptom

#### Scenario: Another project uses shared install files
- **WHEN** a project uninstalls after a user-level install and another project still uses the shared skills, agent definitions or versioned binary
- **THEN** the guide directs the user to keep those shared files

## ADDED Requirements

### Requirement: Uninstall respects project and shared install ownership
The uninstall guide SHALL tell users to close active installer sessions and stop on an active or uncertain checkout update lock. In a repo-local project, resolve pending recovery and enabled or recorded packs using the install prompt before removal. For a shared store, remove only project install files. Stop on pending recovery or pack cleanup and refer to separate maintenance; leave the pointer, shared schema, config and owner record in place.

#### Scenario: A checkout update holds a lock before creating the journal
- **WHEN** the user is uninstalling and sees an active or uncertain `update.lock`, with no `update.json`
- **THEN** the guide directs them to wait without deleting any install files

#### Scenario: Repo-local pack removal and update recovery
- **WHEN** a repo-local install has a pending update or a recorded pack absent from settings
- **THEN** the guide directs the user to finish recovery and remove managed packs through the supported prompt, before deleting install state; pack documents and unrelated config remain

#### Scenario: Repo-local recovery fails
- **WHEN** the supported recovery workflow cannot finish or roll back a pending update
- **THEN** the guide directs the user to stop without uninstall deletions and lets recovery manage its journal, staging and locks

#### Scenario: Repo-local pack removal update fails
- **WHEN** repo-local recovery is clear but the supported update to remove recorded packs fails
- **THEN** the guide reports the failure and stops before uninstall deletions; the existing maintenance path owns the remaining pack record and update state

#### Scenario: A departing store owner or another store client uninstalls
- **WHEN** a store-backed project uninstalls after completing any necessary maintenance
- **THEN** the guide identifies only the project's install files for removal and says to preserve the code pointer, store schema, config and `STORE`; it points a departing owner to the existing ownership transfer steps

#### Scenario: A store-backed project has a pending update or residual packs
- **WHEN** a store-backed project starts uninstall with an unfinished update or pack records that still need cleanup
- **THEN** the guide stops uninstall before removals and refers the maintainer to the existing maintenance workflow separately; uninstall does not run recovery, rerun installation or touch shared files
