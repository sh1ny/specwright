# Proposal

## Why

`README.md` is 1,092 lines. Its install section runs 572 lines (`README.md:54-625`), most of it the install and update prompt (`README.md:64-608`). The introduction and phase overview come first, but a new reader who wants the first steps (`README.md:626`) has to scroll past the whole install section, and the settings reference and behavior tables follow them. This change gives the README one job, the introduction, and moves the reference material to pages under `docs/`.

The move cannot be a pure docs edit. About 40 test assertions read the prompt, the settings example and other sections from `README.md`, and seven main specs say "the README" where they mean the prompt, its prerequisites or the settings block. Those tests and spec lines have to follow the text to its new page.

The change serves no roadmap milestone and advances no exit criterion.

## What Changes

- `README.md` keeps the banner image with its alt text, the badges, what Specwright is, how the phases fit together, a short install section with the install-location warning, a short quickstart, a list of links to the docs pages, Contributing and Credits. Every emoji goes.
- New pages under `docs/`, each without emoji:
  - `docs/install.md`: prerequisites, the OpenSpec version and release notes, the install and update prompt (unchanged), where the skills live, manual installation.
  - `docs/workflow.md`: the phase table, the first steps after install in full, design triage, review verdicts, standing review rules and the design checkpoint, branch prefixes and commit messages, PR modes, tasks only the user can tick.
  - `docs/settings.md`: the full settings example, the decision settings, version-control backends, reviewers, agent merge, releases, the GitHub connection and the upgrade notes.
  - `docs/reference.md`: the schema, skills, reviewer route controls, custom reviewers, agents and `sw` commands.
  - `docs/packs.md`, `docs/stores.md`, `docs/evals.md`, `docs/uninstall.md`: the matching README sections.
- The prompt's pointer to `blob/<tag>/README.md` stays: it applies only to releases before 0.37.0, which carry the prompt in their README. `docs/install.md` says that releases published before this change carry the prompt in their own `README.md`.
- Tests that read the README read the page that now holds the text. Their assertions do not change; only the file they read and the file name they report change. Three exceptions: the decision-making test requires the `decision_making` line of the settings example to be an uncommented top-level key, new tests check that the prompt is the install guide's first text block and that a docs page runs no retired script, and the stale-tag install eval expects the prompt's real minimum release 0.37.0 instead of 0.6.0 in its expected output, assertion, grader and grader tests (wrong before this change). The skill-creator install evals point at `docs/install.md`. `evals/suites.json` maps the new pages to the suites that read them.
- `CONTRIBUTING.md` and `openspec/architecture.md` links and wording follow the new pages.
- Seven main specs say where the text now lives (see Modified Capabilities).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `install-update`: the pin check and the public install commands name the install guide (`docs/install.md`) instead of the README for the prerequisites and Step 1; the OpenSpec badge stays in the README. A new requirement makes the prompt the guide's first text block.
- `pr-script-runtime`: the prerequisites requirement names the install guide.
- `decision-making`: the setting is described in the settings guide (`docs/settings.md`).
- `agent-delegation`: the old-session guidance is in the evals guide (`docs/evals.md`).
- `eval-runner`: the rule against whole local suite runs covers the pages under `docs/` as well as the README.
- `native-cli`: "Skills run sw directly" no longer names the README; a new requirement states the rule the README, `CONTRIBUTING.md` and the docs pages are tested against (no retired script after `bash` or `sh`, no bare `vcs` or `gate` command).
- `pr-evidence`: the `report:` examples that must pass the strict reader are in the settings guide (`docs/settings.md`).

## Impact

- Docs: `README.md`, `CONTRIBUTING.md`, new `docs/*.md` pages, `openspec/architecture.md`.
- Tests: `evals/git-workflow` (`test_instructions.py`, `test_decision_making.py`, `test_roadmap_autonomy.py`, `test_install_prompt_242.py`, `test_install_sw_warning.py`, `test_skill_sw_calls.py`, `fixtures.py`, `evals.json`), `evals/update/test_bootstrap.py`, `evals/pr-pair/test_pr_pair.py`, `evals/release/test_skill_text.py`, `evals/runner/test_agent_instructions.py`, `cli/test/finish/undo_plan_test.dart`, `evals/suites.json`.
- No skill, schema, template, `sw` code or version file changes. Installed projects see no behavior change. External links to README anchors such as `#-install--update` stop resolving; the README links to every new page.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Move the install prompt out of the README and follow it with tests and specs

- **Choice:** Full split: the prompt goes to `docs/install.md`, the other detail to docs pages, the README shrinks to about 100 lines; tests and spec lines follow the text.
- **Rejected:** Keep every section that tests or specs read in the README and move only the rest (the README would stay near 750 lines); retarget the tests but leave the spec wording stale.
- **Reversal cost:** medium
- **Important:** yes, binds future changes: the install guide path becomes a spec contract.
- **Chosen by:** user (the owner chose this option through the coordinator)

### S2: Page layout under `docs/`

- **Choice:** One page per topic: install, workflow, settings, reference, packs, stores, evals, uninstall. `packs/README.md` stays the pack authoring guide, and `docs/packs.md` links to it.
- **Rejected:** Merging the user-facing packs section into `packs/README.md` (it is for pack authors, and a pack-check test reads its lines); one large `docs/guide.md` (as hard to scan as the old README).
- **Reversal cost:** medium
- **Important:** no; but the install, settings and evals guides are named in specs, so renaming one changes a spec contract as well as files and links.
- **Chosen by:** agent

### S3: No behavior or version change

- **Choice:** Only text moves. Skills, schema, templates and `sw` are untouched, and no version file is bumped.
- **Rejected:** Bumping the version for a docs move.
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** user (the brief says no version bump)

## Release Notes

The README is now a short introduction. The install and update prompt, the settings reference and the workflow details moved to pages under `docs/`, linked from the README.

### Changed

- The install and update prompt now lives in `docs/install.md`; settings, workflow, reference, packs, stores, evals and uninstall have their own pages under `docs/`. Releases published before this change carry the prompt in their own `README.md`. Links to the old README sections, such as `README.md#-install--update`, no longer resolve: use the pages under `docs/`. (#328)
