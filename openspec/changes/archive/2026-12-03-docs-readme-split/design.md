# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components (new component, or 3+ with directed relationships) | no | Only Markdown pages and the tests that read them change; no new program component. |
| T2 State (persistent state, caches, 3+ state machine) | no | No stored state changes. |
| T3 Concurrency (background work, workers/isolates, async, retries) | no | None. |
| T4 Boundaries (data format, migration, shared interface, IPC, external) | yes | The install prompt's location is a public interface: users copy it, Step 3 points older tags at their README (`README.md:166-171`), the skill-creator evals name the file (`evals/git-workflow/evals.json:619`), and seven specs name the README. |
| T5 Volume (grows without a fixed bound) | no | None. |
| T6 Risk (security, money, data loss, unrecoverable user data) | no | None. |

TIER: FULL

## Context

- The README is 1,092 lines; the install section runs from `README.md:54` to `README.md:625`, and the prompt is the ```` ```text ```` block at `README.md:64-608`.
- Tests read prompt text from `README.md`: the step parser at `evals/git-workflow/test_instructions.py:67-70` with `README = ROOT / "README.md"` at `evals/git-workflow/test_instructions.py:20`; `evals/update/test_bootstrap.py:33` and its `prompt()` at `evals/update/test_bootstrap.py:47-51`, which takes the first ```` ```text ```` block; `evals/git-workflow/test_install_prompt_242.py:12`; `evals/git-workflow/test_install_sw_warning.py:14`; `cli/test/finish/undo_plan_test.dart:705-709`.
- Other README sections are read by: `evals/git-workflow/test_decision_making.py:324-333` (settings block and its unset rule), `evals/git-workflow/test_roadmap_autonomy.py:346-356` (`project:` block and `project.decision_making`), `evals/pr-pair/test_pr_pair.py:661-666` (`report:` YAML examples), `evals/release/test_skill_text.py:79-83` (the 0.35.0 note), `evals/git-workflow/test_instructions.py:181-184` (Evals section), `:1864-1869` (staging directories, Stores, `evals/update`), `:1965-1977` (Review verdicts), `:2383-2390` (commit table), `:2459-2474` (Where the skills live), `:2629-2638` (Packs), `:1296-1323` (pin drift with file and line), `evals/git-workflow/test_skill_sw_calls.py:23` (`DOCS`), `evals/runner/test_agent_instructions.py:29` (`LOCAL_RUN_FILES`).
- Two install-eval fixtures copy the README to `workflow-readme.md` (`evals/git-workflow/fixtures.py:1669`, `evals/git-workflow/fixtures.py:1726`); their prompts use it for the install prompt and the uninstall steps (`evals/git-workflow/evals.json:1585`, `evals/git-workflow/evals.json:1597`).
- This repository releases in batch mode (`openspec/specwright.yaml:127-133`): `sw release prepare` writes every configured version file (ADR 0047), including the README's version badge through `README.md: 'badge/version-(\d+\.\d+\.\d+)-blue'` (`openspec/specwright.yaml:133`). The badge line stays in the README exactly once.
- `openspec/specs/pr-evidence/spec.md:226-227` requires every `report:` example in the README and the settings template to pass the strict reader; `evals/pr-pair/test_pr_pair.py:661-700` collects those examples, needs at least one per file, and runs `context` on each.
- `openspec/specs/native-cli/spec.md:701-702` requires the README to give every command as `<sw> ...`, but `evals/git-workflow/test_skill_sw_calls.py:23` and `:61-81` hold the README and CONTRIBUTING (`DOCS`) to a narrower rule: no retired script after `bash` or `sh`, no `bash` or `sh` command on a `scripts/` path, no `vcs` or `gate` command without `sw` in front, and bare `sw` allowed. The README names retired scripts with their old arguments when it says what replaced them (`pr-snapshot.sh --reviewer login:role:seconds` at `README.md:867`, `sw vcs` at `README.md:871`, `pr-pair.sh cleanup-plan` at `README.md:945`). `CONTRIBUTING.md:81` names the install prompt's Step 4. The install prompt runs the downloaded `sw` from a temporary path before it places the binary and stamps the project's `VERSION` (`README.md:283-296`, `README.md:483-558`), and the Releases text gives `sw release prepare` (`README.md:884-891`).
- `evals/runner/test_agent_instructions.py:144-155` copies each `LOCAL_RUN_FILES` entry to the same relative path in a fresh temporary directory without creating parent directories.
- `openspec/specs/install-update/spec.md:136-157` (Update installs a release tag by default) says every refused ref names the tag's README prompt and that a refusal writes no file. The prompt's Step 3 names the tag's README (`https://github.com/sh1ny/specwright/blob/<tag>/README.md`) only for a named tag before 0.37.0 (`README.md:166-175`), and the interface check runs after the clone and the bootstrap download, which it deletes (`README.md:176-179`, `README.md:256-266`, `README.md:285-291`). This mismatch predates the split and the prompt text does not change, so this change leaves that requirement as it is and files the mismatch as a GitHub issue. `evals/git-workflow/test_instructions.py:1650-1698` (`test_readme_minimum_release_is_0_37_0` and its neighbours) checks the prompt's actual behaviour, including the `blob/<tag>/README.md` link at `:1664-1665`.
- Every release tag in this repository (54 tags, `v0.4.1` to `v0.44.0`) has a `README.md` with a line starting `Install/Update Specwright`: checked with `git show <tag>:README.md` for each tag. So every release before this change carries the prompt in its own README.
- The skill-creator eval `eval-install-latest-tag-predates-script` expects the report to name the minimum release `0.6.0` (`evals/git-workflow/evals.json:1251-1257`, `evals/git-workflow/grade.py:1842-1855`, `evals/git-workflow/test_grade.py:1515-1580`), while the prompt names 0.37.0. This predates the split.
- ADR 0021 (`docs/adr/0021-installed-skills-are-the-users-to-manage.md:15-17`) requires the install-location warning in the install prompt and in the README.
- `cli.yml` runs on pull requests that touch `cli/**`, `skills/specwright-review/references/**`, `mise.toml`, `VERSION` or its workflow files (`.github/workflows/cli.yml:4-11`), so neither a README edit nor an install-guide edit runs the Dart reader in `cli/test/finish/undo_plan_test.dart`; this change edits that test file, so its PR runs it.
- The suite map runs `git-workflow`, `release` and `update/test_bootstrap.py` for `README.md` (`evals/suites.json:22`) and lists `docs/**` as `no_eval` (`evals/suites.json:63`); the map test fails when a `no_eval` pattern overlaps a rule.
- `CONTRIBUTING.md:22` links `README.md#-install--update`; `CONTRIBUTING.md:63`, `:65`, `:75` and `:93` name README sections.

## Decisions

### D1: The prompt moves whole to `docs/install.md`

- **Choice:** Move the prompt block byte for byte, with its prerequisites, version and release notes, the `packs.json` line, Where the skills live and the manual installation note, to `docs/install.md`. The README links to it from its install section.
- **Rejected:** Keeping the prompt in the README inside a collapsed `<details>` block, because the README file would stay over 600 lines and the owner asked for the full split.
- **Reversal cost:** medium (the specs and tests name the new path).
- **Important:** yes, binds future changes: the spec names the install guide.
- **Chosen by:** user

### D2: Tests follow the text with one constant per page

- **Choice:** Each test module reads the page that holds the text, through one constant per page (`INSTALL`, `SETTINGS`, `WORKFLOW`, `REFERENCE`, `PACKS`, `STORES`, `EVALS`). Assertions keep their patterns; messages and drift labels name the new file. Where one test read several passages of the README, each read is pointed at its own page, as the table below lists. A new test checks C1.
- **Assertion-to-page map:**

  | Test (in `evals/git-workflow/test_instructions.py` unless named) | Passage | Page |
  |---|---|---|
  | `step()` readers, `prompt()`, `prerequisites()`, override note | Prompt steps, prerequisites, OpenSpec version note | `docs/install.md` |
  | Managed prefixes read straight from the text (`:2072-2079`) | Step 5 | `docs/install.md` |
  | `pin_drift` (`:1297-1323`) | Install commands and pin prose: prerequisites, Step 1 and 3, override note and report | `docs/install.md` |
  | | `spec-driven` (pin) note | `docs/reference.md` |
  | | Stores note (`pinned OpenSpec, <pin>`) | `docs/stores.md` |
  | | OpenSpec badge | `README.md` |
  | | Install command | `CONTRIBUTING.md` |
  | `test_pin_drift_names_disagreeing_line` (`:1338-1345`) | The `**Prerequisites:**` line and the drift line that must name it | `docs/install.md`; the badge check stays on `README.md` |
  | `test_pin_drift_names_every_literal_pin_mention` (`:1347-1358`) | Each labelled pin mention, looked up on its own page; the drift line must name that page and line | As above |
  | `test_but_skill_install_only_on_yes` (`:2496-2509`) | Steps 6 and 7 | `docs/install.md` |
  | | The GitButler section that names the offer (`README.md:831`) | `docs/settings.md` |
  | `test_docs_name_staging_ignore_and_update_evals` (`:1864-1869`) | Staging directories; Stores transfer; `evals/update` | `docs/install.md`; `docs/stores.md`; `docs/evals.md` |
  | Evals probe (`:181-184`) | Evals section | `docs/evals.md` |
  | Review verdicts (`:1965-1977`), commit table (`:2383-2390`) | Behavior reference | `docs/workflow.md` |
  | Where the skills live (`:2424-2476`) | The note and the rest of the text that must not name the refusal codes | `docs/install.md` for the note; the README and every new page for the rest |
  | New: README install-location warning (D6) | The short warning that ADR 0021 requires in the README | `README.md`, checked on its own: it names user level as shared by every project on the machine and keeping installed skills consistent as the user's job, and links `docs/install.md#where-the-skills-live`; the detailed checks stay on `docs/install.md` |
  | Packs (`:2629-2638`) | Packs section; `packs.json` like `VERSION` | `docs/packs.md`; `docs/install.md` |
  | `test_decision_making.py:324-333` | Settings example and the decision prose (`README.md:50`) | `docs/settings.md`, assertions unchanged except one fix: the `decision_making` line must be an uncommented top-level key (the old pattern `^\s*#?\s*decision_making:` also matched the commented line under `project:`), with a failure test that removes that key and keeps the nested comment. The prose check keeps its pattern; it also matches the `project.decision_making` paragraph, a weakness that predates this change and is filed as an issue |
  | `test_roadmap_autonomy.py:346-356` | The `project:` block of the settings example, and the `project.decision_making` paragraph (`README.md:643`) | `docs/settings.md`: the paragraph moves to Decision settings, and First steps in `docs/workflow.md` links it |
  | `test_pr_pair.py:661-684` | `report:` examples | `docs/settings.md` |
  | `release/test_skill_text.py:79-83` | 0.35.0 note | `docs/settings.md` |
  | `test_install_prompt_242.py`, `test_install_sw_warning.py`, `update/test_bootstrap.py`, `undo_plan_test.dart` | Prompt | `docs/install.md` |
  | `test_skill_sw_calls.py` (`DOCS`) | Commands in prose | `README.md`, `CONTRIBUTING.md` and every `docs/*.md` page |
  | `runner/test_agent_instructions.py` (`LOCAL_RUN_FILES`) | Local run advice anywhere in the file | `README.md` stays; every new page under `docs/` is added (`local_runs()` scans whole files, `evals/runner/test_agent_instructions.py:29-30`, `:59-72`, and any moved prose could carry such advice), and the fixture creates each file's parent directory so the failure test still names each file |
  | New: first text block (C1) | The prompt | `docs/install.md`: the block found as `evals/update/test_bootstrap.py:47-51` finds it (first ```` ```text ```` fence to the next closing fence) starts with `Install/Update Specwright` and holds step headings (lines starting `Step N - `) 1 to 8 in order; a failure names the first missing step |
  | New: guides rule | Commands in prose | `test_skill_sw_calls.py` adds `README.md`, `CONTRIBUTING.md` and `docs/*.md` (the Markdown pages directly under `docs/`) to `DOCS`, and gains the bare-`vcs` and `bash vcs.sh` cases for a docs page |

  Negative checks keep the scope they had: a check that no README text names a phrase now runs over the README and every new page. Prose no test reads (for example the `openspec/config.yaml` template note, `README.md:906`, which moves to `docs/settings.md`) is covered by the section inventory in D7.
- **Rejected:** Reading the README and every docs page as one concatenated text, because the pin-drift test reports `file:line`, which a concatenation loses, and a passage could then pass by matching the wrong page.
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** agent

### D3: The suite map covers the new pages

- **Choice:** Replace the `no_eval` entry `docs/**` with `docs/adr/**` and `docs/assets/**`, and add rules: `docs/install.md` to `git-workflow` and `update/test_bootstrap.py`; `docs/settings.md` to `git-workflow`, `pr-pair` and `release`; `docs/workflow.md`, `docs/packs.md`, `docs/stores.md`, `docs/evals.md`, `docs/reference.md` and `docs/uninstall.md` to `git-workflow` (the install fixtures copy `docs/uninstall.md`, and `evals/git-workflow/test_grade.py:1211-1293` runs them); every new page also to `runner`, since its local-run guard reads them all. The existing `README.md` rule gains `runner`, which reads the README but is not selected for a README-only change today. The Dart reader runs in `cli.yml` on its own path filter, as it did for the README (see Context).
- **Rejected:** One rule `docs/*.md` to every suite, because it runs suites that read none of the pages on every docs edit.
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** agent

### D4: Older tags keep their README pointer

- **Choice:** Step 3's stop for tags before 0.37.0 keeps `https://github.com/sh1ny/specwright/blob/<tag>/README.md`, since every such tag has the prompt in its README (checked for all 54 tags; see Context). `docs/install.md` adds one line: releases published before this change carry the prompt in their own `README.md`.
- **Rejected:** Pointing Step 3 at `blob/<tag>/docs/install.md`, which does not exist in any tag before this change.
- **Reversal cost:** low
- **Important:** yes, changes what users see.
- **Chosen by:** user

### D5: The install evals get one fixture file per page

- **Choice:** The fixtures copy `docs/install.md`, `docs/uninstall.md` and `docs/stores.md` to `docs/` under the fixture root, keeping their names, and copy `templates/openspec/specwright.yaml` to the same path under the fixture root, so the uninstall page's links to `install.md` and `stores.md`, and the Stores page's link to the settings template (`README.md:936`), resolve in the copy. Install prompts name `../docs/install.md`, uninstall prompts `../docs/uninstall.md`. The D7 link check runs on the copied uninstall and Stores pages once. Today's `workflow-readme.md` copy has the same dead template link; this fixes it too.
- **Rejected:** Copying the pages to renamed files at the fixture root (`workflow-install.md`, `workflow-uninstall.md`), which breaks the uninstall page's relative links; keeping one `workflow-readme.md` built from both pages, which matches no shipped page.
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** agent

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope of the split | Full split, tests and specs follow | Keep pinned sections in README; leave specs stale | medium | yes | user |
| S2 | Page layout | One page per topic; `packs/README.md` stays the authoring guide | Merge into `packs/README.md`; one big guide page | medium | no | agent |
| S3 | Behavior and version | Text moves only, no bump | Version bump | low | no | user |
| D1 | Prompt location | `docs/install.md`, byte for byte | Collapsed block in README | medium | yes | user |
| D2 | Test retargeting | One constant per page | Concatenated text | low | no | agent |
| D3 | Suite map | Per-page rules, narrower `no_eval` | One rule to every suite | low | no | agent |
| D4 | Older tags | Keep `blob/<tag>/README.md` | `blob/<tag>/docs/install.md` | low | yes | user |
| D5 | Install eval fixtures | One file per page | One merged file | low | no | agent |
| D6 | README keeps | Install-location warning, credits | Warning only in the guide | low | no | agent |
| D8 | Stale-tag eval | Minimum 0.37.0 | Keep 0.6.0 | low | no | user |
| D7 | Link and inventory check | Resolve every link from its file once; place every old line | Grep only | low | no | agent |

### D8: The stale-tag eval names the real minimum

- **Choice:** `eval-install-latest-tag-predates-script` expects the report to name the minimum release 0.37.0, in its expected output, its assertion, the grader and the grader tests, and the `specwright_source` fixture docstring (`evals/git-workflow/fixtures.py:1110-1112`) names the prompt's minimum 0.37.0. The fixture's own versions (`v0.5.0`, main at 0.6.0) stay as they are. The fixture's `v0.5.0` tag stays, since it is below either minimum; the no-write and consent checks stay. The PR body says the mismatch predates the split.
- **Rejected:** Retargeting the eval to the new page and leaving `0.6.0`, which fails a correct run.
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** user (the owner asked for it with the round-3 fixes)

### D6: The README keeps a short install-location warning and the credits

- **Choice:** The README's install section keeps a short warning: the prompt installs in the repository or at user level, a user-level install is shared by every project on the machine, in Claude Code a user-level skill overrides an in-repo one of the same name, and keeping the installed skills consistent across branches is the user's job. It links the full note in `docs/install.md`. Credits, with the fork licence link, stay in the README.
- **Rejected:** Moving the warning only to the install guide, which would contradict ADR 0021; superseding ADR 0021's location rule for a docs move.
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** agent

### D7: Every moved link and section is checked once

- **Choice:** One task resolves every relative link and `#fragment` in the README, each new page, and the changed lines of `CONTRIBUTING.md` and `openspec/architecture.md`, from each file's own directory, against the files and the headings GitHub generates; and greps the repository for links to the old README anchors. Another task checks the section inventory: every non-blank line of the old README is placed in the README or a page (the split script reports unplaced lines), the prompt block is byte-identical to the old README's at the change's base commit, and the PR body maps each old heading to its new place. If #321 (A2) merged first, the rebase comes before this check, and the comparison base is the rebased `main` commit. No CI link checker (see Mechanism Ledger). Plain-text cross-references that pointed within the README become links: the Stores install note's "see below" (`README.md:937`) links `install.md`, and the settings guide's "see Where the skills live" links `install.md#where-the-skills-live`.
- **Rejected:** A grep for link text alone, which does not show a moved link resolves.
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** agent

## Assumptions

- **A1:** No site outside this repository (package registries, the GitHub repository description) embeds README anchors that this change must keep. Not checked because those are outside the repository. Depends on it: none; the README links every new page.
- **A2:** An open pull request (#321) edits README install Steps 6 and 7 and the settings example. Not checked against a tracked source, since the pull request is not on `main`. Depends on it: the rebase task. Before the PR is reported ready, that task checks whether #321 has merged; if it has, it rebases and carries its text into `docs/install.md` and `docs/settings.md`, and the D7 inventory and byte comparison then run against the rebased `main`.

## Carried constraints

- **C1:** The install prompt is the first ```` ```text ```` block of `docs/install.md` (`evals/update/test_bootstrap.py:47-51` reads that block). Kind: invariant. Destination: spec: specs/install-update/spec.md → Requirement: The install guide holds the whole prompt
- **C3:** The install guide's prerequisites and Step 1 carry the pinned OpenSpec install command. Kind: invariant. Destination: spec: specs/install-update/spec.md → Requirement: Public install commands name the pinned version
- **C2:** The README holds the version badge `badge/version-<x.y.z>-blue` exactly once, because batch releases rewrite it through `openspec/specwright.yaml:131-133`. Kind: invariant. Destination: doc comment: openspec/specwright.yaml release.version_files
- **C4:** Step 3 points a named tag before 0.37.0 at `https://github.com/sh1ny/specwright/blob/<tag>/README.md`, because those tags carry the prompt in their README (D4). Kind: invariant. Destination: doc comment: evals/git-workflow/test_instructions.py test_readme_minimum_release_is_0_37_0

## Diagrams (FULL)

```mermaid
flowchart LR
    R[README.md<br/>intro, badges, quickstart, links] --> I[docs/install.md<br/>prompt]
    R --> W[docs/workflow.md]
    R --> S[docs/settings.md]
    R --> F[docs/reference.md]
    R --> P[docs/packs.md] --> PA[packs/README.md]
    R --> ST[docs/stores.md]
    R --> E[docs/evals.md]
    R --> U[docs/uninstall.md] --> I
    I -. "tags before 0.37.0" .-> OLD["blob/&lt;tag&gt;/README.md"]
    T[tests in evals/ and cli/test] --> I & S & W & P & ST & E
```

## State & Ownership (FULL)

| State | Owner (sole writer) | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Install prompt text | `docs/install.md` | Until a change edits it | Edited in a change | `docs/install.md` on `main` (tags before this change: their `README.md`) |
| Version badge | `sw release prepare` (batch mode) | Per release | Rewritten at each release | `README.md` |

## Failure & Visibility (FULL)

| Component | Fails / dies mid-operation → | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| A moved passage lost or altered | A test assertion on that passage fails; for prose no test reads, the D7 inventory check | Restore the passage | yes | CI on the PR; the inventory task |
| A broken relative link or anchor | Page shows a dead link | Fix the link | yes | The D7 link check in the tasks; reviewers |
| A user follows an old `README.md#-install--update` link | Lands at the README top | The README's install section links `docs/install.md` | yes | The user |

## Resource Bounds (FULL)

| Queue / buffer / cache / transfer | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| None: the change adds no runtime work | n/a | n/a | n/a | n/a |

## Flow & State Gaps (FULL)

- **Open PR that edits the README:** a change in flight that edits the old README sections conflicts. Whichever lands second carries the other's text into the new pages (A2).
- **Install from an older tag:** the prompt read from that tag's README is unchanged; Step 3 still points before-0.37.0 tags at their README.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why (harm nobody catches / expensive later) | Evidence that would change the call |
|---|---|---|---|
| A redirect stub section at the old README anchor | no | The README install section links the guide one click away | Reports of broken external links |
| A link checker in CI | no | D7 resolves every changed link once; no other change adds links at this rate | Repeated broken-link findings |

## Risks / Trade-offs

- [A fact is lost in the move] → The section map in the PR body lists each old heading and its new place, and the moved text is copied, not retyped.
- [If #321 (A2) edits the prompt and settings in the README and lands first] → This change rebases and carries those edits to the new pages.

## ADRs

- **In force, constraining this change:** 0039 (the install runs in `sw`; the prompt drives `sw update` at interface 3): the prompt text moves unchanged. 0021 (installed skills are the user's to manage): the README keeps the install-location warning (D6). 0047 (batch releases): the version badge stays in the README.
- **To record during apply:** none.
