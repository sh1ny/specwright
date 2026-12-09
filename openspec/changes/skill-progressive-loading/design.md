# Progressive skill loading design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | Seven skill entries will call mode procedures and share a planning reference; existing cross-skill handoffs stay in place. |
| T2 State | No | The change writes shipped instruction files, not workflow state. |
| T3 Concurrency | No | Existing review and watch procedures move; no new job, timer or retry. |
| T4 Boundaries | Yes | An installed entry and the routing eval share a table format and reference paths. |
| T5 Volume | No | The eval reads a finite set of shipped files. Load limits constrain growth. |
| T6 Risk | Yes | Moving instructions must not let an agent miss a branch, credential or write gate. |

TIER: FULL

## Context

- The current entries mix mode and common instructions. The allocation below cites the sections and gives their measured sizes. In particular, commit's group-only bullets are `skills/specwright-commit/SKILL.md:47-51,53-56`; the both-mode user-tick rule and the transition back to task mode are separate clauses (`:52,57`). The reconciliation triggers are in `:29,71`, and its procedure is in `:59-68`.
- The planning preamble resolves the OpenSpec root and compares the two Git common dirs and worktree roots before writes (`skills/specwright-branch/SKILL.md:55-67`). Commit has the same resolution and a store-specific working-directory convention (`skills/specwright-commit/SKILL.md:81-99`). PR and finish carry additional store `--project` requirements (`skills/specwright-pr/SKILL.md:72-80,215`, `skills/specwright-finish/SKILL.md:22-28`). Branch permits the optional stash through `git -C` (`skills/specwright-branch/SKILL.md:69`); the other four keep their existing read-only `git -C` convention.
- Update includes every `specwright-*` directory in each skills target and recursively copies directory contents (`cli/lib/src/update/plan.dart:126-133,153-156`, `cli/lib/src/update/file_ops.dart:148-157,264-275`). Neither a new install target nor a version/interface change is needed.
- The common command eval already scans skill references and separately reads entry-only version and interface checks (`evals/git-workflow/test_skill_sw_calls.py:14-18,165-213`). It also has mode-specific store, undo and release assertions that currently read entries directly (`evals/git-workflow/test_skill_sw_calls.py:215-236`).

## Decisions

### D1. Route a separate planning repository to one installed sibling file

- **Choice:** Own `references/planning-repo.md` in `specwright-branch`. The five callers resolve the OpenSpec root and compare both Git directories and tops inline; only different common dirs route to the shared file. Same common dir and same top stays local (including nested roots); same common dir and different tops stops and names both worktrees and branches. A root outside Git keeps its initialise-or-abort stop. Surface OpenSpec's `message` and `fix` on a declared-store error. Don’t use `planning_store:` settings or mere `references:` declarations to decide whether to load the file. Keep the referenced-store rule inline: never write there; read only through `openspec context --json` and its fetch instructions, and report an unresolved id and its fix without guessing a path. Derive and announce `<P>` and the repo-local result inline. Keep the archive-name rule and the `<root.path>` working directory for `openspec templates` and `openspec schema validate` inline, including for nested repo-local roots. Share only separate-repo guidance common to all five. Keep branch's `git -C` stash exception, working-directory rules and PR/finish `--project` conventions in their respective procedures. The shared file does not override them.
- **Rejected:** A top-level shared install target would change updater selection, recovery and orphan handling. Loading the shared file for root detection would spend the same context on the ordinary path and would not meet the roadmap criterion.
- **Reversal cost:** medium; five links and the shared instructions move together.
- **Important:** yes — binds future skill references and changes what repo-local and store-backed agents read.
- **Chosen by:** user.

### D2. Route installed files through a three-column Markdown table

- **Choice:** `## Routing` holds `Mode | Reference | When` rows. The mode column uses literal selectors: a mode name, `*` for every mode, `mode/condition` or `*/condition` for conditional reads, or a comma-separated list when one file serves several activations. One row names one Markdown link with a POSIX path relative to the installed `SKILL.md`. Keep references flat under each skill's `references/`. Permit exactly one cross-skill target: `../specwright-branch/references/planning-repo.md` within the same skills target. The last cell states when to read the file. `## Hard rules` holds the rules every mode needs, including binary resolution and unconditional stops; its next level-two heading ends the block. Each new mode adds a route and its own procedure file. Stop and report a missing required file; never load it from a different install. Mode-specific stops stay with their procedure. Retain all original front matter and the PR pin literally.
- **Rejected:** An independent test manifest can go green while the agent's real routing is broken. Moving universal safeguards into mode files can make one mode bypass them.
- **Reversal cost:** medium; changing selectors affects shipped instructions and eval readers together.
- **Important:** yes — shared structural format and entry limit (see Resource Bounds).
- **Chosen by:** user.

### D3. Share one eval-only reader; don't simulate an agent or add runtime code

- **Choice:** Parse the shipped table in a shared Python eval helper and resolve route targets relative to the entry. Expose a mode view for existing workflow assertions and selected paths for the routing and budget checks; entry-only assertions continue reading `SKILL.md` directly. Preserve every existing assertion. Update assertions that search for a prohibition across a skill to scan the entry and all of its shipped references, including JSON where applicable. Keep positive mode assertions scoped, so another procedure cannot satisfy them. Do not copy mode prose into fixtures or add assertions on prose, prompts or guide pages. Exercise malformed, missing or orphaned routes, escaping targets, duplicates and over-budget activations with small fixture files. Extend suite-map rules for helper consumers and moved references, including PR's reads of finish references; use the existing recursive installer to smoke-check that installed links resolve.
- **Rejected:** A runtime loader adds a command and a second workflow interface for a task the host agent already performs. Concatenating the whole tree before a positive assertion lets one mode's instructions falsely satisfy another mode's check.
- **Reversal cost:** low; eval-only and no stored state.
- **Important:** no; this implements the owner's routing decision without another shipped interface.
- **Chosen by:** agent.

### D4. Condense repeated wording to meet the roadmap limits

- **Choice:** Move and condense as allocated below. Preserve every command, flag, gate, stop and existing assertion. Hoist universal safeguards to Hard rules; put detailed setup, store/backend handling and exceptional procedures behind explicit routes instead of loading them everywhere. Keep both-mode user-tick/trailer and standalone recording rules inline in commit §2. Keep the switch-back rule for a known pending group: take its uncovered ticks through the task-mode split rather than starting another group. Group mode and store-backed task mode still reconcile before the planning commit, ticks and commits. Do not add a new coverage probe to ordinary repo-local task mode. Compare pre/post code spans and read every moved gate and handoff in order; run the affected assertion modules and the shipped route budgets. If any cap would require a workflow change, stop and ask the owner rather than weaken it.
- Keep the PR `Run login and host`, `Review requests`, `Reviewers` and `Re-request review` paragraphs each on one line in their owning file, with every asserted key. Keep the compact fenced YAML settings example together in the PR entry. Route existing assertions to those owners; do not condense away an assertion's contract.
- **Rejected:** Move everything verbatim and relax the caps. The measured inputs below put all the unrelated procedure text back in common activations.
- **Reversal cost:** medium.
- **Important:** yes — affects what agents see and preserves the existing write gates.
- **Chosen by:** user.

### D5. Measure each activated mode, including all its applicable helpers

- **Choice:** A named mode handoff is a separate activation even if execution later returns (e.g. PR watch hands off to ship, feedback or cleanup). Include every same-mode helper, not just its procedure. Exclude only `store` and `gitbutler` in plain Git repo-local budget cases, and select exactly one of `fresh`, `resume` or `limit` for feedback. Load shared feedback steps first: the existing pass-plan result decides recovery before the round-limit check selects a new pass's path. Review only the recorded dispositions while resuming; when the record is deleted, reselect the phase for new findings. All other condition names on the measured mode count by default, even if a particular run might not take them. Measure fresh local and PR finish as separately selected modes, each with the common archive procedure. CI derives file sets from selectors in shipped tables, not a filename allowlist.
- **Rejected:** Count nested handoffs cumulatively. Their combined sizes would be a different contract than the roadmap's per-mode limits and hide which mode grew.
- **Reversal cost:** medium.
- **Important:** yes — binds activation byte accounting for later modes.
- **Chosen by:** user.

The owner approved D1–D2 before round one and D4–D5 after the round-one findings. No decision relaxes a workflow gate.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Six entries, commit opt-in paths and shared planning guidance together | Partial rollout or workflow redesign | Medium | Yes | User |
| D1 | Store reference | One installed branch reference; inline resolution | New install target or unconditional reference | Medium | Yes | User |
| D2 | Routing | Markdown table and bounded hard-rules block | Separate manifest or hidden hard rules | Medium | Yes | User |
| D3 | Eval reader | One mode-scoped Python helper | Runtime loader or whole-tree assertions | Low | No | Agent |
| D4 | Budget implementation | Condense repeated wording; make optional reads explicit | Literal movement with larger budgets | Medium | Yes | User |
| D5 | Activation boundary | Separate named handoffs; count all same-mode helpers | Cumulative handoffs | Medium | Yes | User |

### Source allocation

The ranges below are in each named skill's pre-change `SKILL.md`. Counts are measured UTF-8 bytes with LF, rounded only when a row groups several ranges. Destination sizes are projections, not results from an implementation. The entry budget reserves space for the new routes.

| Skill | Existing lines → destination and selector |
|---|---|
| PR | `1–17` (2,300) → front matter, purpose, pin and hard rules. `18–58` (4,727) → concise settings in entry, detailed evidence in `watch` or its reviewer helper, shared snapshot/config rule with PR setup. `59–68` (5,379) → unconditional host, account binding, validation and no-fallback rules in entry; detail in PR setup (`*`), store setup (`*/store`) and one requests helper (`ship, watch, feedback`). `70–91` (6,061) → discovery, identity, branch and CLI scope in PR setup; store commands and pair recalc in `*/store`, pinned backend details in `*/gitbutler`. `92–109` (7,291) → `ship` plus description (4,580). `110–146` (18,100) → shared `feedback` steps (snapshot, plan probe, limit check, reply and summary), `feedback/fresh, feedback/limit` classification and rubric (2,197), `feedback/fresh` intent, `feedback/fresh, feedback/resume` recorded updates and completion, `feedback/resume` recovery and `feedback/limit` at-limit handling. Move only store-exclusive clauses to `feedback/store`. `148–185` (22,870) → `watch`; keep every ready, archive and merge guard there or in a same-mode helper that counts. `186–196` (6,942) → `cleanup`; add a named handoff in watch and finish. `197–200` (415) → Hard rules. `201–219` (3,222) → inline planning resolution and shared `*/store`. |
| PR settings example | `skills/specwright-pr/SKILL.md:22-55` → a compact fenced YAML example under Settings and identity in the PR entry, loaded for every selector (`*`, implicitly as `SKILL.md` itself; no extra file). Preserve the scope, defaults and meanings, including empty `review_request.body` means no request, omitted `main_branch` detects main then master, and `planning_store.reviewers: {}` means none while omission inherits. |
| PR Fit messages | Carry a compact copy of `skills/specwright-commit/SKILL.md:18` for `--kind other` in the feedback updates reference. It is a same-mode read, not a handoff to commit. |
| Roadmap | `1–19` (2,744) → entry; `20–24,116–119` (2,544) plus the selection rule from next step 3 (`84–90`) → `status`, also read by `next, close`; `25–30` (1,959) → their `/store` proof helper. `31–41` (6,210) → project-file commit helper for `init, close, pack` and their `/store` gate; not `status` or `next`. `42–57` (4,198), including decision settings and override rules `44–46`, → interview helper for `init, close, pack`; only project-file paths stay in entry Settings. `58–79` (7,387), the remaining parts of `80–92` (3,640 before extracting step 3), `93–115` (4,847), `120–129` (1,104) → `init`, `next`, `close`, `pack`. Route the existing strategy, architecture and roadmap templates at the steps that use them. `130–136` (956) → Hard rules and mode-specific parking detail. `137–155` (3,175) → inline planning resolution and shared `*/store`. |
| Finish | `1–19` (2,906) → entry purpose, before-archive sequencing, hard rules and archive-path guard; `20–28` (2,379) → login setup for `fresh-pr, resume, cleanup`, store projection in `/store`. A fresh local merge and its `untagged --local` offer need no login. `29–36` (4,221) → inline branch-record check, transport gate in `/store` before archive/resume, GitButler instructions in `/gitbutler`, universal branch-write restriction in Hard rules. `38–76` → `resume`; keep the Message fit stop at `:77` (278 bytes) in Hard rules for fresh and resume. `79–98` (6,530) → common `Steps` for `fresh-local, fresh-pr` (store-only details can move to their `/store` helper). `99–109` (2,714) → `fresh-local`. `110–114` (3,372) → new-archive handoff in `fresh-pr`, existing merged-PR cleanup in `cleanup`. `115–121` (1,578) → release and roadmap offers helper for `fresh-local, resume, cleanup` when main holds the change. `122–140` (3,224) → inline planning resolution and shared `*/store`. |
| Finish Fit messages | Carry a compact copy of `skills/specwright-commit/SKILL.md:18` for `--kind archive` and `--kind merge` in the common Steps reference. Keep every flag, refusal and stop. Fresh mode must not read the commit entry for this rule. |
| Review | `1–55` (6,982) → entry purpose, hard rules and settings; `56–68` (2,929) → route selection with `design, preship`. `69–76` (1,091) → OMP boundary with the route helper (preserve summary of fixed isolation inline). `77–88` (1,970), `89–100` (4,605), `101–130` (7,828), `131–138` (576), `139–142` (359) → `cli-version-check`, `design`, `preship`, `gate`, `archive-only`. `143–145` (239) → credits in the entry. Route `brief.md` and `findings.schema.json` only for `preship/subagent`; keep their exact names, paths and bytes. The CLI embeds them when building and supplies its own prompt; a built-in review does not read them from the skill folder (`cli/tool/references.dart:43-64`, `skills/specwright-review/SKILL.md:109-112`). |
| Branch | `1–17` (2,733) → entry purpose, hard rules and literal argument guard; `18–35` (7,397) → `create`, with the common settings and clean-main/no-commit/no-push rule inline. `37–53` (6,866) → `create/store`. `55–73` (3,211) → inline planning resolution and shared `*/store`; keep the optional `git -C` stash targeting in `create/store`. |
| Release | `1–35` (4,006) → entry, with settings outside Hard rules and the command-specific version guidance where used. `36–41` (878), `42–72` (6,300), `73–92` (2,322), `93–123` (5,953), `156–159` (113) → `bump`, `prepare`, `notes`, `publish`, `backfill`; preparation names its explicit batch ship handoff. `124–155` (4,186) → command-specific stop table read on failures, not an unconditional Hard rules block. `160–162` (195) → Hard rules. |
| Commit | `1–21` (4,890) → entry with common restrictions in Hard rules and fitting/call details inline. `22–46` (7,064), `52` (572), `57` (171), `70–80` (3,715) → inline apply including both-mode user tick and transition rules. `47–51,53–56` (3,754) → `apply/group`. `59–69` (4,029) → one reference via `apply/group, apply/store`. `81–99` (3,175) → inline planning resolution and shared `*/store`. |

Follow moved cross-skill anchors, in particular roadmap's references to finish Resume and the Branch record gate, release preparation's root resolution, review pre-ship's planning prefix, and finish's call to PR cleanup. Within roadmap, status's use of next step 3 reads the same selection rule as `next`, without opening the next procedure. Within PR, keep the stale-review report in feedback (original `:126`) without opening watch for it, and make its step 9 (`:138`) use the shared requests route rather than an unloaded settings section. Do not rely on the agent finding a heading in an unloaded file.

### Entry composition and activation sizes

Entry composition estimates are based on byte counts of scratch layouts (no shipped files edited). Front matter comes from the source unchanged. The planning estimate includes the two Git probes, full decision outcomes, relative prefix, announcement, archive name, the OpenSpec cwd and referenced-store handling. The routing estimate includes every row in the allocation, with concise read conditions. The Hard rules counts include a 969-byte scratch preflight preserving the version/path/interface/timeout/stop instructions. Other inline text includes the title, missing-file stop, finish branch-record guard and commit's per-task procedure. Reserve covers headings, line breaks, additions from preserving existing guards and longer route labels; apply checks actual bytes.

| Entry | Front matter | Hard rules | Settings | Planning | Routing | Other | Reserve | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PR | 669 | 1,597 | 1,362 | 1,081 | 1,460 | 88 | 55 | 6,312 |
| Roadmap | 787 | 1,398 | 167 | 1,081 | 1,073 | 93 | 200 | 4,799 |
| Finish | 527 | 1,572 | 232 | 1,081 | 841 | 1,607 | 400 | 6,260 |
| Review | 585 | 1,386 | 4,829 | 0 | 660 | 331 | 400 | 8,191 |
| Branch | 535 | 1,750 | 239 | 1,081 | 277 | 92 | 400 | 4,374 |
| Release | 435 | 1,875 | 1,586 | 0 | 467 | 93 | 450 | 4,906 |
| Commit | 571 | 1,273 | 170 | 1,081 | 387 | 14,189 | 400 | 18,071 |

The PR Settings estimate is the following measured 1,362-byte scratch section, from its `##` heading through the closing fence's LF. It consumes 645 of the 700 bytes previously reserved for the PR entry. The entry and all five PR activation totals below stay unchanged because they already include that reserve; none needs the budget escalation.

## Settings and identity

Read `openspec/specwright.yaml` if present.

```yaml
main_branch: <main> # auto: main, else master
github:
  login: '' # empty: bind the active account once
  review_request:
    body: '' # empty: never request review
    login: <poster>
    after_fixes: false # true: re-request on each pushed fix round
pr:
  validate: '' # before each push
  max_fix_rounds: 2 # feedback fix commits
  after_limit: ask # ask | issues | stop
  react: false # true reacts to each answered finding
  poll_interval: 5m # s/m/h
  reviewers: # omit to use review_request; logins without [bot]
    some-reviewer:
      role: required # required | advisory
      timeout: 20m
      request: '<trigger>'
      report:
        sha_pattern: 'reviewed commit ([0-9a-f]{7,40})'
        ignore: 'review in progress'
  settle: 5m # quiet window, 1m–1h
  request_as: <poster> # else review_request.login or run login
  merge: user # agent requires finish: pr and a required reviewer
  merge_method: merge # agent only; merge | squash | rebase
  delete_branch: true # agent only
finish: pr # local | pr; watch archives only in pr
planning_store:
  main_branch: <store main> # auto: main, else master
  login: <store login> # default github.login
  validate: '' # no default; never runs pr.validate here
  reviewers: {} # omitted: inherit pr.reviewers; {}: none
```

### Activation projections

| Activation | Entry + same-mode reads (bytes) | Projected total |
|---|---|---:|
| PR ship | 6,312 + setup 2,450 + requests 1,820 + ship 7,400 + description 4,580 | 22,562 |
| PR watch | 6,312 + setup 2,450 + requests 1,820 + watch 23,000 + reviewer evidence 2,200 | 35,782 |
| PR feedback, fresh | 6,312 + setup 2,450 + requests 1,820 + shared feedback 4,495 + classify 2,450 + rubric 2,197 + intent 950 + update 2,350 + Fit messages 572 | 23,596 |
| PR feedback, resumed | 6,312 + setup 2,450 + requests 1,820 + shared feedback 4,495 + recovery 1,700 + update 2,350 + Fit messages 572 | 19,699 |
| PR feedback, at limit | 6,312 + setup 2,450 + requests 1,820 + shared feedback 4,495 + classify 2,450 + rubric 2,197 + limit 1,947 | 21,671 |
| Roadmap status | 4,799 + 2,112-byte scratch status, repo-local proof and next selection | 6,911 |
| Roadmap next | Status 6,911 + remaining next procedure (at most the previous 3,650 estimate) | 10,561 |
| Finish fresh-local | 6,260 + archive steps 6,600 + local merge 2,750 + offers 1,600 + Fit messages 572 | 17,782 |
| Finish fresh-pr | 6,260 + archive steps 6,600 + PR handoff 1,600 + login setup 1,400 + Fit messages 572 | 16,432 |

PR setup compacts the common host/fence setup, discovery and reply targeting (`skills/specwright-pr/SKILL.md:61-62,81-85,90`), routing the store pair flags and store destination proofs out. The request helper is 1,819 source bytes (`:66-68`) and counts at the same projected size in every activation that reads it. In feedback, shared steps go from 5,686 source bytes to 4,235 by keeping the commands and merging repeated stop/revision explanations (`:116-117,122-125,131-137`), plus 260 for the introduction, summary and heading. The final update/re-request group goes from 3,091 source bytes to 2,350 by moving store-only paths and naming the same repo/identity rules once (`:129-130,138-140`). Only the new-pass file holds the intent fields from `:128`; preserve store-specific shape and flags in the `feedback/store` helper. A resumed pass never loads the new-intent file. A pass at the limit never loads the update file. Compare the old and new procedures command-by-command, including each exit and lookup and the order of resolve/react.

The scratch roadmap status condensed repeated reporting around the proof, leaving the commands and each decision: use the selected remote's reported ref or local main on refusal; test the archive relative to `<P>`; name the stale state, parking status, exit criteria result and what next would do. Its shared selection clause includes Now only, parked-in-error stop, first unarchived planned change with done prerequisites, never restarting an archived change, reporting blockers, and the close or gap-change choice. The decision-mode and override prose is not on that path. Store proof never loads for repo-local status. Fresh finish's local projection counts all its archive and post-merge reads, and the PR projection counts the separate existing login setup before its ship handoff. The measured 572-byte Fit messages sketch keeps `--kind`, `--trailer-line`, both subject settings, same-file reuse, the recovery exclusion and refusal handling; the caller names its concrete kind.

### Existing eval readers

Entry-only assertions remain entry-only even in a module that also reads modes. Prohibitions that apply to the entire skill scan all its shipped files; a negative assertion scoped to one mode still checks only that procedure.

| Reader | Route only the mode assertions; keep entry / whole-skill checks |
|---|---|
| `evals/git-workflow/test_skill_sw_calls.py` | Branch create/store, roadmap project-file store gate, finish fresh, release bump and notes. Entry-only binary, front matter and interface checks unchanged; command-style check scans all shipped Markdown references. |
| `evals/git-workflow/test_instructions.py` | Review design/routes; branch create/store; roadmap init, status, next, close and project-file commit; PR ship/feedback/watch; finish fresh, resume, local, PR/cleanup; commit group/reconcile. Preserve entry-only rules and read the appropriate mode for order and command comparisons. |
| `evals/git-workflow/test_roadmap_autonomy.py` | Roadmap init/close/pack and their interview helper (including decision setting and override assertions at `:42-76`), PR feedback. Project-file paths remain in entry Settings; decision conditions stay together in the routed helper. Existing unrelated template and doc checks unchanged. |
| `evals/git-workflow/test_user_tasks.py` | Commit group/reconcile, PR watch, finish fresh. Both-mode user trailer and per-task completion checks stay on the commit entry; group-specific checks inspect group text and its inline common prerequisite. |
| `evals/pr-pair/test_skill_text.py` | PR ship/feedback (including resume/limit)/watch/cleanup plus their setup and conditional store/backend instructions; finish fresh PR and cleanup. Keep the Never checks entry-only. Read the indivisible fenced settings example from the PR entry portion of each applicable view, and `Run login and host`, `Review requests`, `Reviewers` and `Re-request review` through the relevant modes; match each paragraph in its owning file (`:439-461,519-523,851-865,1081-1084`). Whole-skill prohibitions (e.g. removed `--reviewer`) must not become vacuous. |
| `evals/release/test_skill_text.py` | Release bump/prepare/notes/publish/backfill/stops, finish local/fresh PR/resume/cleanup and offers, PR ship/watch/cleanup, roadmap close. Keep release version, opt-in and never-push/tag assertions on the entry; scan all skill files for prohibited fixed proposal paths. |
| `evals/review-routes/test_skill_text.py` | Design/preship route selection, review CLI-version check, Gate, archive-only and their calls in roadmap init, commit apply, PR ship/watch and finish local. Keep review metadata and universal isolation assertions entry-only. |
| `evals/vcs/test_gitbutler_pull.py` | Finish resume and `/gitbutler` for fetched-main verification. |
| `evals/cli/test_option_callers.py`, `evals/git-workflow/test_allowed_tools.py`, `evals/release/test_batch_release.py` | Existing whole-tree CLI scan, entry-only tool/front-matter checks, and installed entry copy assertion respectively; keep rather than migrate. CLI probe and build/interface readers also keep the PR entry. |

## Assumptions

None.

## Carried constraints
- **C1:** Entries own the routing table and universal rules; new modes add a route and their own procedure without raising the hard-rules cap. Kind: invariant. Destination: ADR 0053.
- **C2:** Separate-store guidance has one installed owner; planning detection and the wrong-worktree stop still run inline. Kind: invariant. Destination: `spec: specs/skill-loading/spec.md → Requirement: Planning store guidance is conditional`.
- **C3:** Tests derive route selection from shipped entries and keep entry-only assertions separate from mode assertions. Kind: invariant. Destination: `doc comment: evals/skill_text.py module`.
- **C4:** Ordinary per-task apply does not need group or reconcile files. Kind: invariant. Destination: `spec: specs/skill-loading/spec.md → Requirement: Ordinary task commits stay inline`.
- **C5:** Resolve links from the installed entry within one skills target; do not follow prose links, search other installs, add a shared install target or add a runtime loader. Kind: rejected alternative and path invariant. Destination: ADR 0053.
- **C6:** Measure each bounded mode including its same-mode helpers but not a named handoff. Kind: invariant. Destination: `spec: specs/skill-loading/spec.md → Requirement: Common activations have bounded instruction size`.
- **C7:** Preserve the compiled review assets `brief.md` and `findings.schema.json` at their current names, paths and bytes in this split. Kind: invariant. Destination: ADR 0053.
- **C8:** Keep routed reference files flat under `references/`; nested files would evade the current shipped-command scan. Kind: invariant. Destination: ADR 0053.
- **C9:** Only `../specwright-branch/references/planning-repo.md` may be a cross-skill route target; another one needs a new decision. Kind: invariant. Destination: ADR 0053.
- **C10:** The compact Fit messages copies in finish's common Steps (`archive`, `merge`) and PR feedback's update reference (`other`) mirror `specwright-commit`'s Fit messages rule. A change to that rule's flags, kinds, refusals or stops updates every copy in the same change. Kind: invariant. Destination: ADR 0053.
- **C11:** Roadmap next's change-selection rule lives only in the reference shared by `status, next`. A change to selection edits that file, never the `next` procedure alone. Kind: invariant. Destination: ADR 0053.

## Diagrams (FULL)

### T1: instruction ownership

```mermaid
flowchart LR
  Tree[Shipped skill directories] --> Install[Existing recursive update]
  Install --> Entry[Installed SKILL.md]
  Install --> Files[Installed reference files]
  Entry -->|selected mode| Files
  Entry -->|different Git common dirs| Store[Installed branch planning-repo reference]
  Tree --> Eval[Routing eval]
  Eval -->|same entry links| Files
```

### T4: routing and resolution

```mermaid
flowchart TD
  Entry[Read entry and hard rules] --> Root[For planning skills: resolve root and compare Git identities]
  Root -->|unresolved, no Git, or sibling worktree| Stop[Report and stop]
  Root -->|same worktree| Mode[Select mode and applicable conditions]
  Root -->|separate repository| Store[Read shared store reference]
  Store --> Mode
  Mode -->|required file cannot be read| Stop
  Mode -->|resolved files| Steps[Follow procedure]
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Routes and rules | Source skill entry | Release | Update replaces the installed skill directory | Source `SKILL.md` for the installed ref |
| Procedure and shared store guidance | Source reference file | Release | Same staged install as its entries | Source reference for the installed ref |
| Chosen mode, resolved root and read files | Agent running the skill | One activation | A new run or handoff reselects its mode; a resume rechecks current repo state | Current entry and OpenSpec/Git reads |
| Byte counts and path set | Eval invocation | One check | Recomputed from files; no cache or stored manifest | Shipped files under test |

## Failure & Visibility (FULL)

| Module | Failure | Recovery | Safe to retry? | Who sees it |
|---|---|---|---|---|
| Entry and installer | Required file missing or unreadable | Stop before its procedure, name file and reinstall from the same version; do not guess another path | Yes after installing; recheck current repo state | User |
| Planning resolution | Invalid declared store, no Git at root or wrong worktree | Report existing stop before writes; user fixes the root or aborts | Yes after correction | User |
| Eval | Malformed row, unknown or escaping target, orphan or byte excess | Name entry, mode or target and fail CI | Yes after correction | Contributor |

## Resource Bounds (FULL)

| Work | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Each Hard rules block | 4 KiB (4,096 bytes) | An equal size passes; excess fails the eval | None; check local files | New mode rules move with their procedure, not into the hard-rules block |
| Repo-local activation | PR ship and watch 42,000 bytes each; feedback 24,000; roadmap status 7,000; next 14,000; fresh finish 18,000 | Excess fails with entry, mode, file contributions and limit | None; count bytes, never elapsed time | Growth is constrained per activation; unrelated routes don't count |
| Table validation | Scan entries, rows and regular reference files once per check; unique files once per budget | A relative link resolving outside its allowed `references/` directory within one skills target (except the named shared sibling), a missing path or unreachable shipped reference fails | None | Linear in files, rows and input bytes; no recursive follow of prose links |

Measure UTF-8 bytes with LF so a Windows checkout does not change the result. Review D5 for the mode and condition selection rules and the allocation above for the baseline. Existing templates, rubric, description, brief and schema remain real rows: their conditions identify the calling steps rather than forcing reads on unrelated modes.

## Flow & State Gaps (FULL)

- Mode is selected before reading its procedure. A mode fallback or handoff names the destination mode in its skill. Retain existing heading anchors where they are used, or update the direct callers while keeping the route explicit.
- Route fresh finish when OpenSpec has just reported a successful archive and the archive edits still need committing. On re-entry, if the active directory is gone or OpenSpec reports an existing archive, use Resume to check fact A: the archived change path on the relevant branch or main (`skills/specwright-finish/SKILL.md:40-45`). Archive edits left uncommitted remain on the existing recovery path; merely finding a missing active directory is not proof of a committed archive. When a merged PR needs cleanup, follow the cleanup route. Keep the pre-archive gates before writes, and transport/identity guards on their existing write edges.
- A fresh checkout and a full update use the same staged directory copy. Keep references relative to the installed entry, not to the project root or the source checkout, so the read works from either install location.
- Group mode reads reconcile at entry, and store-backed task mode reads it at the same gates as before. If switching with known pending work, apply the existing task-mode split; no additional start-of-run command is introduced on the ordinary repo-local task path. The `Specwright-User-Task` trailer rule belongs to both modes and remains inline.
- Preserve the rendered routes, not just file existence: check pre-existing assertions against the relevant mode and compare the old and new procedures for handoffs, recovery paths, exact flags, gates and stop order.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Relative links and structural eval | Yes | Broken or unreachable paths otherwise surface only during workflow execution | A native routing mechanism with the same installed behavior and verified budgets |
| Inline root check plus shared store file | Yes | Guessing the root risks writes to the wrong worktree; loading the store path for everyone defeats the change | A shared always-loaded root result with the same error and worktree checks |
| Runtime loader, extra install target or routing cache | No | Direct file reads and the current installer suffice | A supported harness unable to read an installed relative reference |

## Risks / Trade-offs

- A guard can get lost in the move or loaded after its write. Preserve entry-only checks, run the affected mode eval modules, and review the touched handoffs before ship.
- A same-mode helper can go uncounted if the table labels it as a different activation. Record each companion file in the mode's routes and budget its applicable path, not just the first procedural file.
- Reference paths can differ across harness installs. Check the real staged and installed tree and keep the updater contract unchanged.

## ADRs

- **In force, constraining this change:** 0001 (copy-installed extension), 0006 (OpenSpec owns root resolution), 0039 (native staged install), 0040 and 0042 (direct, version- and interface-pinned `sw`).
- **To record during apply:** ADR 0053, the entry/routing contract and conditional installed planning reference. It changes no version or interface.
