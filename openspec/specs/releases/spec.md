# releases Specification

## Purpose

Cuts a project's releases from its merged work: one version across the configured files, an annotated tag on the merged main commit, notes from the archived changes, and an optional GitHub release, all opt-in and safe to re-run.

## Requirements

### Requirement: Releases are opt-in
`specwright-release` SHALL act only when `release.enabled` is true in `openspec/specwright.yaml`. With the key false or missing, bump, prepare and publish SHALL refuse before any write and name the setting, and no other skill SHALL offer a release.

#### Scenario: Enabled project
- **WHEN** `release.enabled` is true, a release of 0.5.0 is on main, and the user asks to publish it in its configured mode
- **THEN** the version has an annotated tag at its release commit and an optional GitHub release with the tag's notes

#### Scenario: Missing release block
- **WHEN** `specwright.yaml` has no `release:` block and the user runs publish
- **THEN** publish exits non-zero with a message naming `release.enabled`, and no tag, commit or GitHub release is created

### Requirement: Version file paths stay inside the repository
Each `release.version_files` path or glob SHALL be relative and inside the repository: an absolute entry, one with a `..` segment, or a working-tree match that resolves outside the repository (through a symlink) SHALL stop the run before any write, naming it.

#### Scenario: Entry outside the repository
- **WHEN** `release.version_files` has the entry `../shared/VERSION`
- **THEN** check and bump exit non-zero naming the entry, and no file inside or outside the repository is changed

#### Scenario: Glob through a symlink outside the repository
- **WHEN** `skills/linked` is a symlink to a directory outside the repository and `skills/*/SKILL.md` matches a file in it
- **THEN** check and bump exit non-zero naming that file, and it is unchanged

### Requirement: Version files are not symlinks
A version file match that is a symlink, or is reached through one, inside the repository SHALL stop the run before any write, naming it, in the working tree and at a commit: git stores a link as its text, so the version could not be read at the release commit.

#### Scenario: Symlink inside the repository
- **WHEN** `release.version_files` has `pkg/VERSION`, a symlink to `VERSION`
- **THEN** check and bump exit non-zero naming `pkg/VERSION`, no file is changed, and status of a commit holding the link exits non-zero naming it

### Requirement: Version files agree before any write
`release.version_files` SHALL map each path or glob to a regular expression with one capture group; its first entry is the primary file. Every matched file SHALL hold exactly one match and all captured versions SHALL be equal, else the run SHALL stop before any write naming each offending file. Bump and check read the working tree; status and publish read V's release commit, with the current `version_files`, and stop unless the shared version there is V.

#### Scenario: All files agree
- **WHEN** `VERSION`, the README badge and every `skills/*/SKILL.md` frontmatter carry `0.4.2`
- **THEN** the check reports version `0.4.2` with the list of files it read and exits 0

#### Scenario: One file disagrees
- **WHEN** `skills/specwright-debug/SKILL.md` carries `0.4.1` and the other files carry `0.4.2`
- **THEN** the check exits non-zero naming `skills/specwright-debug/SKILL.md` and both versions, and no file is changed

#### Scenario: A pattern matches nothing or twice
- **WHEN** the README pattern matches no line, or matches two lines
- **THEN** the check exits non-zero naming `README.md`, the entry's pattern and the match count

#### Scenario: Backfill checks the release commit
- **WHEN** the checkout carries 0.5.0 and publish runs for 0.4.1
- **THEN** the agreement check reads the files at `9b33ec5`, finds 0.4.1 in every one, and publish continues

#### Scenario: A glob matches no file
- **WHEN** an entry's path is `pkg/*/VERSION` and no file matches it
- **THEN** the check exits non-zero naming the entry

### Requirement: Bump writes one commit across the version files
In per-change mode, bump SHALL require a greater semver target, rewrite only the captured version and leave all files untouched if the agreement check fails. Report a partial write and finish it on retry with the same target. The orchestrator SHALL commit only those files as one tracked task on the change branch before pre-ship review. In batch mode, standalone bump SHALL refuse before writing and direct the user to `prepare`.

#### Scenario: Minor bump
- **WHEN** the files agree on `0.4.2` and per-change bump runs with `0.5.0`
- **THEN** every version file carries `0.5.0`, no other line of those files changed, and one task commit holds exactly those files

#### Scenario: Target not greater
- **WHEN** the files agree on `0.4.2` and bump runs with `0.4.2` or `0.4.1`
- **THEN** bump exits non-zero naming both versions and no file is changed

#### Scenario: Interrupted bump is completed
- **WHEN** a previous bump to `0.5.0` stopped after rewriting `VERSION` while the other files still carry `0.4.2`
- **THEN** rerunning bump with `0.5.0` leaves every version file at `0.5.0`, and a bump to any other target exits non-zero naming the split

#### Scenario: Malformed target
- **WHEN** bump runs with `v0.5` or `0.5.0-beta`
- **THEN** bump exits non-zero saying the target must be `MAJOR.MINOR.PATCH`, and no file is changed

#### Scenario: Standalone bump in batch mode
- **WHEN** `release.mode: batch` and the user runs `sw release bump --to 0.6.0`
- **THEN** the command directs the user to `sw release prepare` without editing any version file

### Requirement: The release commit is found on main
Publish SHALL release V at the first commit in main's first-parent history whose primary file reads V. GitHub publish SHALL bind the commit from its own fetch to the selected tag and release destination and a successful checkout-local fetch receipt. Non-GitHub publish SHALL use local main. Missing history, missing or inconsistent proof or a changed destination SHALL stop before creating, fetching or pushing a release tag or creating a release.

#### Scenario: Squash-merged change
- **WHEN** the PR that bumped to 0.4.2 was squash-merged as `4f9b823` and publish runs for 0.4.2
- **THEN** the release commit is `4f9b823`

#### Scenario: Merge-commit change
- **WHEN** the PR that bumped to 0.4.1 merged as the merge commit `9b33ec5` and publish runs for 0.4.1
- **THEN** the release commit is `9b33ec5`, not the bump task commit on the change branch

#### Scenario: Version not on main
- **WHEN** publish runs for 0.5.0 while the bump is only on the unmerged change branch
- **THEN** publish exits non-zero saying no main commit carries 0.5.0, and no tag is created

#### Scenario: Publication destination changes after main was fetched
- **WHEN** the release skill fetches the selected GitHub remote's main and the selected remote name or its effective destination changes before publish
- **THEN** publish rejects the fetched main proof before creating or pushing any tag or creating a release, even if the fetched commit still exists locally

#### Scenario: Fetched main has a custom refspec
- **WHEN** the selected remote fetches main with a nonstandard tracking refspec and the conventional tracking ref is stale
- **THEN** publish uses the commit fetched for its proof, tags the first main commit carrying the version, and leaves the conventional tracking ref unchanged

#### Scenario: Another fetch finishes before the release proof is read
- **WHEN** the release fetch observes main at A and another fetch in that checkout finishes at B before the release proof is read
- **THEN** the first proof still binds A; its release shows no evidence from B and the fetch does not move a user branch or tag

#### Scenario: The private fetch ref cannot be cleaned up
- **WHEN** a GitHub proof fetch writes objects and its invocation-private ref but cannot confirm removal of that ref
- **THEN** it stops without issuing a proof, recording a successful receipt or publishing

### Requirement: Rebase-merged releases are refused
In per-change mode publish SHALL stop before any write when V's release commit is neither a merge commit nor a commit whose subject ends in `(#<n>)`. Per-change bump and publish SHALL refuse `release.enabled` with `pr.merge_method: rebase`. Batch publish SHALL use the version commit on main without applying the per-change commit-shape check.

#### Scenario: Rebase-merged bump
- **WHEN** per-change publish finds that the first main commit reading 0.6.0 is a replayed `feat(x): task 6.1 bump to 0.6.0` commit with one parent
- **THEN** publish exits non-zero naming that commit and saying the release commit must be a merge or squash commit, and no tag is created

#### Scenario: Rebase merge method configured
- **WHEN** `release.enabled` is true in per-change mode and `pr.merge_method` is `rebase`
- **THEN** bump and publish exit non-zero naming both settings, and no file or tag is written

### Requirement: Notes list the changes merged since the previous release
Per-change notes for V SHALL cover changes from the previous release to V. Use the highest lower version tagged locally or on the code remote; if none, start at the first-parent commit where the primary version took its pre-V value. Use valid `## Release Notes` items or the change name, first Why sentence and PR number from main's commit subject, if present. For local planning read archives only at V's release commit.

#### Scenario: One change in the range
- **WHEN** publish runs for 0.4.2 and only `2026-10-15-pin-openspec-version` was archived between the 0.4.1 and 0.4.2 release commits, and its proposal has no `## Release Notes` section
- **THEN** the notes list `pin-openspec-version`, its first Why sentence and `#90`, and no other change

#### Scenario: Several changes in the range
- **WHEN** two changes were archived between the previous release commit and V's
- **THEN** the notes list both, in main's first-parent order

#### Scenario: No change in the range
- **WHEN** the range holds no archived change (only a roadmap `docs/close-*` merge)
- **THEN** the notes say no change was archived in this release and publish continues

#### Scenario: Backfill in a clone without the tags
- **WHEN** `v0.1.0` and `v0.4.0` exist only on the selected remote and publish runs for 0.3.0
- **THEN** the range starts at 0.1.0's release commit, and the notes list the 0.2.0 and 0.3.0 changes

#### Scenario: Backfill with no earlier tag
- **WHEN** no tag exists and publish runs for 0.4.1
- **THEN** the range starts at the commit where `VERSION` first read 0.4.0, and the notes list `fix-m2-gaps` with `#89`

#### Scenario: No change in the range has a section
- **WHEN** every change in V's range was archived without a `## Release Notes` section
- **THEN** the notes are byte-for-byte what they were before sections existed: `Changes in <tag>:`, then one `- <name> (#<pr>): <why>` line per change

### Requirement: Store-backed notes use the code-merge proof
A store archive SHALL contribute notes only when on selected store main (prefer remote), with code work and in-range merge proof. For a PR, use the code repo's recorded branch, or the legacy derived branch if absent. Locally or for batches without PR support, use a first-parent merge with one matching `Specwright-Merge`. If present, `Specwright-Change` SHALL be single and match. Use the legacy merge subject only if `Specwright-Change`, `Specwright-Archive` and `Specwright-Merge` are absent.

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

### Requirement: Publish creates and pushes an annotated tag
Publish SHALL create an annotated tag named by `release.tag` (default `v{version}`; a template without `{version}` SHALL stop every subcommand, since every version would map to one tag) on the release commit, with the notes as its message, and push only that tag ref to the selected code remote under the project's GitHub identity policy. It SHALL NOT push any branch. In a store-backed project it SHALL tag the code repo only.

#### Scenario: New release
- **WHEN** `remote: publishing` selects a remote and publish runs for 0.5.0 with neither a local nor a published `v0.5.0` tag
- **THEN** the local tag is annotated and points at the release commit, `publishing` has `refs/tags/v0.5.0`, and `origin` is unchanged

#### Scenario: Tag template without the version
- **WHEN** `release.tag` is `release`
- **THEN** every subcommand exits non-zero naming `release.tag` and `{version}`, and no file or tag is written

#### Scenario: Push refused by the fence
- **WHEN** `sw as` refuses (exit 3) or the tag push fails
- **THEN** publish exits non-zero with the push error, no GitHub release is created, and the report says the local tag exists and a re-run pushes it (or stops as in "Lost push race" when another clone's tag reached the selected remote first)

#### Scenario: Store-backed project
- **WHEN** publish runs in a store-backed project
- **THEN** the code repo has the tag and the store has no new tag

### Requirement: Older untagged versions are published first
`sw release untagged` SHALL list unpublished versions from main's first-parent primary-file history after the latest published version, oldest first (with none published, only the current version). Published means tagged on the selected code remote, or tagged locally when no remote is selected. Always include local tags missing on the remote. In per-change mode publish of V SHALL stop before tag or release writes, naming any listed version lower than V. Batch mode SHALL NOT require backfills.

#### Scenario: Older version untagged
- **WHEN** `v0.4.2` is the latest tag, 0.5.0 has no tag and per-change publish runs for 0.5.1
- **THEN** publish exits non-zero naming 0.5.0, and `v0.5.1` is not created

#### Scenario: Tag push failed earlier
- **WHEN** `v0.4.2` is on the selected remote, `v0.5.0` exists only locally (its push failed), and 0.5.1 is merged
- **THEN** `untagged` lists 0.5.0, and per-change publish of 0.5.1 exits non-zero naming 0.5.0

#### Scenario: First release's tag push failed
- **WHEN** the selected remote has no tag, `v0.3.0` exists only locally (its push failed) and 0.3.1 is merged
- **THEN** `untagged` lists 0.3.0 then 0.3.1, and per-change publish of 0.3.1 exits non-zero naming 0.3.0

#### Scenario: Backfill below the latest tag
- **WHEN** `v0.5.0` is the only tag and per-change publish runs for 0.4.1
- **THEN** publish is not blocked, and the notes range starts at the commit where `VERSION` first read 0.4.0

#### Scenario: Batch skips unpublished versions
- **WHEN** 0.5.0 and 0.5.1 are untagged and a reviewed batch PR bringing 0.6.0 and its notes has merged
- **THEN** batch publish of 0.6.0 does not refuse `older_untagged` and creates neither older tag

### Requirement: Re-runs never move a published tag
Before tag or release writes, publish SHALL check local tags and the selected remote (`ls-remote`). Keep an annotated tag on the release commit; fetch it when it exists only on the remote. In batch mode its annotation must also match the committed notes. Stop without changing tags or releases when a tag is lightweight, points elsewhere or fails the batch notes check. Publish SHALL NOT delete, move or force-push a tag.

#### Scenario: Re-run after an interrupted publish
- **WHEN** `v0.5.0` exists on the selected remote at the release commit and no GitHub release exists, and in batch mode the annotation matches the committed notes
- **THEN** publish creates only the GitHub release and reports the tag as already published

#### Scenario: Tag only on origin
- **WHEN** `v0.5.0` is on the selected remote at the release commit, no local tag or GitHub release exists, and in batch mode the annotation matches the committed notes
- **THEN** publish fetches `v0.5.0` from that remote, creates no tag object, and creates the release with that remote's tag message as its body

#### Scenario: Tag on another commit
- **WHEN** `v0.4.2` is on the selected remote at a commit other than `4f9b823`
- **THEN** publish exits non-zero naming both commits, and the tag, its target and the GitHub releases are unchanged

#### Scenario: Lightweight tag
- **WHEN** `v0.5.0` is on the selected remote at the release commit as a lightweight tag (no `refs/tags/v0.5.0^{}` in `ls-remote`)
- **THEN** publish exits non-zero saying the tag is lightweight, and writes no tag and no GitHub release

#### Scenario: Remote tags unreadable
- **WHEN** `git ls-remote --tags <remote>` fails or the fence refuses it
- **THEN** publish stops before creating any tag and names the failed read

### Requirement: The tag is pushed where it was checked
Publish SHALL stop before proof fetch, tag changes or release creation on fetch/push repository mismatch or a rewrite to a different GitHub repo, naming both destinations. Compare owner/name across transports on the configured host and URLs elsewhere. Check tags at the fetch URL and create the release in the configured GitHub repo, falling back to the effective fetch URL when only it is on that host.

#### Scenario: Push URL elsewhere
- **WHEN** `remote.publishing.pushurl` names a fork while the selected `publishing` remote fetches from upstream
- **THEN** publish exits non-zero naming both URLs, and no tag is created or pushed and no GitHub release is created

#### Scenario: Rewrite to another GitHub repository
- **WHEN** an `insteadOf` rule turns the selected remote's `github.example.com/team/` into `github.example.com/other/` on the configured host
- **THEN** publish exits non-zero naming both repositories before reading remote tags

### Requirement: A release uses the tag on origin
Before a tag write, a local tag and a tag on the selected code remote at the release commit that are different tag objects SHALL stop publish without changing tags or releases, naming both objects. Keep this conflict rule in per-change mode. For read-back of a cut-off batch push, the expected object is the one verified before the push; a later local ref change does not replace that evidence. The release body SHALL be the message of the tag on the selected remote.

#### Scenario: Lost push race
- **WHEN** `v0.5.0` is on the selected remote at the release commit, and the local `v0.5.0` is another annotated tag object at the same commit
- **THEN** publish exits non-zero naming both tag objects, and creates no GitHub release; once the user deletes the local tag, a re-run fetches the remote's tag and releases with its message if it agrees with the committed notes in batch mode

#### Scenario: Batch read-back proves the verified tag landed
- **WHEN** a batch tag push is cut off, the local ref has since changed, and the remote holds the verified pre-push tag object
- **THEN** publish counts the tag as published and uses the verified object's body for the release, without changing either tag

### Requirement: The GitHub release is optional and created once
With `release.github_release` true, publish SHALL create a GitHub release for the pushed tag on the configured GitHub host, after the tag is on the selected code remote, with the tag's message as its body (never notes derived again). A release that already exists for the tag SHALL be left unchanged. With the key false, or the selected remote not on the configured GitHub host, no release SHALL be created and the report SHALL say so.

#### Scenario: Shorthand rewritten to GitHub
- **WHEN** a selected remote's `corp:team/app` shorthand expands to the configured GitHub host
- **THEN** publish pushes the tag to `team/app` and creates the GitHub release there, and does not report `not_github`

#### Scenario: Release created
- **WHEN** `github_release` is true and `v0.5.0` is on the selected remote with no GitHub release
- **THEN** `gh release view v0.5.0` shows the release with the tag's notes

#### Scenario: Release created on GitHub Enterprise
- **WHEN** the selected remote is on `github.example.com`, that is the configured GitHub host, and `github_release` is true with no release for the published tag
- **THEN** publish creates the release there and reports its URL on `github.example.com`, with no GitHub call targeting github.com

#### Scenario: Release already exists
- **WHEN** a GitHub release for `v0.5.0` already exists
- **THEN** publish does not edit it and reports it as already published

#### Scenario: Release creation fails
- **WHEN** the tag push succeeds but `gh release create` exits non-zero
- **THEN** publish exits non-zero with the error, the tag stays on its remote, and a re-run creates only the release

### Requirement: Untagged versions can be read from local tags only
With `--local`, `sw release untagged` SHALL read local tags only, make no network call, and say in its output that the list comes from local tags. Its output SHALL say so whenever it read local tags, including with no selected code remote.

#### Scenario: Local tags only
- **WHEN** `v0.4.2` exists locally, the selected remote is unreachable, main's version is 0.5.0, and `untagged --local` runs
- **THEN** it exits 0, lists 0.5.0, reports that the list comes from local tags, and starts no `git ls-remote`

#### Scenario: Local read with a local-only tag
- **WHEN** `v0.5.0` exists only locally (its push failed) and `untagged --local` runs with main at 0.5.0
- **THEN** it lists nothing, and its output still says the list comes from local tags, so the selected remote may lack a tag it counted

### Requirement: A bumped version is greater than main's before it merges
`sw release check --main <ref>` SHALL refuse a branch that bumped to a version not greater than `<ref>`'s, naming both. A bump differs from the merge base or raises the primary version in the newest non-merge version change. The check SHALL pass if `<ref>` has no readable version. In per-change mode say to bump again; in batch mode say to remove the change branch's bump.

#### Scenario: Two changes bump to the same version
- **WHEN** per-change branches `feat/a` and `feat/b` both start at 0.4.2 and bump to 0.5.0, `feat/a` has merged, and ship runs for `feat/b` with `origin/main` at 0.5.0
- **THEN** `check --main origin/main` exits non-zero naming 0.5.0 on the branch and on `origin/main`, nothing is pushed, and the message says to bump `feat/b` again

#### Scenario: Main moved past the bump
- **WHEN** the branch bumped from 0.4.2 to 0.5.0 and `origin/main` is at 0.6.0
- **THEN** the check exits non-zero naming 0.5.0 and 0.6.0

#### Scenario: Bump still ahead
- **WHEN** the branch bumped from 0.4.2 to 0.5.0 and `origin/main` is still at 0.4.2
- **THEN** the check exits 0 and reports version 0.5.0

#### Scenario: Version file edited without a bump
- **WHEN** a change branch edits the primary file but leaves its version at 0.4.2, and `origin/main` has moved to 0.5.0
- **THEN** the check exits 0: an edit that keeps the version is not a bump

#### Scenario: Bump reverted on the branch
- **WHEN** a change branch bumped 0.4.2 to 0.5.0, a later commit set it back to 0.4.2, and `origin/main` has moved to 0.5.0
- **THEN** the check exits 0: the branch carries no bump

#### Scenario: Branch did not bump
- **WHEN** a change branch leaves the version at 0.4.2 and `origin/main` has moved to 0.5.0
- **THEN** the check exits 0 and refuses nothing, since the branch carries no release of its own

#### Scenario: Main was merged into the branch after the duplicate landed
- **WHEN** per-change branches `feat/a` and `feat/b` both bumped 0.4.2 to 0.5.0, `feat/a` merged, and `origin/main` was then merged into `feat/b`
- **THEN** `check --main origin/main` exits non-zero naming 0.5.0 on the branch and on `origin/main`, and says to bump again

#### Scenario: Main has no version yet
- **WHEN** the branch adds `VERSION` at 0.1.0 with `release.enabled`, and `origin/main` has no `VERSION` file
- **THEN** the check exits 0 and reports version 0.1.0

#### Scenario: A batch change bumped to an existing version
- **WHEN** batch mode is enabled and `check --main` finds that a change branch manually bumped to a version already on main
- **THEN** the check exits non-zero, names both versions and says to remove the bump rather than run `release bump` again

### Requirement: Ship, local merge and watch check the version against main
With `release.enabled` true, for a code PR ship and watch SHALL check the version against the selected code remote's freshly fetched main before push or readiness and merge, respectively. Local finish SHALL run the check against local main before merging. A refusal SHALL stop the step. For a conflicting manual bump in batch mode, tell the author to remove the change's bump and prepare a batch rather than rerun `release bump`.

#### Scenario: Ship of a duplicate version
- **WHEN** `feat/a` merged at 0.5.0 and ship runs for `feat/b`, which also bumped 0.4.2 to 0.5.0
- **THEN** ship pushes nothing and opens no PR, and reports the 0.5.0 refusal

#### Scenario: Main merged a duplicate while the PR waited
- **WHEN** a PR bumped to 0.5.0 passed ship, another PR to 0.5.0 merged afterwards, and watch is about to report the first PR ready
- **THEN** watch runs the check against the selected remote's refreshed main, reports the duplicate 0.5.0, and neither reports ready nor merges

#### Scenario: Local merge of a duplicate version
- **WHEN** `finish` is `local`, local main already holds a merge at 0.5.0, and the branch also bumped 0.4.2 to 0.5.0
- **THEN** finish stops before `git merge`, main is unchanged, and the report names 0.5.0

#### Scenario: A conflicting manual bump in batch mode
- **WHEN** a change branch manually bumps to a version no greater than main in batch mode and ship, watch or local finish runs
- **THEN** the step refuses, reports both versions, and tells the user to remove the branch's bump instead of running `release bump`

#### Scenario: Releases disabled
- **WHEN** `release.enabled` is false and two branches carry the same `VERSION` edit
- **THEN** ship, the local merge and watch run no version check

### Requirement: An unreadable version is not absent
In `sw release check --main <ref>`, a primary file that exists but does not read exactly one version SHALL be unreadable, which is not absent. An unreadable merge base, or an unreadable parent on `<ref>`, SHALL count as a bump only when the branch's or commit's version is not among the versions it matched. A commit whose parent is unreadable and on the branch SHALL be judged against its nearest first-parent ancestor that is readable or on `<ref>`, in place of that parent.

#### Scenario: Merge base repeats the version
- **WHEN** the merge base's `VERSION` holds `0.4.2` twice, the branch's only commit on it removes the duplicate and keeps `0.4.2`, and `origin/main` has moved to 0.5.0
- **THEN** `check --main origin/main` exits 0 and reports version 0.4.2: the branch did not bump

#### Scenario: Bump after a repair of an unreadable version
- **WHEN** the merge base's `VERSION` holds `0.4.2` twice, one branch commit removes the duplicate, a later one bumps to 0.5.0, and `origin/main` is at 0.5.0
- **THEN** the check exits non-zero with `version_not_ahead_of_main`, naming 0.5.0 on the branch and on `origin/main`

#### Scenario: One commit repairs and bumps
- **WHEN** the merge base's `VERSION` holds `0.4.2` twice, the branch's only commit on it writes `0.5.0` once, and `origin/main` is at 0.5.0
- **THEN** the check exits non-zero with `version_not_ahead_of_main`, naming 0.5.0 on the branch and on `origin/main`

#### Scenario: Bump made through an unreadable version
- **WHEN** a branch commit changes `VERSION` from `0.4.2` to hold `0.4.2` and `0.5.0`, a later one keeps only `0.5.0`, and the branch then merges `origin/main` at 0.5.0
- **THEN** the check exits non-zero with `version_not_ahead_of_main`, naming 0.5.0 on the branch and on `origin/main`

#### Scenario: Broken main version repaired on both sides
- **WHEN** the merge base's `VERSION` lists `0.4.2` and `0.5.0`, the branch's only commit on it keeps `0.5.0`, and `origin/main` has since repaired it to 0.5.0
- **THEN** `check --main origin/main` exits 0 and reports version 0.5.0

#### Scenario: Stray version line added and removed
- **WHEN** the branch starts at 0.5.0, one commit adds a `0.4.2` line to `VERSION`, a later one removes it, and `origin/main` is at 0.5.0
- **THEN** the check exits 0 and reports version 0.5.0

### Requirement: An unreadable commit changes the version only when its parent is not among its versions
In `check --main`'s history walk, a commit whose parent is unreadable and on the branch SHALL be a change when it matched a version the parent did not. Otherwise a commit whose own version is unreadable SHALL be no change when its base (the version it is judged against) is among those it matched, or is unreadable too. A change SHALL be a bump only when it matched a version and all it matched are greater than its base or, when the base is unreadable, than each version the base matched.

#### Scenario: Bump reverted through an unreadable version
- **WHEN** the branch bumps 0.4.2 to 0.5.0, a later commit sets `VERSION` back to `0.4.2` twice, a still later one removes the duplicate, and `origin/main` is at 0.5.0
- **THEN** `check --main origin/main` exits 0 and reports version 0.4.2

#### Scenario: Bump reverted between two unreadable versions
- **WHEN** `origin/main` and the merge base are at 0.5.0, one branch commit sets `VERSION` to `0.6.0` twice, a later one sets it to `0.5.0` twice, and a still later one removes the duplicate
- **THEN** `check --main origin/main` exits 0 and reports version 0.5.0

#### Scenario: Unreadable bump reverted by a readable commit
- **WHEN** `origin/main` and the merge base are at 0.5.0, one branch commit sets `VERSION` to `0.6.0` twice, and a later one sets it to `0.5.0` once
- **THEN** `check --main origin/main` exits 0 and reports version 0.5.0

#### Scenario: Unreadable edit that keeps the matched versions
- **WHEN** the merge base is at 0.5.0, one branch commit sets `VERSION` to `0.6.0` twice, a later one adds a third `0.6.0` line, a still later one keeps one line, and the branch then merges `origin/main` at 0.6.0
- **THEN** `check --main origin/main` exits non-zero with `version_not_ahead_of_main`, naming 0.6.0 on the branch and on `origin/main`

### Requirement: Publish's network commands are bounded
Every `git` or `gh` network command `sw release` runs SHALL run under ADR 0012's bounds: 120 seconds, or 300 seconds for the paginated closed-PR read, and at most 32 MiB from each command. When one passes a bound, its process tree SHALL be stopped, and `sw release` SHALL exit 3 with `deadline_exceeded` or `response_too_large` as its `error`, naming the command. It SHALL NOT use a partial answer.

#### Scenario: Remote tags answer in time
- **WHEN** `sw release untagged` runs and `git ls-remote --tags origin` answers within its deadline
- **THEN** the command lists the untagged versions as before this change, and no limit is named

#### Scenario: Hung tag lookup
- **WHEN** publish runs and `git ls-remote --tags origin` never answers
- **THEN** `sw release` exits 3 within the deadline plus 10 seconds with `"error": "deadline_exceeded"` naming `git ls-remote`, no tag is created, and no process it started is still running

#### Scenario: Oversized closed-PR read
- **WHEN** store-backed publish reads merged PRs and the paginated `gh api` read prints more than 32 MiB
- **THEN** `sw release` exits 3 with `"error": "response_too_large"` naming `gh api`, and creates no tag

### Requirement: A cut-off tag push or release creation is decided by a read-back
If tag push or `gh release create` is cut off, read back only from the agreed destination. Count a tag done when the remote holds the expected annotated object at the release commit. In batch mode use the verified pre-push object; per-change uses the local tag object. Count an existing release done. A missing write reports the limit; an unreadable or changed destination leaves state unknown. Uncertain tag evidence SHALL NOT create a GitHub release.

#### Scenario: Push cut off after it landed
- **WHEN** the tag push passes its deadline after the selected remote received the local `v0.5.0` tag object
- **THEN** publish reports the tag as published, and goes on to create the GitHub release

#### Scenario: Push cut off while another clone's tag won
- **WHEN** the tag push passes its deadline, and the read-back finds `refs/tags/v0.5.0` on the selected remote at the release commit as a different tag object
- **THEN** publish exits 1 with `tag_mismatch` naming both tag objects, and creates no GitHub release

#### Scenario: Push cut off with origin's tag on another commit
- **WHEN** the tag push passes its deadline, and the read-back finds `refs/tags/v0.5.0` on the selected remote at another commit
- **THEN** publish exits 1 with `tag_conflict` naming both commits, and creates no GitHub release

#### Scenario: Release creation cut off before it landed
- **WHEN** `gh release create v0.5.0` passes its deadline and `gh release view v0.5.0` then finds no release
- **THEN** publish exits 3 with `"error": "deadline_exceeded"` naming `gh release create`, and says the tag is on the selected remote and a re-run creates the release

#### Scenario: Read-back fails too
- **WHEN** the tag push passes its deadline and the `git ls-remote` read-back fails
- **THEN** publish exits 3 saying the tag's state on the selected remote is unknown, and creates no GitHub release

#### Scenario: Remote retargeted after the tag push is cut off
- **WHEN** the tag push is cut off and the remote name now resolves to a different destination
- **THEN** publish does not use the new destination to decide what happened, reports unknown if the original cannot be read safely, and does not create a release from the uncertain result

#### Scenario: Batch push lands and the local tag moves before read-back
- **WHEN** the remote receives a verified batch tag object, the push is cut off, and the local tag ref moves before read-back
- **THEN** the matching remote object counts as published and release creation uses the pre-push verified notes, not the replacement annotation

### Requirement: A Release Notes section has one format
A proposal's `## Release Notes` section SHALL run to the next `##` heading or the end of the file and hold a summary of at most 600 characters, then one or more of the headings `### Added`, `### Changed`, `### Fixed` and `### Removed`, each at most once, each followed only by list items. Each item SHALL be at most 500 characters. Any other content SHALL make the section invalid.

#### Scenario: Valid section
- **WHEN** a section holds a one-sentence summary, `### Fixed` with two items and `### Added` with one
- **THEN** it parses to that summary and three items under `fixed` and `added`

#### Scenario: Unknown heading
- **WHEN** a section has a `### Security` heading
- **THEN** it is invalid, and the error names `Security` and its line

#### Scenario: Prose under a heading
- **WHEN** a line that is neither a list item, an indented continuation nor blank follows `### Changed`
- **THEN** it is invalid, and the error names that line

#### Scenario: No summary or no item
- **WHEN** a section starts with `### Added`, or has a summary and no list item
- **THEN** it is invalid, and the error says which is missing

#### Scenario: Item over the limit
- **WHEN** one item is 501 characters long after whitespace is collapsed
- **THEN** the section is invalid, and the error names the item's line

### Requirement: A Release Notes section tolerates comments, blank lines and wrapped items
Before parsing, HTML comments (`<!-- ... -->`, also across lines) SHALL be removed. Blank lines SHALL be allowed anywhere in the section. The summary SHALL be all text before the first `###` heading, joined with single spaces. A list item SHALL start with `-`, `*` or `+` and a space; a following line indented by at least one space or tab SHALL be joined to it.

#### Scenario: Template guidance comment left in
- **WHEN** a section still holds the template's `<!-- ... -->` guidance between the heading and the summary, and under `### Added`
- **THEN** it parses as if the comments were absent

#### Scenario: Only a comment
- **WHEN** a section holds nothing but the template's comment
- **THEN** it is invalid, and the error says the summary is missing

#### Scenario: Wrapped item
- **WHEN** an item's text continues on the next line, indented by two spaces
- **THEN** the two lines are one item, joined with a single space

#### Scenario: Unindented line after an item
- **WHEN** an unindented line that is not a list item follows an item under `### Fixed`
- **THEN** the section is invalid, and the error names that line

#### Scenario: Two-paragraph summary
- **WHEN** the summary is two sentences on two lines separated by a blank line
- **THEN** the summary is both sentences joined by one space

### Requirement: Notes open with the release summary and group the items
When a range has a valid section, notes SHALL open with the per-change or batch summary, then group items under `Added:`, `Changed:`, `Fixed:` and `Removed:` in that order and by change within each group. Omit empty groups. Changes without a valid section SHALL follow under `Changes:`, one `- <name> (#<pr>): <why>` line each.

#### Scenario: One change with a section
- **WHEN** a per-change range holds only `fix-m4-gaps` (#129), whose section has a summary and eight `Fixed` items
- **THEN** the notes are the summary, a blank line, `Fixed:` and the eight items, and nothing under `Added:`, `Changed:`, `Removed:` or `Changes:`

#### Scenario: Exact layout of several groups
- **WHEN** the per-change range holds `old-x` (#7, no section) then `new-y` (#8), whose section has summary `S.`, `### Fixed` item `F (#5)` and `### Added` item `A`
- **THEN** the notes are exactly `S.`, blank, `Added:`, `- A (#8)`, blank, `Fixed:`, `- F (#5)`, blank, `Changes:`, `- old-x (#7): <why>`, with one blank line between groups and no trailing blank line

#### Scenario: Two changes with sections
- **WHEN** the per-change range holds `add-a` then `add-b`, both with sections, and both have `Added` items
- **THEN** the notes open with `add-b`'s summary, and `Added:` lists `add-a`'s items before `add-b`'s

#### Scenario: A change with a section and an older one without
- **WHEN** the per-change range holds `old-x` (no section) then `new-y` (a section with one `Changed` item)
- **THEN** the notes are `new-y`'s summary, `Changed:` with its item, then `Changes:` with `- old-x (#<pr>): <why>`

#### Scenario: Many items
- **WHEN** the sections in the range hold 170 items together
- **THEN** the notes list the first 150 in group and change order, the line `…and 20 more items` follows the 150th item directly with no blank line, a group whose items all fall past the 150th is left out, and `Changes:` (when present) follows after one blank line

#### Scenario: More than 100 changes in the range
- **WHEN** the per-change range holds 120 changes, only the last of which (the bumping change) has a section
- **THEN** the notes open with that change's summary and list its items, and `Changes:` lists the first 100 of the other 119 by name only, then `…and 19 more`

#### Scenario: A batch has sections and a fallback change
- **WHEN** preparation reads valid Added and Fixed notes from different archives and an older archive with no section
- **THEN** the committed body starts with `Changes in <tag>:`, groups the valid items in heading and change order, and lists the older archive under `Changes:`

### Requirement: The release summary comes from the bumping change
In per-change mode, the summary SHALL come from the only change with valid notes and a checked `release.sh bump --to <V>` or `sw release bump --to <V>` task in the range. Otherwise use the last valid section in notes order. Batch notes SHALL introduce the batch instead.

#### Scenario: Bumping change archived with another in the same commit
- **WHEN** the release commit adds the archives `2026-11-02-b-bump` (its `tasks.md` has `- [x] 3.1 release.sh bump --to 0.9.0`) and `2026-11-02-c-other`, both with valid sections, and `c-other` sorts last
- **THEN** the notes open with `b-bump`'s summary

#### Scenario: No change has a bump task
- **WHEN** no archived `tasks.md` in the range has a ticked `release.sh bump --to 0.9.0` task, and `add-a` then `add-b` have valid sections
- **THEN** the notes open with `add-b`'s summary

#### Scenario: Bumping change without a valid section
- **WHEN** the change with the bump task has no section, and an earlier change in the range has one
- **THEN** the notes open with the earlier change's summary

#### Scenario: Native bump task wins over a later-sorting archive
- **WHEN** the release commit adds `2026-11-02-b-bump`, whose `tasks.md` has `- [x] 3.1 <sw> release bump --to 0.9.0`, and `2026-11-02-c-other`, both with valid sections, and `c-other` sorts last
- **THEN** the notes open with `b-bump`'s summary

#### Scenario: A batch covers an earlier bump
- **WHEN** a batch range includes a previously untagged bump and other changes
- **THEN** the generated notes introduce the batch and list the items from all relevant archived proposals without using that bump's summary

### Requirement: An item without a reference gets its change's PR
An item that names no issue or PR (`#<n>` or `<owner>/<repo>#<n>` outside a code span) SHALL be listed with ` (#<pr>)` appended, `<pr>` being its change's PR from main's commit subject or the store-backed code-merge proof. With no PR known, the item SHALL be listed as written.

#### Scenario: Item without a reference
- **WHEN** `add-a` merged as #140 and its section has the item `New --dry-run flag`
- **THEN** the notes list `- New --dry-run flag (#140)`

#### Scenario: Item with its own reference
- **WHEN** an item reads `Bounded tag push (#111)`
- **THEN** it is listed as written, without `(#140)` appended

#### Scenario: Reference only inside a code span
- **WHEN** an item reads ``Parse `#123` comments`` and its change merged as #140
- **THEN** it is listed with ` (#140)` appended

#### Scenario: Local merge with no PR
- **WHEN** a `finish: local` change whose merge subject names no PR has the item `New --dry-run flag`
- **THEN** it is listed as `- New --dry-run flag`

### Requirement: An invalid section falls back to the Why line
An invalid `## Release Notes` section or a proposal over 64 KiB SHALL yield a fallback entry under `Changes:` and a warning naming the change and first error. Per-change `status` and first `publish` derive those warnings and can read the Why line from an oversized proposal. Batch `prepare` can use the Why line within its read bound, otherwise it lists the name. Batch `status` and `publish` SHALL NOT derive archive warnings.

#### Scenario: Unknown heading in an archived proposal
- **WHEN** per-change publish runs for V and one change's archived section has a `### Security` heading
- **THEN** the tag is created, the notes list that change under `Changes:` with its Why line, and the JSON's `warnings` names the change and `Security`

#### Scenario: Valid sections
- **WHEN** every section in the range checked by batch prepare or per-change status is valid
- **THEN** `warnings` is an empty list

#### Scenario: Proposal over the read bound
- **WHEN** per-change mode reads a 70 KB archived `proposal.md` with a valid section in its first 64 KB
- **THEN** that change is listed under `Changes:`, and `warnings` names it and the 64 KB limit

#### Scenario: Publish re-run after the tag exists
- **WHEN** per-change publish runs again for V after its tag was created, and an archived section in the range is invalid
- **THEN** the notes reported are the tag's message, and `warnings` is `[]`

#### Scenario: A batch contains an invalid or oversized proposal
- **WHEN** batch prepare reads an invalid section or finds an oversized proposal
- **THEN** the committed notes include the fallback entry under `Changes:` even if no section is valid, and prepare reports a warning; status and publish use the committed notes without looking up the archive again

### Requirement: One proposal's section can be checked before it merges
`sw release notes --proposal <file>` SHALL parse that file's section and print its summary, its items by heading and the line the notes would give each item (an unreferenced item's line ending in the literal ` (#<pr>)`), with no git or network call and whether or not releases are enabled. A valid section SHALL exit 0. An invalid one SHALL exit 1 with `release_notes_invalid` and every error, and a file without the section SHALL exit 1 with `no_release_notes`.

#### Scenario: Valid section
- **WHEN** the bump task runs `notes --proposal openspec/changes/add-a/proposal.md` on a valid section
- **THEN** it exits 0, and its JSON holds the summary and each item under its heading

#### Scenario: Two errors
- **WHEN** the section has an unknown heading and an item over 500 characters
- **THEN** it exits 1 with `release_notes_invalid` and both errors, each with its line

#### Scenario: No section
- **WHEN** the proposal has no `## Release Notes` heading
- **THEN** it exits 1 with `no_release_notes`

#### Scenario: Missing file
- **WHEN** `--proposal` names a file that does not exist
- **THEN** it exits 2 with a usage error naming the path

#### Scenario: File over the read bound
- **WHEN** `--proposal` names a 70 KB file whose first 64 KB hold a valid section
- **THEN** it exits 1 with `release_notes_invalid` and an error naming the 64 KB limit

### Requirement: The bump task writes the release summary
With releases enabled in per-change mode, the task that bumps the version SHALL rewrite the summary of the bumping change's section to describe the whole release, and check it with `sw release notes --proposal`. In either mode the proposal instruction SHALL ask for the section when `release.enabled` is true, and apply SHALL keep its items current with what the change ships.

#### Scenario: Bump task in a project with releases
- **WHEN** the tasks of a change in a project with per-change releases are written
- **THEN** the last group's bump task names rewriting the section's summary for the release and verifies it with `sw release notes --proposal`

#### Scenario: Batch tasks leave the version alone
- **WHEN** the tasks of a change in a project with batch releases are written
- **THEN** no bump task is added, and apply still validates edits to the proposal's release notes

#### Scenario: Releases off
- **WHEN** `release.enabled` is false and a proposal is written
- **THEN** the instruction does not ask for a `## Release Notes` section, and no task checks one

### Requirement: The release skill names the proposal in the planning repo
`specwright-release` SHALL tell the bump task to check the section with `sw release notes --proposal <proposal.md>`. It SHALL say that `<proposal.md>` is the change's proposal in the planning repo: in the store when the project is store-backed. No Specwright skill text SHALL pass `--proposal` a path fixed under the code checkout's `openspec/`.

#### Scenario: Store-backed project
- **WHEN** an agent follows the release skill's notes check for change `add-a` in a project whose planning lives in a store at `../plans`
- **THEN** the command it is told to run names the proposal as `<proposal.md>`, the skill says that file is in the store, and the skill's notes section does not contain `openspec/changes/<change>/proposal.md`

#### Scenario: A hardcoded path comes back
- **WHEN** any `skills/*/SKILL.md` contains `--proposal openspec/`
- **THEN** the release skill-text test fails and names that file

### Requirement: Release operations run in the project's sw
Call `sw release` directly. Per-change mode SHALL preserve its options, JSON fields, errors and exits 0/1/2/3. Read the VCS backend in process. Do not start Python, bash, sh or a shipped script for release work; batch ship may use the platform shell only for the project's configured `pr.validate`. If the installed version is missing or differs from the running `sw`, print one `sw_mismatch` JSON document and exit 1 without falling back.

#### Scenario: Publish without Python or bash
- **WHEN** `sw release publish --version 0.5.0` runs on Linux, Windows and macOS with failing `python`, `python3`, `bash` and `sh` first on `PATH` for `sw`, a merged release commit for 0.5.0, a bare origin and a fake `gh`
- **THEN** it exits 0 with `tag_local: created`, `tag_remote: pushed` and `github_release: created`, the tag is on origin, and none of the failing programs was started by `sw`

#### Scenario: Check reads the GitButler backend in process
- **WHEN** `sw release check --main origin/main` runs without `--branch` in a code repo whose settings select `vcs: gitbutler`, with no shipped script on disk
- **THEN** it exits 2 with the existing usage error asking for `--branch`, and no `sw vcs` or `sw pr` process starts

#### Scenario: Status keeps its document
- **WHEN** per-change `sw release status --version 0.5.0` runs on a repository where the Python `release.sh` printed a status document before the port
- **THEN** the document has the same fields with the same values, apart from message wording

#### Scenario: No matching sw
- **WHEN** `sw release --dir <project> untagged` runs and the project's installed version differs from the running `sw` or is missing
- **THEN** it prints one `sw_mismatch` JSON document, exits 1, and reads no tag and starts no `git ls-remote`

### Requirement: Version file patterns are JavaScript regular expressions
Each `release.version_files` pattern SHALL be a JavaScript regular expression read in Unicode and multiline mode, so `^` and `$` match at each line, including before a CRLF line end. A pattern that mode refuses, including Python-only syntax such as `(?P<name>`, `\A`, `\Z` and `(?i)`, SHALL stop the run before any read or write with `bad_version_files`, naming the entry. A pattern SHALL never be matched under another meaning than the one it was written for.

#### Scenario: Shipped patterns read the version
- **WHEN** `release.version_files` holds `VERSION: '^(\d+\.\d+\.\d+)$'`, `README.md: 'badge/version-(\d+\.\d+\.\d+)-blue'` and `"skills/*/SKILL.md": '^  version: (\S+)$'`, and every file carries `0.4.2`
- **THEN** `sw release check` exits 0 with version `0.4.2` and the files it read

#### Scenario: CRLF line ends
- **WHEN** the `VERSION` file holds `0.4.2` followed by a CRLF and its pattern is `^(\d+\.\d+\.\d+)$`
- **THEN** check reads `0.4.2`, and `bump --to 0.4.3` writes `0.4.3` followed by the same CRLF

#### Scenario: Python-only syntax
- **WHEN** a `release.version_files` pattern is `(?P<v>\d+\.\d+\.\d+)` or starts with `\A`
- **THEN** `check`, `bump`, `status`, `untagged` and `publish` exit 1 with `error: bad_version_files` naming that entry, and no file, tag or release is written

### Requirement: A misreadable settings line stops a release
Release subcommands that read `openspec/specwright.yaml` SHALL stop with `bad_settings`, exit 1, naming the line, when the settings reader refuses the file, a plain `yes` or `no` value included, before any git call, network call or write. `notes` reads no settings and SHALL be unaffected.

#### Scenario: Settings read as written
- **WHEN** `openspec/specwright.yaml` holds the shipped `release:` block with `enabled: true` and `sw release check` runs
- **THEN** check exits 0 and reports the version

#### Scenario: Misreadable line
- **WHEN** `openspec/specwright.yaml` has a line under `release:` indented with a tab, or a `release:` key given twice, and `sw release publish --version 0.5.0` runs
- **THEN** it exits 1 with `error: bad_settings` naming the line, and no tag is created, pushed or released

#### Scenario: A yes for enabled
- **WHEN** `release.enabled` is written `yes` and `sw release publish --version 0.5.0` runs
- **THEN** it exits 1 with `error: bad_settings` naming the line, `true` and `false`, and no tag is created, pushed or released

#### Scenario: Notes ignores the settings
- **WHEN** the same settings file is present and `sw release notes --proposal proposal.md` runs on a valid proposal
- **THEN** it exits 0 and prints the section's summary and items

### Requirement: Bump refuses a version file that is not UTF-8
Bump SHALL check every version file it would rewrite before it writes any file. When one is not valid UTF-8, it SHALL stop with `bad_version_files`, exit 1, naming that file, and SHALL change no file. Reads by `check`, `status`, `untagged` and `publish` SHALL still read the version from such a file.

#### Scenario: Valid UTF-8 files
- **WHEN** every version file is valid UTF-8 and carries `0.4.2`, and `sw release bump --to 0.4.3` runs
- **THEN** it exits 0 and every file carries `0.4.3`

#### Scenario: A malformed file after a valid one
- **WHEN** `VERSION` is valid UTF-8, `README.md` holds the byte `0xFF` outside its version badge, both carry `0.4.2`, and `sw release bump --to 0.4.3` runs
- **THEN** it exits 1 with `error: bad_version_files` naming `README.md`, and both files keep their exact bytes

#### Scenario: Check reads the malformed file
- **WHEN** the same `README.md` holds `0xFF` and `sw release check` runs
- **THEN** it exits 0 with version `0.4.2`

### Requirement: Release timing is configurable
With releases enabled, `release.mode` SHALL be `per-change` (the default) or `batch`. Batch change proposals SHALL keep their `## Release Notes` section, and apply SHALL keep it current. Batch change tasks SHALL NOT bump version files. `release.auto` SHALL have no effect in batch mode.

#### Scenario: Existing release settings
- **WHEN** a project enables releases and omits `release.mode`
- **THEN** it plans a per-change bump and retains the existing publication order and `release.auto` behavior

#### Scenario: Batch change planned and applied
- **WHEN** a project enables `release.mode: batch` and plans and applies a user-visible change
- **THEN** the proposal holds its release notes, the tasks have no bump, and the configured version files keep their version

#### Scenario: Invalid mode
- **WHEN** a settings-reading release command finds `release.mode: weekly`
- **THEN** it stops with `bad_settings` naming the value and both valid modes before git calls or writes, and `sw release notes --proposal` remains independent of the setting

### Requirement: A batch is prepared on its own branch
`sw release prepare --to V` SHALL preflight main and use the selected VCS to make one `chore(release): vV` commit on `release/vV`. Before reporting it, verify that captured main is its only parent and check the subject, exact paths and bytes, unchanged version-file modes and a regular `release-notes/vV.md` entry. Prepare SHALL NOT push, open or merge a PR, write to main or tag anything.

#### Scenario: Clean checkout at current main
- **WHEN** the user asks to prepare a batch to 0.6.0 and all configured version files on the captured main agree at 0.5.1
- **THEN** `release/v0.6.0` has exactly one commit above that main, with version files at 0.6.0 and its notes file, and the report names the branch, commit and notes file
- **AND** main and all remote branches and tags are unchanged

#### Scenario: Unusable checkout or target
- **WHEN** the checkout has changes, does not match the captured main, the target is not greater than main's version, the target tag or branch already exists, or an existing notes path would be overwritten
- **THEN** preparation refuses with the reason and does not write version files, notes, branch commits or tags

#### Scenario: Target is older than a published release
- **WHEN** main's version was lowered after a tag and the requested target is no greater than the latest published version
- **THEN** preparation refuses without creating a branch, rewriting files, or tagging

#### Scenario: A version file fails preflight
- **WHEN** a configured file does not read exactly one version, is not valid UTF-8, or disagrees with the other version files
- **THEN** preparation names the file and creates neither the branch nor a version or notes edit

#### Scenario: A write fails after branch creation
- **WHEN** the branch was created but writing or committing the release fails
- **THEN** preparation reports the branch and the failed operation, does not report a ready candidate, and does not push, reset or delete any ref

#### Scenario: Backend reports a commit on the wrong base
- **WHEN** the selected VCS leaves a branch with a different or an extra parent, or the committed paths, versions or notes do not match the preparation
- **THEN** prepare reports the mismatch and the branch without reporting a ready candidate, pushing, or undoing the commit

#### Scenario: A commit hook edits a version file outside its capture
- **WHEN** a commit hook changes a non-version line in a version file while leaving V intact
- **THEN** prepare identifies the unexpected committed content, leaves the branch for inspection and does not report it as ready

#### Scenario: A hook changes a version file mode or makes the notes a symlink
- **WHEN** a hook preserves the planned blob contents but changes a version file's executable bit or commits the notes as a symlink
- **THEN** prepare names the unexpected mode without reporting a ready candidate or undoing the commit

#### Scenario: Git checkout hook fails after creating the branch
- **WHEN** Git creates `release/vV` and its checkout hook returns a failure
- **THEN** prepare names the branch and checkout failure without editing version files, committing notes or reporting a ready candidate

#### Scenario: jj cannot advance the release bookmark
- **WHEN** jj produces a commit but fails to move `release/vV` to that commit
- **THEN** prepare reports the failed advance, does not report a ready candidate and does not push or reset the bookmark

#### Scenario: GitButler reports a different target or foreign assignment
- **WHEN** the workspace target does not equal current main or a version path belongs to another applied branch
- **THEN** prepare refuses rather than bump or commit on the wrong branch

### Requirement: The release skill ships only the prepared batch branch
Ship SHALL check the prepared version against freshly fetched main before validation or push. Push only the prepared commit to `release/vV`. Reuse the branch, commit, repository, base and account on retry. Report success only if the PR matches the prepared head and base. Prepare and ship SHALL NOT merge, push main or publish. The maintainer lands the reviewed version and notes on main through a PR or local merge and required push, then requests publication separately for that version.

#### Scenario: Prepared batch is ready for review
- **WHEN** the release branch still matches the prepared commit and validation succeeds for the selected GitHub destination
- **THEN** the skill pushes only `release/vV` and opens or finds its release PR, without making an OpenSpec change or publishing a tag

#### Scenario: Validation fails or the branch tip changed
- **WHEN** freshly fetched main carries the prepared version or a newer one, validation fails, or the checked tip no longer matches the prepared commit
- **THEN** no branch is pushed and no PR is created by that run

#### Scenario: Git status hides a validator input
- **WHEN** a tracked file is marked assume-unchanged or skip-worktree and `pr.validate` is configured
- **THEN** ship names the flagged file and stops before validation or push

#### Scenario: Git settings hide a changed submodule
- **WHEN** a submodule differs from the prepared commit and Git is configured to ignore it
- **THEN** ship refuses the dirty checkout before validation or push

#### Scenario: Validation needs a submodule checkout
- **WHEN** `pr.validate` is configured and a submodule is not checked out at its recorded revision
- **THEN** ship refuses before validation or push and asks for the recorded submodule checkout

#### Scenario: Branch moves after the push reads the expected tip
- **WHEN** the release branch moves after the push has bound the verified commit
- **THEN** the push sends at most the verified commit to `release/vV`, never its unverified replacement

#### Scenario: Release remote changes
- **WHEN** the push destination no longer matches the repository selected for the release PR
- **THEN** the skill stops before pushing or opening a PR

#### Scenario: Pull request creation fails
- **WHEN** the release branch push succeeds but opening the PR fails
- **THEN** the skill reports the pushed branch, commit, repository, base and failure. On retry it verifies that commit and reuses any matching already-created PR without editing its body

#### Scenario: A release push cannot be confirmed
- **WHEN** ship attempts a push and cannot verify the resulting release ref
- **THEN** it reports `branch_pushed: null` and does not create a PR; retry reads the remote ref before deciding whether to push

#### Scenario: PR lookup returns a different head or base
- **WHEN** the release branch was verified remotely but PR creation or lookup returns a PR with a different observed head or base
- **THEN** report the mismatch and do not report a successful handoff or change the PR

#### Scenario: Release branch will merge locally
- **WHEN** the project uses a local merge or the selected remote has no supported PR interface
- **THEN** the skill reports the prepared branch and does not push or open a PR

### Requirement: A batch collects archives across unpublished versions
Preparation SHALL collect archives through captured main and record it in the notes. Start after main recorded by the highest eligible release on the selected remote, or in local tags without a remote. Use its tag commit only if tree lookup confirms the notes file is absent. With no qualifying tag, use all of main. Untagged bumps do not set the boundary. Unreadable evidence or history too short to prove the range SHALL stop preparation before branch creation.

#### Scenario: Earlier bumps were never tagged
- **WHEN** v0.4.2 is the latest published release, main contains untagged 0.5.0 and 0.5.1, and several changes were archived at and after those version commits
- **THEN** preparing 0.6.0 includes the archived changes after v0.4.2 through the captured main, in main's first-parent order, and creates neither v0.5.0 nor v0.5.1

#### Scenario: A previous tag is local only
- **WHEN** a selected remote has v0.4.2 and a local v0.5.0 never reached that remote
- **THEN** preparing 0.6.0 starts after the published v0.4.2, not after the local v0.5.0

#### Scenario: First batch with no published release
- **WHEN** main has no published release tag and archives predate the version the checkout currently carries
- **THEN** preparing the first batch includes those archives as well

#### Scenario: An archive lands between preparation and the release merge
- **WHEN** batch V covers main through A, archive B lands after A but before V merges, and the next batch is prepared and published
- **THEN** V's published notes remain unchanged, the following batch includes B without repeating V's archives, and preparation after that batch does not include B again

#### Scenario: Prior batch notes do not name a main commit
- **WHEN** the previous tagged release has a batch notes file but its recorded main is missing, malformed or outside the tag's first-parent history
- **THEN** preparation reports the invalid boundary and does not create a release branch or fall back to the tag commit

#### Scenario: The prior notes entry is unreadable
- **WHEN** the previous tagged tree has a notes entry but its blob cannot be read
- **THEN** preparation reports unreadable notes, creates no branch, and does not use the tag commit as a fallback

#### Scenario: Main history is too shallow to select a range
- **WHEN** shallow history prevents establishing the first-parent version history or checking the recorded preparation commit
- **THEN** prepare reports insufficient history and creates no release branch

#### Scenario: A merged side branch has shallow history
- **WHEN** store-backed batch preparation needs PR merge evidence and the code clone is shallow, even though the code main's first-parent chain is complete
- **THEN** prepare asks for full code history and creates no release branch

#### Scenario: A published tag disagrees with main history
- **WHEN** the highest release tag that names a version from main points at a different commit, or the selected remote's tags cannot be read
- **THEN** prepare reports the conflicting or unavailable tag evidence, creating no release branch

#### Scenario: Lightweight previous release tag without batch notes
- **WHEN** the highest eligible release tag is lightweight, points to its version commit, and the tree at that commit has no batch notes file
- **THEN** preparation starts its archive range after the tagged commit

#### Scenario: Lightweight previous release tag with batch notes
- **WHEN** the highest eligible release tag is lightweight and its tagged version commit contains valid batch notes
- **THEN** preparation starts after the recorded main commit, not the tagged commit

#### Scenario: A higher tag exists only off main
- **WHEN** a higher release tag names a version that never appeared in current main's first-parent history
- **THEN** the tag does not replace the previous-release anchor found on main

#### Scenario: Tag version order differs from history order
- **WHEN** the tagged v0.5.0 commit precedes a tagged v0.4.3 commit on main
- **THEN** v0.5.0 anchors the batch and a lower target is refused

#### Scenario: Local tag inventory fails
- **WHEN** there is no selected remote and the local tag command fails
- **THEN** prepare reports a read failure without treating the history as untagged and without creating a branch

#### Scenario: An archive is only on a change branch
- **WHEN** a proposal exists on a branch or is archived off main and no archive for that change is on main at preparation
- **THEN** it contributes no notes to the batch

#### Scenario: A separate planning store supplies the archive
- **WHEN** a store-backed project's change has a code-merge proof in range and its proposal is archived on the selected store main
- **THEN** preparation includes the proposal, leaves out planning-only and pending-code changes, and commits only in the code repository

#### Scenario: A store archive arrives too late
- **WHEN** a code change's merge belongs to the prepared range but its archive has not reached store main at preparation
- **THEN** it is not in that batch's notes, and a later batch does not add it solely because the archive arrived after the earlier batch's tag

### Requirement: Batch publication uses committed release notes
Batch `status` and `publish` SHALL find V's first main commit and verify the version files. The committed notes SHALL begin with `<!-- specwright-batch-main: <oid> -->` (40 or 64 lowercase hex digits) and two LF bytes. Use the remaining non-whitespace body verbatim, ending in one LF. Keep the verified tag object and body through push, read-back and release creation. Publish SHALL NOT require PR evidence, a merge shape or range freshness. Verify the recorded main in the next preparation instead.

#### Scenario: A release branch reaches main
- **WHEN** a batch reached main by squash, merge, or local merge and a later change is now also on main
- **THEN** publish tags the first main commit that carried V, uses its committed notes for the annotation and optional GitHub release, and creates no intermediate tags

#### Scenario: Release PR has not merged
- **WHEN** the version and notes exist only on the release branch
- **THEN** publish reports that the version is not on main and does not write a tag or release

#### Scenario: Main advanced after preparation
- **WHEN** another change lands after preparation and the batch then reaches main with version V and its committed notes
- **THEN** publish tags the commit that brought V to main and uses those notes without adding anything from the intervening change

#### Scenario: Main carries the batch without a PR
- **WHEN** the version commit has one parent and no PR-shaped subject, but its committed notes exist and its configured files all read V
- **THEN** the absence of a PR or a merge-shaped commit does not stop publication

#### Scenario: Non-GitHub target
- **WHEN** a batch with agreeing versions and committed notes is merged locally and the selected remote is not GitHub
- **THEN** publish can push the annotated tag to that remote and reports that no GitHub release was created

#### Scenario: No remote is available for publication
- **WHEN** the batch is on local main but there is no selected code remote
- **THEN** publish names the missing remote and creates no tag, as it does for a per-change release

#### Scenario: An old bump has no batch notes
- **WHEN** batch publish is requested for a merged per-change bump with no committed batch notes and no existing tag
- **THEN** it reports the missing notes and creates no tag or release

#### Scenario: Committed versions disagree
- **WHEN** the selected main commit has notes for V but one of its configured version files has another version
- **THEN** publish identifies the disagreement and writes no tag or release

#### Scenario: The committed notes cannot be used
- **WHEN** the version's notes file is empty, contains a NUL, is not a regular file, is larger than 1 MiB, is invalid UTF-8, or does not have a single final LF
- **THEN** first publication reports the invalid file and writes no tag or release

#### Scenario: The committed notes contain metadata but no changelog
- **WHEN** the file contains the exact metadata line and separator but no non-whitespace text follows
- **THEN** publication reports invalid notes and writes no tag or release

#### Scenario: A local-only tag has different notes
- **WHEN** V already has a local annotated tag on the right commit and its body differs from the committed notes, with no tag on the selected remote
- **THEN** publish reports the mismatch without editing or pushing the tag or creating the release

#### Scenario: The local tag ref changes after verification
- **WHEN** the local tag ref moves after publish has verified the original annotation
- **THEN** any push and read-back use the verified object, the replacement is never sent, and any GitHub release uses the verified notes

#### Scenario: A remote-only tag has different notes
- **WHEN** the selected remote has an annotated tag at V's release commit but its annotation differs from the notes file, and there is no local tag
- **THEN** publish names the tag and file and does not install a local tag, change the remote tag or create a GitHub release

#### Scenario: A batch tag points at another commit
- **WHEN** a local or remote tag for V points anywhere other than V's selected main commit
- **THEN** publish reports both commits and leaves tags and release state unchanged

#### Scenario: The notes contain non-ASCII text and blank lines
- **WHEN** first publication reads a committed notes file with a preparation comment and a body with interior blank lines and non-ASCII text
- **THEN** the raw annotation and the file supplied to GitHub both contain exactly the committed body, including the final LF, without the preparation comment

#### Scenario: A release page is missing for an existing matching tag
- **WHEN** the merged batch already has its annotated tag on the selected remote but has no GitHub release
- **THEN** if the annotation matches the committed notes, publish creates the missing release from that annotation and does not recreate or push the tag

### Requirement: Batch status reads the committed candidate
Batch `status` SHALL report the requested version, main ref, release commit, files, committed notes path and text, and tag and release state. It SHALL NOT reconstruct preparation-time archive ranges or warnings from current history or from the working tree.

#### Scenario: Notes changed in the working tree
- **WHEN** an unpublished batch is on main and someone edits the working copy of its notes without committing
- **THEN** status reports V, its commit and original committed notes, and performs no write

#### Scenario: Notes missing on main but present on another branch
- **WHEN** status finds V on main without the committed notes file
- **THEN** it names that missing file and reports no ready candidate

### Requirement: Batch preparation requires a batch-capable installation
The release skill SHALL use the installed `sw` selected by the project stamp. If that binary lacks `release prepare`, the skill SHALL stop without using per-change bump and tell the maintainer to install a version with batch support. A source checkout can install the binary and matching skills from its own tree without changing tracked version files.

#### Scenario: The matching binary predates batch preparation
- **WHEN** the stamped binary starts but does not recognize `release prepare`
- **THEN** no release branch, version edit or per-change bump is made. After a source install of the batch-capable tree with the same version stamp, the command can prepare the branch

### Requirement: Batch guidance distinguishes first publication from a retry
Batch release instructions SHALL require publishing each batch before preparing the next. Stop before first publication if the order is unknown. After a failed GitHub release create, retry the same version only after the maintainer verifies the remote tag and reviewed notes and confirms the destination has not changed. Stop on conflict or unknown state. The CLI does not verify publication order or the original retry destination.

#### Scenario: First publication after sequential preparation
- **WHEN** the maintainer prepared a new batch after any preceding batch was published and landed the version and notes on main
- **THEN** the instructions direct them to explicitly publish the reviewed version

#### Scenario: First publication with unknown order
- **WHEN** the maintainer cannot establish the sequence and has not confirmed a partial publication at the intended remote, even if a failed push left a local tag
- **THEN** the instructions stop before publication and do not use the local tag as proof of a published batch

#### Scenario: Maintainer confirms a partial publication
- **WHEN** a GitHub release creation failed after a tag push and the maintainer checks by hand that the intended remote has the tag for the reviewed version with the reviewed notes
- **THEN** the instructions direct the maintainer to retry the same named version at that destination without preparing a replacement or rewriting the tag

#### Scenario: Conflicting or unverified tag on retry
- **WHEN** the tag does not match the expected release at the original destination or its result remains unknown
- **THEN** the instructions report the conflict or unknown result and direct the maintainer to stop without a write

#### Scenario: Configured destination changes before a retry
- **WHEN** the maintainer confirmed a partial publication but the currently configured effective destination no longer matches the confirmed destination
- **THEN** the instructions direct the maintainer to stop before any retry or write

### Requirement: Batch publish verifies an existing GitHub release
On every batch publish lookup, including after a create conflict or cutoff, `sw` SHALL accept an existing GitHub release only if it is published and its body exactly matches the approved notes at the release commit. A draft, mismatch, or unreadable evidence SHALL stop publish. Publish SHALL NOT edit or publish an existing release automatically. Per-change publishing and read-only status SHALL be unchanged.

#### Scenario: Published release matches the approved notes
- **WHEN** the batch tag and a published GitHub release already exist with the approved body
- **THEN** publish reports the release as existing without creating or editing it

#### Scenario: Existing release is a draft
- **WHEN** a GitHub release for the batch tag is a draft, even with the approved body
- **THEN** publish reports that the release is a draft and does not publish, replace or edit it

#### Scenario: Existing published release has different notes
- **WHEN** the published release body differs from the approved body, including a difference only in the final LF
- **THEN** publish reports that the release notes differ and leaves the release unchanged

#### Scenario: Create conflicts or is cut off
- **WHEN** release creation conflicts or is cut off and the read-back finds a draft or a published release with different notes
- **THEN** publish reports the specific refusal, does not count the release as created or existing, and does not attempt another write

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

### Requirement: Project release versions have a configured ordering

`release.version_scheme` SHALL accept `numeric` (the default), `semver`, or `calver`. `numeric` preserves existing behavior. `semver` uses Semantic Versioning 2.0.0 precedence. `calver` orders `YYYY.MM.PATCH` by year, month and patch. The selected scheme SHALL govern version validation and ordering in per-change and batch release commands, not the installed Specwright version.

#### Scenario: Pre-release versions are ordered numerically
- **WHEN** `release.version_scheme` is `semver` and `1.4.0-rc.2` is the current version
- **THEN** `1.4.0-rc.10` is a greater target and `1.4.0` is greater than both; tags and batch notes use the exact version spelling

#### Scenario: Build metadata is not a bump
- **WHEN** `release.version_scheme` is `semver` and the target differs from the current version only in build metadata
- **THEN** the target is refused as not greater before any write

#### Scenario: Calendar release boundary
- **WHEN** `release.version_scheme` is `calver` and `2030.12.2` is the current version
- **THEN** `2031.01.0` is a greater target and `2031.13.0` is refused before writing files
- **AND** `2031.1.0` is refused; calendar months must be zero-padded to two digits

#### Scenario: Scheme does not change installed version
- **WHEN** a CalVer project installs or updates Specwright
- **THEN** the installed `sw` version stamp and store compatibility check still use Specwright's own version

#### Scenario: Unsupported scheme
- **WHEN** releases are enabled and `release.version_scheme` is not a supported value
- **THEN** an affected release command reports `bad_settings` before writing or contacting a remote

#### Scenario: Current version is incompatible with the configured scheme
- **WHEN** a project selects `calver`, but the configured file patterns capture `1.4.0` as the current version
- **THEN** bump, check and batch prepare or ship report `bad_current` before writing any file, branch or tag

#### Scenario: Earlier tags use an incompatible scheme
- **WHEN** the current version is valid under an opt-in scheme but old first-parent versions are not
- **THEN** older ordering and tagged-boundary selection ignore the incompatible values; without a compatible tag, per-change notes use the history basis and batch notes use the whole first-parent history

#### Scenario: Equal SemVer precedence in previous tags
- **WHEN** two tags in history differ only in build metadata and tie for the highest SemVer precedence
- **THEN** the previous-tag selection uses the one whose version first appeared later in first-parent history
