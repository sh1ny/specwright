# Settings

`openspec/specwright.yaml` (template: [`templates/openspec/specwright.yaml`](../templates/openspec/specwright.yaml)) — read by the skills; OpenSpec ignores it.

```yaml
finish: pr                      # local = merge to main locally, pr = GitHub PR
# main_branch: main             # omit to detect main / master
# remote: origin                # optional code remote; setting it explicitly also pins Git pull
# commit_granularity: task      # task (default) = one commit per task; group = one commit per task group, evidence in Specwright-Task trailers; any other value stops apply
decision_making: autonomous     # autonomous (default; unset means autonomous) = the agent decides and shows a decision summary | important = important decisions are put to you with options | all = every decision is
# vcs: git                      # git (default) | jj = branch reads and writes go through a colocated Jujutsu repo | gitbutler = GitButler (code repo, finish: pr only); never inferred from .jj/ or .git/gitbutler/

github:
  # host: github.com            # hostname only; GitHub Enterprise Server: github.example.com
  # fence: true                 # default verifies a stored gh login; false uses caller credentials
  login: my-bot-account         # pushes, PRs, replies; empty = the active gh account, resolved once per run and fenced
  review_request:
    body: "@tagged-bot review"  # posted once per new PR; empty = none
    login: my-account
    after_fixes: true           # post again after each pushed fix round (reviewers that only run when tagged)

review:
  cross_model: true             # false = design and pre-ship reviews use the specwright-reviewer agent, never another model's CLI
  order: [codex, claude, omp]   # built-in default; skips the current harness
  # models: { omp: "provider/model-id" }  # replace with a model or role; default OMP role: @default
  # thinking: { codex: high }   # example Codex reasoning effort; OMP requires a provider/id model
  timeout: 20m                  # a review still running after this fails
  max_diff_kb: 1024             # pre-ship input bound (code + store diff); over it no review runs
  preship: true                 # false = no pre-ship review and no ship / local-merge gate
  standing_rules: []            # committed code-repo-relative files; FULL change-design review only
  design_max_rounds: 3          # positive integer; owner checkpoint for unresolved FULL design rounds
  max_preship_rounds: 2         # positive integer; ask before another pre-ship fix round
  max_revise_rounds: 2          # positive integer; consecutive roadmap baseline REVISE verdicts
  routes:
    codex: { disable: [], args: [] } # disables are additive; fixed isolation stays
    claude: { tools: [Read, Grep, Glob], args: [] }
    omp: { tools: [read, grep, glob], args: [] } # optional lsp remains read-only

project:                        # point at existing docs instead of duplicating them
  strategy: openspec/strategy.md
  architecture: openspec/architecture.md
  roadmap: openspec/roadmap.md
  adr_dir: docs/adr
  # decision_making: important    # roadmap init / close / pack only: autonomous | important (default; unset means important) | all; the top-level decision_making covers changes only

pr:
  validate: "npm test"          # must pass before every push; empty = none
  max_fix_rounds: 2             # address-review-feedback commits allowed per PR
  after_limit: ask              # at the limit: ask = reply "waiting on owner" and stop, issues = file each new finding as an issue and reply with the link, stop = like ask, without offering more rounds
  # Review caps above do not count PR feedback rounds.
  react: true                   # +1/-1 reaction on every finding answered (right / wrong); default false
  poll_interval: 5m             # how often watch polls GitHub; default 5m
  review_after_archive: false   # true = re-request review on the archive head too; false = reviews of the head before it carry over
  settle: 5m                    # quiet window before a PR that is otherwise ready counts as ready; 1m to 1h, default 5m
  reviewers:                    # keyed by login, without [bot]; replaces github.review_request
    tagged-bot: { role: required, request: "@tagged-bot review" }   # example: a reviewer that runs only when tagged
    my-review-bot: { role: advisory, timeout: 15m }   # any other login; without request, it reviews on its own
  # request_as: my-account      # posts the requests; default review_request.login, else that repo's bound run login
  merge: user                   # user = you merge on GitHub; agent = watch merges a ready PR (finish: pr, a required reviewer)
  merge_method: merge           # agent merge: merge | squash | rebase
  delete_branch: true           # agent mode: delete the merged remote branch, only at the merged head

cheap_tier:
  enabled: false                # true = apply sends every group of a TIER: LIGHT change to specwright-implementer-light (cheaper model); FULL changes, reviews, watch and the orchestrator never change

release:
  enabled: false                # true = opt in
  mode: per-change               # default; batch ignores auto
  version_scheme: numeric       # numeric | semver | calver
  # Per-change bump and publish refuse pr.merge_method: rebase; batch does not.
  auto: false                   # per-change only: finish / watch publish without asking, never after a local merge
  github_release: true          # also create the GitHub release from the tag's message
  tag: "v{version}"
  version_files:                # path or glob -> regex with one capture group; the first is the primary; every file must match once and agree
    VERSION: '^(\d+\.\d+\.\d+)$'
    package.json: '^  "version": "(\d+\.\d+\.\d+)",$'
```

| `release.version_scheme` | Versions | Ordering |
|---|---|---|
| `numeric` (default) | `1.4.0` | Compare the three numbers. |
| `semver` | `1.4.0-rc.2`, `1.4.0+build.8` | Apply SemVer 2.0.0 precedence. Build metadata alone is not a bump. |
| `calver` | `2031.01.0` | Compare year, month (`01`–`12`), then patch. |

Use patterns that capture the entire version, including any SemVer suffix.
For a version-only file, `^(\S+)$` works with all three schemes. Tags and
batch release-note paths keep the exact spelling. This setting does not
change the installed Specwright version.

When the current version is incompatible with a new scheme, use your normal
Git workflow to update the version files, their capture patterns, and the
scheme together on the default branch. Specwright's release commands require
a valid starting version; they do not migrate it.

## Decision settings

**Decisions while planning.** `decision_making` chooses how far you are kept in the loop. With `autonomous` (the default, and what an unset key means) the agent decides and shows a decision summary table at the end of planning without waiting. With `important` it puts the important decisions to you, each with options and a recommended one: those that are costly to reverse, bind future changes, change what users see, or rest on weak evidence. With `all` it puts every decision to you. Questions go through the harness's ask tool, at most 4 at a time. An instruction you give when a change starts overrides the setting for that change and is recorded in the proposal's Decision Making section. A decision you chose is never changed without you.

How much **init**, **close** and **pack** ask you is set by `project.decision_making` (`autonomous`, `important` or `all`; unset means `important`, the usual short interview). It is separate from the top-level `decision_making`, which the roadmap never reads. Tell the agent when a run starts ("decide yourself for this roadmap") to override the mode for that run only; `specwright.yaml` stays unchanged and the run records your words.

## Version control backends

**Jujutsu (`vcs: jj`).** Set `vcs: jj` in `openspec/specwright.yaml` to have the skills read the branch and write commits, branches, merges and deletes through [Jujutsu](https://github.com/jj-vcs/jj) instead of Git. Unset (or `git`) keeps the Git commands unchanged.

- **Setup.** Install jj 0.46 or newer, make the repository a colocated one (`jj git init --colocate`: `.git/` and `.jj/` at the same top level), and set `vcs: jj`. The choice is explicit and per repository; the presence of `.jj/` alone never switches the backend. A Git repository that also holds `.jj/` metadata stays on Git, and the branch gate says so once instead of stopping.
- **What the check stops on.** A missing or older jj, a repository without `.jj/`, and a jj workspace that is not colocated stop the skill before any write, naming the problem. Specwright does not convert a Git repository for you, and it never runs `jj git init` (no conversion; do it yourself and review the result).
- **What changes.** The change branch is a jj bookmark that sits on the parent of the working copy, so Git still sees an ordinary branch (`git log`, `git diff main...HEAD`, PR tooling). A commit takes only the files it names, the working copy keeps your other edits, and nothing is stashed: on a dirty working copy the gate and `specwright-debug` show the changed paths and ask you to commit or set the edits aside, never offering a stash. A local merge keeps the `merge: <change-name>` commit and deletes the bookmark locally; a push publishes only the change bookmark.
- **The one Git write.** The annotated release tag (`specwright-release`) is still created and pushed with Git. Every other write on a jj repository goes through jj, and reads such as `git log` stay as they are.
- **Your own jj skill is optional.** Specwright never installs a jj skill or a jj configuration. If you keep a personal one (for identity, trailers or push rules), it works beside Specwright; the skills do not need it.
- **Stores.** `planning_store.vcs` sets the store's backend on its own and does not inherit `vcs`: a jj code repository can have a Git store and the other way round. Each repository needs its own colocated checkout under the same rules.
- **Network remotes.** Set `remote` for code and `planning_store.remote` for the planning store. Both default independently to `origin`. A named Git remote can select a fork or upstream checkout target; the same repository must be used for PR head and base. Git `fetch-main` fetches the selected branch into `<remote>/<main>`, bypassing custom fetch refspecs for that one refresh. Setting a name explicitly, even `origin`, selects that remote's main for Git pull. Omitting the key preserves the branch upstream for bare pulls.

**GitButler (`vcs: gitbutler`).** Set `vcs: gitbutler` to have the skills write through [GitButler](https://gitbutler.com)'s `but` CLI, so the change branch is applied beside the branches other agents or you have applied, instead of taking over the working tree. It is for the code repository only and needs `finish: pr`.

- **Setup.** Install `but` 0.23 or newer, open the repository with GitButler yourself (the app, or `but status`), and set `vcs: gitbutler` and `finish: pr`. Specwright never sets GitButler up or tears it down: a repo GitButler does not manage yet stops with `not_managed`, and a GitButler target other than your main branch stops with `target_mismatch`, before any write.
- **Only code repo, only PR.** `planning_store.vcs: gitbutler` stops with `unsupported_vcs` (a store accepts `git` or `jj`), and `vcs: gitbutler` without `finish: pr` (an absent `finish` counts as `local`) stops with `unsupported_combination`.
- **Git backend in a GitButler repo.** With `vcs` unset or `git`, a repo that GitButler manages stops with `gitbutler_workspace`, whatever HEAD is: set `vcs: gitbutler`, or take the repo out of GitButler first. The Git backend never writes in a GitButler workspace.
- **Commits and hooks.** Each commit names its paths and goes in with `but commit -b <branch>`, which runs no `pre-commit` or `commit-msg` hook; Specwright writes its trailers into the message itself, and `pr.validate` still runs before each push. A path another applied branch owns stops the commit with `path_owned_elsewhere`; edits you did not name stay uncommitted, and a file that two agents edit unassigned is committed whole.
- **GitButler's skill is offered, never installed silently.** Specwright ships no GitButler skill; GitButler's own is the tool guidance. With `vcs: gitbutler` the install prompt offers `but skill install --path <skills dir>/gitbutler` for each skills directory you chose and runs it only on your yes (a no changes nothing, and no directory you did not choose is touched). This is about GitButler's skill only: Specwright's own skills and agents go where you chose in Step 2, in the repo or at user level (see [Where the skills live](install.md#where-the-skills-live)). The branch gate runs `but skill check` and adds a note, never a stop, when the skill is missing or out of date in the project.
- **What the skills do differently.** Commits, pushes and the PR are for the change branch alone, and cleanup pulls only when no other branch is applied (`pull_skipped` otherwise), so a merge that main already holds is read on the fetched main. `specwright-debug` never stashes on GitButler: it shows the changed paths and asks you to set your edits aside. A deferred archive's undo steps move the archive back, rewrites the main specs from `git cat-file --filters` and commits exactly those paths with `but commit -b <branch>`, with no Git write.
- **Limits.** With `core.autocrlf=true` (the Git for Windows default), GitButler checkouts can conflict on line endings: `but branch delete` has been seen failing, and `but pull` is untested.

## Reviewers

Reviewers: `role` is `required` (default) or `advisory`, `timeout` defaults to 20m. Watch waits until every reviewer has reported on the head or timed out before a fix round, so one round covers all their findings. Ready needs every required reviewer to have reported; an advisory one stops blocking once it has reported or timed out. Once a PR meets every other ready condition, watch waits `pr.settle` (default 5m) with nothing new before it reports it ready.

Specwright names no review bot in `sw`. A reviewer counts as reported on the head by a review it submitted on the head commit, else by anything it posts after the push. Check runs never count on their own, because CI and a review action can share an app. For a bot whose finished review needs a more exact signal, add `report:` to its entry; with any of `sha_pattern`, `check` or `marker` set, only those (and a review on the head commit) count for that bot:

- `sha_pattern`: a JavaScript regular expression in Unicode mode (ADR 0030), case-sensitive, whose first group is the reviewed commit, 7 to 40 hex digits; it counts when that commit is the head.
- `check`: the exact name of the check run the bot completes; only a check run from the bot's own GitHub App (its slug is the login) counts, never a commit status or another app's check. That check stops holding up an advisory bot's PR once the bot has reported or timed out; every other pending check counts as CI.
- `marker`: literal text in a comment the bot edits in place; it counts when that comment was last edited after the push.
- `ignore`: a regular expression; comments and review bodies it matches never count, for bots that post an in-progress note first.

Write patterns in single quotes so backslashes stay as written. Three common shapes to copy, with placeholder logins:

```yaml
pr:
  reviewers:
    sha-bot:                    # posts "Commit checked: <sha>" when done
      role: required
      report:
        sha_pattern: 'Commit checked: ([0-9a-f]{7,40})'
    check-bot:                  # finishes a check run named after itself
      role: advisory
      timeout: 15m
      report:
        check: 'Bot Code Review'
    marker-bot:                 # edits one walkthrough comment, first with an in-progress note
      role: advisory
      report:
        marker: '<!-- bot-walkthrough -->'
        ignore: 'Reviewing this PR|Code review in progress'
```

`report` is part of the merge policy (ADR 0020, 0022): a PR that changes it needs your yes before an agent merge, and a merge counts only reports judged under the default branch's rules. Each snapshot shows every reviewer's `by` (the rule that matched) and `evidence`, so watch can keep waiting for a bot whose only output reads as an announcement, until its timeout.

**Upgrading from 0.14.** `pr-snapshot.sh --reviewer login:role:seconds` is gone: the snapshot reads `--reviewer-config <file>`, which `sw pr context` and `policy` write from your settings. Bots that relied on the built-in rules of earlier versions get the generic rule above unless you add a `report:` block like those shown.

**Upgrading to 0.36.0.** Settings are now read by one YAML parser. After updating, find `yes` and `no` boolean values in `openspec/specwright.yaml` and rewrite them as `true` and `false`; a settings read stops naming the line until you do. A section of the wrong shape (a list or a plain value where a mapping goes) now stops the read too.

**Upgrading to 0.38.0.** The shipped bash scripts and `bounded.py` are gone: skills call `sw` directly, and neither bash nor Python is needed. Anything you scripted by hand that runs `vcs.sh` (or another retired script) must call `sw <command>` instead, such as `sw vcs`, `sw as` or `sw pr`. The undo-archive plan from `sw finish undo-archive-plan` lists `steps` and `after_rerun_steps` to run in order, in place of the bash `script` field. User-level skills of 0.38.0 stop in a project still on an older version and ask you to update that project first.

## Agent merge

**Agent merge (0.4.0).** With `pr.merge: agent` and `finish: pr`, **watch** finishes the job you used to do by hand: once the PR is ready it archives the change without asking, waits for the archive head, merges the PR through GitHub's REST merge at the head it reported ready (a push in between makes GitHub refuse), reads the PR back, then cleans up: main pulled, the local branch deleted under the usual check, the remote branch deleted with `pr.delete_branch` while it is still at the merged head and no open PR is based on it, and the roadmap **next** or **close** offered (ADR 0009). It needs at least one `required` reviewer, else it reports ready and merges nothing. A refusal (branch protection, a merge queue, a disallowed method) stops with GitHub's message; Specwright never uses admin rights, auto-merge, a merge queue, another method or a review dismissal. GitHub records the run login as the merger. The default, `user`, keeps the earlier behaviour.

The default branch decides the merge policy ([ADR 0020](adr/0020-agent-merge-takes-its-policy-from-the-default-branch.md)). Watch takes the quiet window from the default branch's `pr.settle`. Before archiving and before each merge request it compares `pr.merge`, `pr.merge_method`, `pr.delete_branch`, `pr.settle` and the reviewer sets (`pr.reviewers`, `planning_store.reviewers`) on GitHub's default branch and the ready head, not the checkout. Watch archives and merges without asking only when the default branch allows agent merge, the policy matches and its required reviewers have reported. If the policies differ, watch lists the differences. It asks for approval at that head only if the head allows agent merge and its own required reviewers have reported. Otherwise it reports ready without merging. When the policy cannot be read, watch merges nothing.

## Releases

**Releases.** Set `release.enabled: true` to opt in. Set `release.mode` to choose when to bump and publish:

| `release.mode` | Change PR | Release |
|---|---|---|
| `per-change` (default) | Add release notes and bump in the last task group with `sw release bump --to <version>`. | Finish, watch and roadmap close can offer publication. `release.auto` lets finish and watch publish without asking after a PR merge, not after a local merge. |
| `batch` | Add release notes to the proposal. Do not bump or offer a release. | Preview and edit the notes if needed, then prepare and land one release branch before publishing the named version. A rerun accepts an existing GitHub release only if it is published with the exact approved notes. `release.auto` has no effect. |

**Switch to batch releases.** In `openspec/specwright.yaml`, keep `release.enabled: true` and set `release.mode: batch`. Remove any per-change version bumps from in-flight changes before shipping them, even if `sw release check` passes. That check can reject a bump that is not ahead of main; a pass does not make the bump part of the batch workflow. See the [release skill's checks](../skills/specwright-release/references/bump.md).

1. From a clean checkout at current main, run `sw release prepare --to <version>`. Choose an unused version higher than both the version already on main and the highest published version on main. Do not reuse a version left unpublished by the per-change workflow. Its commit has no batch notes.
   To edit the generated notes, add `--preview` first. Save the decoded `draft` field as a UTF-8 Markdown file outside the checkout, not the whole JSON response. Edit the body and keep the first comment and final newline. Run prepare again with the same version and options, replacing `--preview` with `--notes-file <path>`. If main has moved, preview again and reapply the edits. Only the second command prepares a commit and can return a ship handoff.
2. Review the version files and `release-notes/v<version>.md` on `release/v<version>`. Preparation stays local. If it returns a PR handoff, pass its commit, main branch, destination, binding and fenced login to `sw release ship` as shown in the [release skill](../skills/specwright-release/references/prepare.md). Ship opens or finds the PR; it does not merge. Merge the reviewed PR, or merge the branch locally and push main yourself when there is no PR handoff.
3. After the reviewed version and notes reach main, run `sw release publish --version <version>`. Finish publishing one batch before preparing the next. If you cannot establish that order, stop before first publication. A local tag left by a failed push does not count. If the first tag push outcome is unknown, stop: do not retry until you establish whether the intended remote received the tag. If it did not, retry under the first-publication rules. If the tag reached the remote but GitHub release creation failed, check by hand that the intended remote has the tag with the reviewed notes. Before retrying that same version, check that the effective fetch and all push URLs still point to the destination you confirmed. If they differ or you cannot confirm the destination or notes, stop.

For a separate planning store, [refresh its main tracking ref](../skills/specwright-release/references/prepare.md) before `sw release prepare --to <version> --store <store checkout>`. Add `--store-prefix <path>` if its planning files live outside `openspec/`. A change needs both an in-range code merge and its archive on the selected store main at preparation. A store archive that arrives late does not qualify for the next batch on its own.

A batch collects archives through the main commit used to prepare it. To find the previous release, `prepare` picks the highest `major.minor.patch` version in main's first-parent version history that has a matching release tag on the selected remote. If there is no remote, it checks local tags instead. The selected tag must point to the first commit in that history with that version. Start after the main commit recorded in that version's batch notes, or after the version commit if there are no batch notes. Preparation stops if the tag points elsewhere or the batch notes name a commit outside the version commit's first-parent history. If no version has a matching tag, use the whole first-parent history through the captured main. Untagged versions do not set a boundary and need no tags.

Publish pushes only the annotated tag for the commit that brought the version to main. Only the code repository is tagged. Specwright never moves, deletes or force-pushes tags. In per-change mode, `bump` and `publish` refuse `pr.merge_method: rebase`. Per-change publication also requires a release commit with at least two parents or a subject ending in `(#<n>)`, where `<n>` is one or more digits. The subject check does not prove a squash merge. Batch publication does not apply either restriction.

GitHub publication fetches the selected remote's main into a private ref. `sw release prove-main --main <branch>` returns a proof to pass unchanged to `sw release publish --version <version> --proof <proof>`; direct GitHub publication can obtain its own proof. The proof binds the fetched commit to the configured host and remote. After URL rewrites, fetch and all pushes must still reach the same GitHub repository. Publication reports the remote tag separately from the optional GitHub release.
- **BREAKING (0.35.0):** `release.version_files` patterns are JavaScript regexes in Unicode and multiline mode (ADR 0037), so rewrite any pattern with Python-only syntax (`(?P<name>`, `\A`, `\Z`, `(?i)`); such a pattern stops with `bad_version_files`. A line in `openspec/specwright.yaml` that the settings reader would misread (a tab indent, a key given twice) stops release with `bad_settings`, naming the line. Bump refuses a version file that is not valid UTF-8, before writing any file.

## GitHub connection

**GitHub connection.** `github.host` defaults to `github.com`; set it to a hostname such as `github.example.com` for GitHub Enterprise Server. The default `github.fence: true` verifies a stored account on that host and confines the Git credential to HTTPS. Run `gh auth login --hostname github.example.com` for an Enterprise Server account. With `github.login` empty, the first GitHub action fixes the active account for the run; a later account switch does not redirect that run. Remove userinfo from on-host URLs and rewrites: the fence supplies the credential.

For SSH or token-only automation, set `github.fence: false` and leave `github.login`, `planning_store.login`, `github.review_request.login` and `pr.request_as` empty. Git uses its own credential helper or SSH key. For `gh`, use `GH_TOKEN` (or `GITHUB_TOKEN`) on `github.com`, `*.ghe.com`, and `github.localhost`, or `GH_ENTERPRISE_TOKEN` (or `GITHUB_ENTERPRISE_TOKEN`) on GitHub Enterprise Server. Set `GH_HOST` in the caller's environment to the approved hostname, such as `github.example.com`, before running Specwright. If it is unset or empty, tokens are approved only for `github.com`. A token for the selected host's family is refused if the hosts do not match. Supply secrets through the environment, not URLs or settings. Ambient mode uses your own credentials without identity isolation; use a trusted checkout and a single intended identity. A fence refusal never switches to this mode.

`sw pr snapshot` accepts at most one PR number or URL. If you omit it, the current branch name (even `123`) matches only PRs whose head is in the selected repository. The newest open match wins; if there are no open matches, the newest closed or merged match wins. To read a PR from a fork, pass its number or URL explicitly.

## OpenSpec config

`openspec/config.yaml` (template: [`templates/openspec/config.yaml`](../templates/openspec/config.yaml)) carries the `context:` lines that make the git skills fire at the right phase.
