# Contributing to Specwright

Specwright is built with Specwright: changes to it go through the same branch → artifacts → apply → PR → archive flow it gives other projects.

## If you're new here

Most of this file is for working on Specwright with Specwright. You don't need all of it to help:

- **Report a bug or suggest an idea.** Open an [issue](https://github.com/sh1ny/specwright/issues/new/choose). For "the agent did the wrong thing", the most useful facts are the Specwright and OpenSpec versions, the agent harness and model, and which skill was running. The form asks for them; only the first box is required.
- **Fix a doc or a typo**: send a pull request straight away.
- **Change a skill, the schema or `sw`**: open an issue first. Skill text is read by agents on several harnesses, so small wording changes can have large effects, and we'll want to agree on the change and how to test it.
- **Found a security problem?** Report it privately through the repository's Security tab (Report a vulnerability), not in an issue.

Pull requests use a short template: a **Summary**, what it's **Linked** to, and how you **tested** it. Everything else is optional. An automated reviewer may comment; a person makes every decision.

By contributing, you agree that your contribution is licensed under the project's [MIT licence](LICENSE).

## Setup

1. Install the OpenSpec CLI at the version in the README badge (`npm i -g @fission-ai/openspec@1.16.0`, which needs Node.js 22.12 or later), plus `git` and `gh` 2.48 or later. Running the evals also needs Python 3.8 or later; the skills and `sw` need neither Python nor bash.
2. Clone the repository and run `openspec init` in it.
3. Run the [install prompt](docs/install.md) from the install guide in the clone. It installs Specwright into the repo's own `openspec/` and asks for this repo's settings; `finish: pr` fits here.
4. Start a new agent session: installed skills and agent definitions load only in a session started after the install.

## Bootstrap a checkout from its own tree

The install prompt installs tags and `main`, and a `main` install builds `sw` with `mise run install-sw`. Every skill step runs `sw`, so a checkout that dogfoods Specwright (this repository's own install, or a clone of it) stops its steps with `sw_mismatch` or a missing-binary message until it holds the `sw` of its installed version. To install from the checkout's own tree, run these steps from its root, in this order:

1. Run `mise run install-sw`. It builds `cli/`, checks the build, and places it at `<home>/.specwright/bin/<VERSION>/sw[.exe]`, with `cli/THIRD_PARTY_NOTICES.txt` beside it; it prints the binary path, called `<sw>` below. It also checks that the build's workflow interface is the one `skills/specwright-pr/SKILL.md` requires (its `interface` line), and stops before anything is placed when they differ. Add `-- --expect-update-interface 3` to check that the build's `sw update interface` is the one the install prompt drives; a different number stops before anything is placed.
2. Run `<sw> update plan --code . --skills <dir> --agents <kind>=<dir> --download . --ref <branch>`. Repeat `--skills <dir>` and `--agents <kind>=<dir>` for each target (`plan` refuses with `no_targets` without one); this repository uses `--skills .claude/skills --agents claude=.claude/agents`. `--download .` makes the checkout the download tree, and `--ref` is free text recorded as the installed ref (the checkout's branch).
3. Run the same command with `stage`, then with `swap`. They copy the skills, agents and schema.
4. Run the install prompt's Step 7 checks: `openspec schema validate specwright`, and the installed skills and agents match the tree.
5. Only when they pass, copy `VERSION` to `openspec/.specwright/VERSION` (the stamp). `finish` refuses with `not_stamped` until it reads the new version.
6. Run the same `<sw> update` command with `finish`.
7. Run `<sw> version --json` with a 10-second timeout. It reports the checkout's `VERSION` and the interface `skills/specwright-pr/SKILL.md` requires when the placed binary matches.

The build workflow packages the same LF notice bytes and SHA-256 sidecar for every target from version 0.30.0. Release attachment reads back the notice and five binaries before uploading `SHA256SUMS` last. Old tags keep the five-binary format. When changing runtime dependencies or the embedded SDK, review their licences and update `cli/THIRD_PARTY_NOTICES.txt` (ADR 0032); an integrity hash does not check attribution completeness.

## Source vs. installed copies

| Edit this | Installed copy (git-ignored) |
|---|---|
| `skills/specwright-*/` | `.claude/skills/`, `.agents/skills/` |
| `agents/claude/`, `agents/omp/`, `agents/codex/`, `agents/agy/` | `.claude/agents/`, `.omp/agents/`, `.codex/agents/`, `.agents/agents/` |
| `schemas/specwright/` | `openspec/schemas/specwright/` |
| `templates/openspec/` | `openspec/config.yaml`, `openspec/specwright.yaml` (merged by dotted path; commented-out template keys are optional) |
| `VERSION` | `openspec/.specwright/VERSION` |

Never edit the installed copies; your changes would be lost on the next install. `templates/openspec/` is what ships to users, while `openspec/` holds this repo's own settings, specs and changes, so keep project-specific values out of `templates/`.

Your agent follows the installed copies, not the source. A change that edits a skill is still guided by the old version until you re-run the install prompt.

## Making a change

- Start every change through OpenSpec (`/opsx:propose`, `/opsx:new` or `/opsx:ff`); `specwright-branch` creates the `<prefix>/<change-name>` branch.
- Apply with `/opsx:apply`; `specwright-commit` makes one commit per task, or one per task group with `commit_granularity: group` in `openspec/specwright.yaml`. Open the PR, address review feedback and archive with `specwright-pr` and `specwright-finish`.
- Small mechanical fixes (typos, links, renames) may go straight to `main` with the maintainer's agreement.

## Conventions

- **Commits:** `<type>(<scope>): <summary>`, at most 72 characters, where `<scope>` is the change name or the skill touched (`fix(specwright-pr): ...`). Stage files by name, never `git add -A`.
- **Skills and schema text are instructions for agents.** Keep them terse and imperative: every step checkable, every stop condition explicit, no explanatory padding. Say what to do when a check fails, not just what to check.
- **README follows behaviour.** A change to a skill's triggers, settings, modes or messages updates the matching table or section of the README or its guide pages under `docs/` in the same change.
- **Implementer twins:** The full and light implementers in each `agents/<harness>/` share their instructions and tools. Only name, description and model settings differ. Codex roles are TOML; the other roles are Markdown. Copy instruction or tool edits to the light twin in the same change; `TestCheapTier` in `evals/git-workflow/test_instructions.py` checks the pair.
- **Settings:** a new `specwright.yaml` key goes into `templates/openspec/specwright.yaml` with a comment and a safe default, and into the settings example in `docs/settings.md`.

## Testing

- Which suites to run: during a change, rely on CI. The workflow `.github/workflows/evals.yml` runs every suite on Linux, Windows and macOS for each pull request, one job per suite. Do not run a whole suite locally. Run only the test module you are writing, red then green: `python -m unittest evals/<suite>/test_<x>.py`. At a milestone close, rely on a green `gh workflow run evals.yml --ref main` run on the closing head of `main`.
- Dart tests (`cli/`): locally run only the test file you are writing, through the SDK `mise.toml` pins: `mise exec -- dart test <file>` from `cli/`. CI runs the Dart tests on the three OSes and builds `sw` for five targets (linux-x64, linux-arm64, windows-x64, macos-arm64, macos-x64) on native runners through `.github/workflows/sw-build.yml`, which `cli.yml` (pull requests) and `release.yml` (published releases) call.
- OMP policy tests execute the actual emitted module with Node 22 (development-only tooling, installed by CI). Production `sw review` does not launch Node; the fixed module runs inside OMP. Reviewer-route Python modules need a built `sw`: set `SPECWRIGHT_SW` to its absolute path and `SPECWRIGHT_REQUIRE_SW=1` to fail rather than skip when it is absent.
- Adding an `sw` target: add its row to the matrix in `.github/workflows/sw-build.yml`, its asset name to `BINARIES` in `cli/tool/attach_release.py`, and its host mapping to the host list in `cli/lib/src/update/sw_install.dart`. The asset names and the `SHA256SUMS` format are a contract every install reads, so a new target is a workflow change (minor version).
- The suite map: [`evals/suites.json`](evals/suites.json) maps each tracked path to the suites that cover it. When you add a tracked file, add a rule or a `no_eval` entry to it, then run `python -m unittest evals/runner/test_suite_map.py`; the test fails on an uncovered file. `python evals/run.py --list-suites` prints the suites as JSON.
- Runner: `evals/run.py` runs the suites in parallel, one process per test file, and CI uses it. A test file whose tests assert deadlines of a few seconds goes in `SERIAL` in `evals/run.py`, with the reason as a comment.
- Git-skill changes: run the [`evals/git-workflow`](evals/git-workflow/) cases (see [Evals](docs/evals.md)) and add a case when the change adds a stop condition or branch-state rule.
- Stress tier: when a change rewords the instructions a stress-marked eval exercises (`"stress"` in `evals.json`), re-run those evals through skill-creator with the executor on the default model (`base`) and on Haiku (`haiku`), grade them, and run `python evals/git-workflow/tiers.py <iteration-dir> --base base --cheap haiku`. Fix each wording gap a difference shows and re-run; record the run and any difference that is a model limit, with its evidence, in a dated section of `evals/git-workflow/stress.md`. It is a wording diagnostic, not a shipped configuration and not a CI gate. `evals/git-workflow/test_tiers.py` checks the marks and the comparison.
- Schema or template changes: `openspec schema validate specwright` after re-installing.
- Reviewer routes (`sw review`): CI runs the `review-routes` suite; locally run only the module you are writing. It uses fake CLIs from `evals/fakes/` and hides any real `codex`, `claude`, `omp` or `agy` on `PATH`. A change to a route's command line needs a new trial against the real CLIs, recorded in `evals/review-routes/trial.md`.
- Release commands (`sw release`): CI runs the `release` suite; locally run only the module you are writing.
- Finish (`sw finish`, the deferred-archive undo plan): CI runs the `finish` suite; locally run only the module you are writing. Each test builds a temp git repo, runs the printed `steps` and `after_rerun_steps` one by one in their `cwd`, and asserts on the tree, index and refs.
- Update (`sw update`, the install prompt's Step 4): CI runs the `update` suite; locally run only the module you are writing. It works on scratch repos and interrupts every file operation through `SPECWRIGHT_UPDATE_KILL_AT`. `evals/update/test_bootstrap.py` runs the README's per-OS bootstrap commands against a real release, in CI only.
- PR commands (`sw pr`, `sw as`): exercise the changed path against a real PR. CI runs the `pr-pair` suite; locally run only the module you are writing. The native pass-write test exercises `sw pr pass write`.

## Releases

- Changes write `## Release Notes` in their proposals and leave version files alone. Keep `release.enabled: true` and set `release.mode: batch`. When switching from per-change mode, remove outstanding bumps from change branches. If main already carries an unpublished version, leave it untagged. Choose an unused target higher than both main's current version and the highest published version on main.
- Run `<sw> release prepare --to <version>` from current main. Review the version files and `release-notes/v<version>.md` on `release/v<version>`. Use `<sw> release ship` with the preparation handoff to open or find the release PR; it does not merge. A maintainer merges the PR, or lands the branch manually when there is no PR handoff. Run `<sw> release publish --version <version>` after the version and notes reach main. Finish publishing before preparing the next batch. See [the release skill](skills/specwright-release/references/prepare.md) for the arguments and retry rules.
- To edit batch notes before shipping, use `sw release prepare --to <version> --preview`. Save its decoded `draft` field as UTF-8 outside the checkout. Edit the body, leaving the first comment and final newline intact. Prepare with the same version and options, replacing `--preview` with `--notes-file <path>`. If main changes, regenerate the draft and reapply your edits. Ship only with the handoff from the command that committed the final notes.
- For a new manual run of the `release` workflow, set `tag` to the release tag and `expected_commit` to the full `release_commit` SHA from `sw release publish`. Use that approved SHA, not a fresh lookup of the tag: the workflow compares the two before building.
- If the published `sw` does not have `release prepare`, [bootstrap the checkout from its own tree](#bootstrap-a-checkout-from-its-own-tree) before preparing the batch. Install the binary and skills from the same tree without changing the version stamp.
- Before 1.0: bump the minor version (0.x.0) for a new feature, configuration key or workflow change, and the patch version (0.x.y) for a fix. 1.0 is the maintainer's call.
- An install-prompt change does not require a separate release. The prompt on main must work with the latest published release and be safe to rerun over existing installs. If a prompt needs new release behavior, keep it backward compatible or publish a supporting release before merging it.
- An OpenSpec upgrade updates `OPENSPEC_VERSION`, the badge, the pinned version above, the versioned install commands in the install guide `docs/install.md` (prerequisites and install Step 1), the "forked from `spec-driven` (<version>)" note in `docs/reference.md` and every other line of the README and its guide pages that spells out the pinned version (the OpenSpec version note, Step 1's comparison, Step 3's example with its edge-case versions, and the Stores note in `docs/stores.md`), the Node.js version the npm package needs next to each install command, and the expected versions in the two OpenSpec-pin evals (`grade.py`, `test_grade.py`, `evals.json` in `evals/git-workflow/`; the fake `openspec` in `fixtures.py` must report a version other than the pin) in the same change. `TestOpenSpecPin` in `evals/git-workflow/test_instructions.py` fails while any of them disagrees with `OPENSPEC_VERSION`.

## Reviews

PRs are reviewed by the bots listed under `pr.reviewers` in `openspec/specwright.yaml`; `specwright-pr` **watch** waits for them and answers every finding. Reviewers that only run when tagged (Codex) need their request posted again after every pushed round.

Before the first PR, `specwright-commit` runs pre-ship review on the finished change. The [project settings](openspec/specwright.yaml) list the reviewer routes in `review.order`; selection skips the current harness. Watch does not request new reviews for an archive-only commit when `pr.review_after_archive: false`.
