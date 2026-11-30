---
name: specwright-release
description: "Prepare and publish Specwright releases through the project's `sw` binary. Batch mode collects archived notes and bumps the version on a dedicated release branch. Per-change mode bumps in each change and supports backfills. Triggers: 'prepare a release', 'publish v0.5.0', 'backfill a tag', or finish, PR watch or roadmap close offering a per-change release."
metadata:
  version: 0.42.0
---

# Specwright Release

**`<sw>`.** Specwright's own work runs in one binary, `sw`, which the install prompt places. Read `openspec/.specwright/VERSION` in the code checkout; it must be `x.y.z` with an optional `-<pre-release>` and `+<build>` suffix and nothing else. Any other value (a path, a space, an empty file, no file): stop before building any path and tell the user to rerun the install prompt. `<sw>` is `<home>/.specwright/bin/<VERSION>/sw` (`sw.exe` on Windows); `<home>` is `SPECWRIGHT_HOME` when set, else the user's home. Never run an `sw` found on `PATH`, another version's binary or a copy elsewhere. When that file does not exist, stop the step and tell the user to rerun the install prompt. Before the first other `<sw>` command of a run, run `<sw> version --json` with a 10-second tool timeout and stop unless it exits 0 in time and prints one JSON object whose `version` is `<VERSION>` and which reports interface 3: on any other result run no other `<sw>` command and tell the user to rerun the install prompt. A project at an older version, whose binary reports interface 2 or 1, stops the same way; tell the user to update this project. Any `<sw>` command that prints a `sw_mismatch` document (the binary and the project's `VERSION` differ) stops the step the same way, showing its `message`. Every `<sw>` command prints one JSON document unless its section says otherwise.

Run it from the code checkout as `<sw> release [--dir <repo>] <sub>`; it prints one JSON document. Exit 0 = done, 1 = stop (show its `message`), 2 = usage error, 3 = a git or `gh` network call failed or was refused.

Acts only with `release.enabled: true` in `openspec/specwright.yaml`; otherwise do nothing and mention no release.

Read `release.mode`: omitted means `per-change`; `batch` separates preparation and publication from changes. An unknown mode stops the release. In batch mode ignore `release.auto`. Never prepare or publish merely because a change or milestone finished.

```yaml
release:
  enabled: false                      # opt in
  mode: per-change                     # batch = prepare a release explicitly
  version_files:                      # path or glob -> regex; the first is the primary
    VERSION: '^(\d+\.\d+\.\d+)$'
  tag: "v{version}"
  github_release: true                # also create the GitHub release from the tag's message
  auto: false                         # per-change: true = publish without asking when offered
```

Per-change bump and publish refuse `pr.merge_method: rebase`.

`release.version_files` patterns are JavaScript regular expressions, read in Unicode and multiline mode (ADR 0037): `^` and `$` match at each line, also before a CRLF. Python-only syntax (`(?P<name>`, `\A`, `\Z`, `(?i)`) is refused with `bad_version_files`, naming the entry, before anything is read or written. Each pattern has exactly one capture group, the version.

## bump

Per-change mode only. A tracked task in the change's last task group, committed by the orchestrator through `specwright-commit`: `<sw> release bump --to <version>` rewrites every version file and commits nothing. Verify with `<sw> release check`, which reports the target version when all files agree. Batch changes only update their proposal notes; do not run `bump`.

Two changes can bump to the same version. `<sw> release check --main <ref> --branch <branch>` compares the change branch's version with `<ref>` and refuses `version_not_ahead_of_main` if a bump is not greater. On GitButler always pass `--branch`; HEAD is the workspace. A branch that did not bump, or a `<ref>` without a readable version, passes. With `release.enabled: true`, ship and watch check against freshly fetched main from the selected code remote; local finish checks against local main.

## prepare

Batch mode only; run when the maintainer chooses a version. Run batches one at a time. On GitButler, unapply other branches that change the workspace before preparing or shipping.

1. Start in a clean, full checkout at current main, with no assume-unchanged or skip-worktree flags. Resolve the OpenSpec root as `specwright-branch` does. For repo-local planning outside `openspec/`, pass `--prefix <repo-relative OpenSpec path>`. For separate planning pass `--store <store toplevel>` and `--store-prefix <path>` if its OpenSpec directory is not `openspec/`. Refresh the selected store remote's main tracking ref before preparing. `prepare` reads that local snapshot, not the remote, a local advance or a change branch. If needed, name the store's main branch with `--store-main <ref>`.
2. Run `<sw> release prepare --to <version>` with those options. Pass the bound `--login <login>` in fenced mode when supplied; omit it in ambient mode. It commits the version files and `release-notes/v<version>.md` together on `release/v<version>`. It does not push, tag or publish. Report the branch, commit, notes path and `warnings`. If it stops after creating a branch, show that branch and the failure; do not reset or delete it.
   If this version-matched `sw` does not recognize `release prepare`, stop. Never substitute `bump`. Install a batch-capable binary and skills; for a source checkout, use its source installation steps to build and install both from the same tree and keep the checked-in version stamp.
3. Inspect the collected notes. The range starts after the main commit recorded by the previous batch, or after the previous release tag if it has no batch notes. It ends at the captured main. Untagged older versions need no backfill.
4. If `handoff` is null, report the branch and its commit. Leave the merge and any push of main to the maintainer. Otherwise use the returned evidence to open the release PR. Before invoking `release ship`, check out submodules at the revisions in the prepared commit if `pr.validate` is set. Then run:

   ```text
   <sw> release ship --version <version> --commit <commit> --main <main>
     --destination <handoff.destination> --binding <handoff.binding>
   ```

   Add `--login <handoff.run_login>` in fenced mode. Ship checks the version against freshly fetched main, verifies the clean prepared checkout, runs `pr.validate` if set, pushes only the prepared commit to `release/v<version>`, and verifies the PR's head and base. Report the PR URL only on success. On failure, keep the original evidence and login. `branch_pushed: null` means ship could not confirm the push. Retry with the same evidence; if the push landed, ship finds or creates the PR without pushing again. Do not run change **ship** or **watch**, merge, or publish as part of preparation.

## Release notes

Notes come from `## Release Notes` in each archived `proposal.md`, read at the release commit in per-change mode or at preparation in batch mode. Write a summary of at most 600 characters. Follow it with one or more of `### Added`, `### Changed`, `### Fixed` and `### Removed`, each at most once. Use list items (`-`, `*` or `+` and a space) of at most 500 characters; indent continuations. The section ends at the next `##` heading or end of file. Blank lines and HTML comments are ignored. A missing summary or item, an unknown heading, or prose under a list heading invalidates the section.

```markdown
## Release Notes

One or two sentences saying what this release brings.

### Added

- New `--dry-run` flag on publish
```

An item that names no issue or PR (`#<n>` or `<owner>/<repo>#<n>` outside a code span) is listed with the change's PR appended, ` (#<pr>)`; with no PR known it is listed as written. The notes open with the release summary, then list `Added:`, `Changed:`, `Fixed:` and `Removed:` with every change's items in the changes' order (150 items at most, then `…and <n> more items`), and `Changes:` with one line per change that has no valid section.

In per-change mode, use the summary from the change whose archived `tasks.md` has a ticked `<sw> release bump --to <version>` and a valid section. With none or several, use the last valid section. Per-change bump updates that summary for the whole release. In either mode, check after each edit with `<sw> release notes --proposal <proposal.md>`, where `<proposal.md>` is `<P>/changes/<change>/proposal.md` in the planning repo (in the store for a store-backed project). Run from the code checkout so the command uses its installed `sw`. This subcommand reads no Git, network or settings. It returns the summary and item lines on exit 0, section errors with line numbers or `no_release_notes` on exit 1, and a missing file on exit 2.

A change with an invalid or missing section falls back to its Why line under `Changes:`; an oversized batch proposal falls back to the change name. Report `warnings` from batch `prepare` or per-change `status` and `publish`. Batch notes begin with `Changes in <tag>:` rather than a proposal summary.

## publish

Per-change: once the change is on main (callers: `specwright-finish`, `specwright-pr` **watch**, `specwright-roadmap` **close**). Batch: only on the maintainer's explicit request for a version already on main. Do not infer the target from untagged versions.

Read `<sw> pr context --code <code toplevel> --only repos` for the selected `remote`, main, `github_host` and `github_fence`. In fenced mode, pass the caller's bound `--login <login>` if supplied. A direct run uses `github.login` or the active gh account on the selected host; keep the `run_login` returned by the first GitHub proof for later calls. Omit `--login` in ambient mode. The ambient Git transport and `gh` credentials must be usable on that host; configure SSH separately from `gh`. The fence supplies a verified token only for HTTPS.

1. Run `<sw> release prove-main --main <main branch>` in the code checkout. A GitHub target fetches only `refs/heads/<main>` to a private ref and returns `commit`, `main_branch` and `proof`; it leaves the checkout, tracking refs, tags and `FETCH_HEAD` unchanged. It records the successful fetch in that checkout's Git metadata; re-run the proof in another checkout. A non-GitHub target returns the local main commit and no proof. Do not substitute a tracking ref, branch tip, or `FETCH_HEAD` for the returned proof.
2. Per-change only: run `<sw> release untagged --proof <proof>` (non-GitHub: `--main <commit>`) and pass the bound `--login` when applicable. Published means a tag on the selected remote, or a local tag if the remote is absent. A local tag whose push failed is listed. Publish missing versions oldest first and stop at the first failure. `untagged --local` needs neither network nor login and prints `"tags": "local"`. Batch mode skips this step.
3. Run `<sw> release publish --version <version> --proof <proof>` (non-GitHub: `--main <commit>`; pass `--login` when applicable). Pass the proof unchanged for every version; `publish` refuses if the connection changed. A direct GitHub `publish` without a proof fetches its own. Fetch and push URLs must name the same repository; keep the selected remote, host and URL rewrite rules unchanged during publication. Publish annotates and pushes only `refs/tags/<tag>` and creates the GitHub release on the selected host. A re-run resumes after checking the tag.
4. Per-change, store-backed: add `--store <store toplevel>` (optional `--store-main <ref>` and `--store-prefix <P>`) to `status` and `publish`. The planning archive must reach store main before it contributes notes. The default store main comes from `planning_store.remote` and `planning_store.main_branch`. In batch mode, `status` and `publish` read the committed `release-notes/v<version>.md` instead. Publish uses its body without the `specwright-batch-main` comment. Only the code repo is tagged.

The tagger is git's committer identity: the project's commit-identity rules apply. On jj the release fetch may write and remove its isolated Git ref, and publish writes only the annotated release tag; it never moves a branch or bookmark.

Report per version: `release v0.5.0: tag pushed at <sha>, GitHub release created`, or `release v0.5.0: already published`.

When per-change `publish` creates the tag, report each entry in `warnings` next to the release line, for example `release v0.5.0: tag pushed at <sha>, GitHub release created; warning: add-x: line 12: unknown heading 'Security'`. A re-run that finds the tag reports `warnings: []`. Batch publication does not collect notes again or repeat the preparation warnings.

## Stops

Show the error and tag nothing more. None is fixed by moving, deleting or forcing a tag.

| Exit | Error | Do |
|---|---|---|
| 1 | releases disabled | do nothing |
| 1 | `pr.merge_method` rebase, or a rebase-merged release commit | report the commit or settings; the user tags by hand or changes the merge method |
| 1 | version files disagree | the user fixes them by hand; run `check` |
| 1 | version not on main | publish after the release commit reaches main |
| 1 | tag exists at another commit | the user fixes it by hand |
| 1 | a lightweight tag at the release commit | the user replaces it by hand with an annotated tag, or deletes it |
| 1 | `push_url_mismatch`: release fetch and push destinations disagree | use a selected remote whose URLs name the same repository |
| 1 | `release_target_changed`: the remote or binding changed | fetch a fresh proof; do not reuse an old proof |
| 1 | `tag_mismatch`: distinct annotated tag objects at the release commit | delete the local tag by hand (`git tag -d <tag>`); a re-run fetches the selected remote's |
| 1 | a `version_files` entry outside the repository, or a symlink | the user fixes `release.version_files` (list the file a link points to) |
| 1 | `bad_version_files`: a pattern that is not a JavaScript regex in Unicode mode (Python-only syntax), or with no or several capture groups | the user rewrites the entry it names |
| 1 | `bad_version_files` from bump: a version file it would rewrite is not valid UTF-8 | nothing was written; the user fixes the file's encoding, or bumps it by hand |
| 1 | `bad_settings`: a line in `openspec/specwright.yaml` the settings reader would misread (a tab indent, a key given twice, a plain `yes` or `no` for a boolean: write `true` or `false`) | the user fixes the line it names; `notes` is unaffected |
| 1 | an older version is untagged | publish it first (`untagged` lists it) |
| 1 | `version_not_ahead_of_main`: the branch is no longer ahead of main | For `ship`, prepare a new batch above main and leave the old candidate unchanged. For a change branch, remove the bump in batch mode or rerun `bump --to` with a greater version in per-change mode. |
| 1 | `missing_batch_notes`, `invalid_batch_notes` or `tag_notes_mismatch` | report the committed notes path and reason; do not publish or change a tag |
| 3 | network or fence failure | report it; a re-run of publish resumes |
| 3 | `deadline_exceeded` or `response_too_large`: a network command exceeded its deadline or byte bound | report the call; do not retry blindly. After a cut-off write, read only from the original destination. Count a matching tag or existing release as done. For a batch, compare the tag to the object verified before the push, not the current local ref. |
| 3 | `state: unknown` after a cut-off write or an observed destination change | check the tag or release on the original destination by hand before re-running; do not use the new remote as proof |

## Backfill

Per-change only: `publish --version <old>` for an older untagged version, only when the user asks.

## Never

Never move or delete a published tag, use `--force` or `--tags`, push main, tag the store, or publish without `release.enabled`. Only an explicit batch handoff pushes a release branch.
