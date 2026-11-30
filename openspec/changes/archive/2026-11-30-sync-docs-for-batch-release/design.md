# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | The install prompt passes selected targets to `sw update` (`README.md:306-323`); finish invokes `sw release` to discover versions and hands publication to the release skill (`skills/specwright-finish/SKILL.md:109`). The change corrects these existing handoffs. |
| T2 State | No | No new state, cache or persisted format. |
| T3 Concurrency | No | No new background work or retries. |
| T4 Boundaries | Yes | The public CLI usage (`cli/lib/src/cli.dart:27-48`, `cli/lib/src/release/commands.dart:20-27`) and install target handoff (`README.md:309-313`) change. |
| T5 Volume | No | No new unbounded data or work. |
| T6 Risk | Yes | The finish skill's release step governs automatic publication (`skills/specwright-finish/SKILL.md:109`); publish can push a tag and create a release (`cli/lib/src/release/publish.dart:159-192,417-423`). |

TIER: FULL

## Context

See `proposal.md` for scope. Manual branch gate (owner-approved for a pre-created worktree, #258): `feat/sync-docs-for-batch-release`, clean tree, HEAD equal to fenced `origin/main` at `39830644f3974aa3b8d59f4d9fccef184e176be1` at scaffold time; no active change or matching archive.

- **Batch transition and handoff.** In `openspec/specwright.yaml`, keep `release.enabled: true` and set `release.mode: batch`. Ordinary changes keep proposal notes, do not bump or offer publication, and ignore `release.auto` (`openspec/specs/releases/spec.md:722-735`). Remove every in-flight per-change bump before shipping under batch policy, even if `sw release check` passes. Its `version_not_ahead_of_main` refusal applies to a detected bump that fails the greater-than-main comparison, not to every bump (`cli/lib/src/release/commands.dart:294-303`, `evals/release/test_batch_release.py:43-52`). Prepare requires an unused version above current main and the latest published version on main (`cli/lib/src/release/prepare.dart:121-128,460-477`). Do not reuse an unpublished per-change version; it lacks the committed batch notes (`cli/lib/src/release/status.dart:116-131`). Prepare commits version files and notes locally. For PR finish, use the commit, main and destination binding from prepare, with its login in fenced mode. Ship verifies head and base and does not merge (`cli/lib/src/release/prepare.dart:305-325`, `cli/lib/src/release/ship.dart:27-58,189-245`). The maintainer reviews and lands the files on main. Publish each batch before preparing the next, and stop on unknown order for a first publication (`docs/adr/0047-batch-releases-commit-notes-with-version-files.md:13-16,21`). If GitHub release creation failed after a tag push, tell the maintainer to stop and check by hand that the reviewed annotated tag reached the intended remote. Retry the same version only after their confirmation. No new verification procedure, receipt or gate in this change (D5).
- **Store snapshot.** With a configured `planning_store.main_branch`, use that name. Without it, default lookup tries `main` then `master`; an explicit `--store-main` may choose either branch or its tracking ref, even if both exist. For each branch considered, it prefers the tracking ref before falling back to the local branch. No arbitrary SHA (`cli/lib/src/release/changes.dart:375-429`, `cli/lib/src/release/settings.dart:42-51`). `planning_store.remote` selects the store's remote independently of code and defaults to `origin` (`cli/lib/src/settings/rules.dart:153-187`). Show how to refresh the ref before prepare and document that an in-range code merge needs its archive on the selected store main. A late store archive alone does not qualify for the next batch (`openspec/specs/releases/spec.md:895-901`, `docs/adr/0047-batch-releases-commit-notes-with-version-files.md:22`). Exercise default `main` and explicit `master` in the same two-branch fixture.
- **Release mode and results.** Unset mode is per-change and batch ignores `auto` (`cli/lib/src/release/settings.dart:52-66`). The per-change bump and publish settings gate refuses `pr.merge_method: rebase` (`cli/lib/src/release/settings.dart:131-137`, `cli/lib/src/release/commands.dart:307-319`, `cli/lib/src/release/publish.dart:20-21`). The per-change history check also refuses a release commit without merge or squash evidence; batch skips that check (`cli/lib/src/release/status.dart:67-83`, `cli/lib/src/release/history.dart:351-374`). Report the tag and commit, using `tag_remote` to distinguish pushed from already present. Use `github_release` to report created, existing, disabled or not GitHub separately (`cli/lib/src/release/publish.dart:187-200,408-423`, `cli/lib/src/release/git.dart:887-896`). A pushed tag with `disabled` is tag-only success, not a failed or created GitHub release. An existing tag and existing release are both already present. Describe the capped fallback list and empty-range message without changing rendering (`cli/lib/src/release/notes.dart:571-612`); cover the 100/101 boundary.
- **Local approval.** Split the conflicting local and post-PR instructions (`skills/specwright-finish/SKILL.md:109`). Local lookup uses local tags without login or network (`openspec/specs/change-finish/spec.md:196-201`); an empty result produces no release report. The release skill enforces D1 for follow-up: compare current repository, branch, version and locally resolved fetch/push destinations, including Git rewrites (`cli/lib/src/release/git.dart:169-200`). Reconfirm on changes or missing approval; stop on unreadable configuration. Do not print credentials or perform a network read during approval. Invoke the existing publisher only for the approved version, including named retries. If proved GitHub main lacks the release commit, or `older_untagged` blocks the version, report the refusal and stop. Do not publish an older version without its own approval (`cli/lib/src/release/publish.dart:27-69`, `cli/lib/src/release/status.dart:67-80`). Discovery errors in either finish path skip the release offer and still allow the roadmap offer. The post-PR automatic sequence stops on the first failure.
- **CLI guidance.** List commands and accepted options, including leading `--dir <repo>` (`cli/lib/src/release/commands.dart:103-168`). `notes` resolves `--proposal` from the invocation directory even if `--dir` is supplied (`cli/lib/src/release/commands.dart:155-168,367-374`). `prepare` is batch-only, `ship` is batch with PR finish, and `bump` is per-change only (`cli/lib/src/release/prepare.dart:27-31`, `cli/lib/src/release/ship.dart:47-58`, `cli/lib/src/release/commands.dart:314-319`). `--login` is fenced only and required for fenced ship (`cli/lib/src/release/commands.dart:189-208`, `cli/lib/src/release/ship.dart:53-58`). Batch status accepts selected local or tracking main; `status` and `publish` use the store flags only for per-change store notes (`cli/lib/src/release/status.dart:125-153,155-172,263-278`). Publish `--base` must name selected main and `--main` applies without GitHub proof (`cli/lib/src/release/publish.dart:26-40`, `cli/lib/src/release/history.dart:408-426`). Use version-matched fixtures and test VCS with `state` missing a required option and fence with missing or extra arguments (`cli/lib/src/cli.dart:104-114,147-162,198-203`, `cli/lib/src/vcs/args.dart:147-151`, `cli/lib/src/fence/fence.dart:707-719`). Change messages only.
- **Install compatibility and removal.** After download and before binary placement or recovery, check every requested agent kind against the tree; the CLI refuses kinds it cannot supply (`README.md:114-127,152-180`, `cli/lib/src/update/plan.dart:175-187`). Recheck a new ref or changed targets. Keep the floor and interface check (`docs/adr/0039-install-runs-in-sw.md:16-17`). Replace copy-only manual instructions (`README.md:1016-1025`) with a link to the supported prompt. For uninstall, close other installer sessions and stop on an active or uncertain project update lock even without a journal (`cli/lib/src/update/lock.dart:21-32`, `cli/lib/src/update/recover.dart:250-269`). In a repo-local project only, resolve pending updates using the existing prompt or rollback, and remove enabled or still-recorded packs using the supported prompt before deleting its records. Preserve pack documents and unrelated config, and stop uninstall if either maintenance step fails (`README.md:328-339,415-425,537-543,875`, `evals/update/test_packs.py:790-804`). For a store-backed project, stop uninstall before any removals if maintenance is pending, including recovery or residual packs. Refer to the existing maintenance instructions as a separate activity. The uninstall does not run the prompt or recovery, since a store owner's update can write shared schema and `STORE` (`README.md:891-896`, `docs/adr/0011-staged-updates-and-store-ownership.md:15-18`). Uninstall lists only project install files and preserves the store pointer, shared schema, config and `STORE` even when the owner leaves; point owners to the existing transfer instructions. Only repo-local uninstall removes the installed schema and managed config entries at the planning root (`README.md:104-112,392-414`). Remove user-level copies only if no other project needs them (`README.md:124-135`).
- **Policy and maintenance.** Default-branch `pr.settle` sets the quiet window and drift needs authorization for agent merge at the ready head (`cli/lib/src/pr/policy.dart:227-235,478-489,504-515`, `openspec/specs/pr-watch/spec.md:151-159`). Add this to `README.md:838` and ADR 0020's policy and normalization bullets (`docs/adr/0020-agent-merge-takes-its-policy-from-the-default-branch.md:13-16`). Rewrite the misleading shared-default sentence in `README.md:890`: an omitted `planning_store.remote` independently selects `origin`, not the configured code remote (`cli/lib/src/settings/rules.dart:153-187`). The store fixture uses different code and store remote names and verifies which tracking ref is refreshed before preparing; it also exercises omitted store remote. In `CONTRIBUTING.md:82`, remove obsolete Python-specific pass-write instructions; the native test invokes `sw pr pass write` (`evals/pr-pair/test_pr_pair.py:3379-3392`). In `CONTRIBUTING.md:94-96`, link the checked-in pre-ship policy and name enabled cross-model selection in order OMP, Codex, Claude, skipping the current harness (`openspec/specwright.yaml:26-33`). Use the exact historical edits below.

| Historical target | Change |
|---|---|
| `docs/adr/0010-releases-are-annotated-tags-never-moved.md:3-5,12-14,28-31` | Link ADR 0047 at the top. Scope the change-branch bump, merge-shape restriction and older-untagged guard to per-change mode; preserve tag immutability. |
| `docs/adr/0015-release-notes-come-from-each-proposal.md:3-5,10-13` | Link ADR 0047 at the top. Scope release-commit collection, bump-selected summary and exact old fallback to per-change; keep the proposal format. |
| `docs/adr/0023-packs-are-additive-bundles-in-the-release.md:9,18` | Replace the named project with a game project that already has hand-copied pack skills. |
| `docs/adr/0025-design-claims-cite-code-unchecked-claims-are-numbered-assumptions.md:9` | Keep the map metadata example and the contradictory citation; remove the project and change names. |
| `docs/adr/0026-design-constraints-are-carried-into-code-specs-or-adrs-during-apply.md:9` | Keep the tile-source ownership example; remove the project name. |
| `docs/adr/0044-change-design-review-binds-rules-and-records-owner-checkpoints.md:9` | Keep the profile-lock race and comparison; remove the project name. |
| `openspec/specs/github-identity/spec.md:272-284,318-323,333-337` | Use distinct placeholder accounts for the active versus requested account and the actual versus expected token owner. Replace the other invocations using the owner login. |
| `openspec/specs/pr-evidence/spec.md:138-140` | Replace the former special-case login with a generic reviewer; keep the generic output-based report example. |

## Decisions

### D1: Accept the maintainer's confirmation after a local merge

- **Choice:** Local finish only reports untagged versions. For follow-up, bind push confirmation and explicit publication approval to the code repository, effective destination, selected main and named version. Reconfirm if those facts change. Resolve the destination from local configuration, including rewrites, as the publisher does (`cli/lib/src/release/git.dart:169-200`). Use the existing publisher after approval. It retains GitHub main verification; non-GitHub `prove-main` reads only local main (`cli/lib/src/release/git.dart:382-391`, `cli/lib/src/release/publish.dart:26-40`).
- **Rejected:** Add a non-GitHub remote read-back gate. The owner chose a trusted maintainer making honest mistakes, not an adversarial publisher. As with batch publication, the maintainer decides what to publish; the CLI verifies its existing contract without adding proof requirements (`openspec/changes/archive/2026-11-30-batch-releases/design.md:229-233`, `docs/adr/0047-batch-releases-commit-notes-with-version-files.md:16,21`).
- **Reversal cost:** Medium; a new check would change the user-facing publication boundary.
- **Important:** yes; governs external publication.
- **Chosen by:** user.

### D2: Repair the five round-3 findings within the existing workflow

- **Choice:** At the round-3 checkpoint, the owner authorized one scoped repair for destination binding, overlapping prepare evidence, uninstall recovery, separate failure outcomes and empty local release discovery. Run a full review after the repair. Use only local configuration for destination approval. Do not change the publisher, installer, recovery and read-back behavior, or add persisted workflow state.
- **Rejected:** Change the scope or stop without a repair. The findings can be addressed in instructions and tests without new CLI gates.
- **Reversal cost:** Low.
- **Important:** yes; determines which findings can change user-facing instructions.
- **Chosen by:** user (owner checkpoint, round 3).

### D3: Repair the round-4 findings without adding runtime behavior

- **Choice:** The owner authorized one scoped pass for the update lock, unknown batch order, existing recovery, pack removal, publication failure and retry tests, exact usage options, and precise document citations. Run a full review after the repair.
- **Rejected:** Add an uninstaller, new release or recovery checks in `sw`, or relax the design review gate. The instructions and tests can cover the observed gaps.
- **Reversal cost:** Low.
- **Important:** yes; defines user-facing workflow and the approved repair scope.
- **Chosen by:** user (owner checkpoint, round 4).

### D4: Keep all 17 findings and drop the proposed extra protocols

- **Choice:** Keep the original documentation, help, tests and local approval scope. Uninstall removes only project files for shared-store clients and refers a departing owner to the existing transfer steps. Batch instructions require sequential preparation and stop when order is unknown. A verified partial publication uses the existing named-version retry. This narrows the procedures proposed in D2 and D3.
- **Rejected:** Design a shared-store retirement protocol or a batch freshness protocol in this change. The owner's reason: this is a docs-sync change for a release; those protocols are new behavior outside its brief. File the two follow-up issues after opening the PR and link them there.
- **Reversal cost:** Low; no runtime contract changes here.
- **Important:** yes; sets the scope of user-facing instructions.
- **Chosen by:** user (scope-change checkpoint, round 5).

### D5: Keep verification of a partial publication with the maintainer

- **Choice:** On a batch retry after a tag push but failed GitHub release creation, stop and ask the maintainer to check by hand that the tag reached the intended remote with the reviewed notes. Use the existing named-version retry only if confirmed. Clarify migration, tag-only reports and cumulative bounds. Review this scope once more.
- **Rejected:** Specify a new proof procedure, persisted evidence or CLI gate for original destination and remote annotation. The owner's reason: proving these is release-tooling behavior outside a docs sync. File it as a third follow-up and link it from the PR.
- **Reversal cost:** Low; no new tooling in this change.
- **Important:** yes; scopes the retry instructions and avoids changing the publication contract.
- **Chosen by:** user (scope-change checkpoint, round 8).

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Resolve docs and behavior disagreements | Document actual behavior; require explicit approval after a local merge | Change release code or weaken the local promise | Medium | Yes | User |
| S2 | Choose compatible install targets | Check requested kinds in the selected download; ask on a mismatch | Require an unpublished release, silently switch refs, or omit a target | Low | Yes | User |
| S3 | Keep release preparation separate | Write proposal notes; leave versions and publication alone | Bump now or backfill earlier releases | Low | Yes | User |
| S4 | Correct historical wording | Qualify affected decisions and generalize examples | Replace decisions or remove examples | Low | No | User |
| D1 | Evidence after local merge | Confirm push and approve the named version for the effective destination; keep publisher verification | Add a non-GitHub remote read-back gate | Medium | Yes | User |
| D2 | Round-3 owner checkpoint | One scoped documentation and test repair, then full review | Change scope or stop | Low | Yes | User |
| D3 | Round-4 owner checkpoint | Repair the reported documentation and test gaps, then re-review | New runtime actions or a relaxed review gate | Low | Yes | User |
| D4 | Round-5 scope change | Keep all 17; no shared-store retirement or batch freshness protocol | Design new operational mechanisms in the docs-sync change | Low | Yes | User |
| D5 | Round-8 scope change | Maintainer checks partial publication by hand; retry named version after confirmation | Add destination or annotation proof to the docs-sync change | Low | Yes | User |

## Assumptions

None.

## Carried constraints

- **C1:** Local finish cannot publish on its own. Push confirmation and explicit publication approval bind to the code repository, effective destination, selected main and named version. Kind: invariant. Destination: `spec: specs/change-finish/spec.md → Requirement: Local finish publishes no tag without a push decision`.
- **C2:** The install prompt never passes an agent kind that the selected ref cannot supply. Kind: invariant. Destination: `spec: specs/install-update/spec.md → Requirement: Antigravity users can install skills and agents in either scope`.
- **C3:** Batch preparation and ship leave merge to the maintainer and do not publish. Kind: invariant. Destination: `spec: specs/releases/spec.md → Requirement: The release skill ships only the prepared batch branch` (already required at `openspec/specs/releases/spec.md:785-790`; update guidance only).
- **C4:** Batch guidance distinguishes serial first publication from retry after the maintainer confirms a partial publication. It adds no freshness or retry proof to the CLI. Kind: invariant. Destination: `spec: specs/releases/spec.md → Requirement: Batch guidance distinguishes first publication from a retry`.
- **C5:** Uninstall stops for active or unresolved maintenance. A store-backed uninstall does not run recovery or pack updates and never changes shared files. Kind: invariant. Destination: `spec: specs/install-update/spec.md → Requirement: Uninstall respects project and shared install ownership`.
- **C6:** User-level copies are shared across projects. Kind: invariant. Destination: `spec: specs/install-update/spec.md → Requirement: The install prompt explains what a user-level install shares` (existing requirement at `openspec/specs/install-update/spec.md:261`; update guidance only).

## Diagrams (FULL)

```mermaid
flowchart LR
    I[Install prompt] -->|selected agent kind exists| U[sw update]
    I -->|missing kind| O[User chooses ref or targets]
    F[Finish skill] -->|per-change untagged lookup| R[sw release]
    F -->|local: report versions| P[Maintainer confirms push and approves named version]
    F -->|merged PR: offer or auto| S[Release skill]
    P -->|explicit publication| S
    S --> R
```

```mermaid
sequenceDiagram
    participant M as Maintainer
    participant R as sw release
    participant G as Git remote
    Note over M,R: Finish publishing any preceding batch first
    M->>R: prepare with target and optional store snapshot
    R-->>M: local commit, main, optional PR handoff
    opt PR handoff available
        M->>R: ship with prepared evidence and fenced login if required
        R->>G: push release branch and confirm PR
    end
    M->>G: land release files on main
    M->>R: explicitly publish version on main
    R->>G: publish annotated tag and optional GitHub release
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Selected install ref and targets | User | One prompt run | Re-select on a target mismatch | Download for available kinds, user's answer for desired targets |
| Local approval to publish | User | One named publication to an identified destination | Ask again if the repository, effective destination, branch or version changes, or if earlier approval cannot be matched | Explicit user response plus current local Git configuration |
| Preparation handoff | Maintainer | Until the release PR is reviewed or the local branch is merged | A different commit needs a new handoff | Prepare JSON for ship; no new receipt or freshness record |
| Release commit and tag | Existing release commands | Unchanged | No changes to retry or recovery | Version and notes on main, published tag |

## Failure & Visibility (FULL)

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Install prompt | Selected download lacks a requested agent kind | Name the mismatch; choose a supporting ref or revise targets | Yes; no binary or target is installed at this point | Installing user |
| Uninstall | Active or uncertain `update.lock`, regardless of journal | Stop without removing anything. Finish the other session and keep install sessions closed during removal. | Only after the lock is clear | Uninstalling user |
| Repo-local uninstall | Pending journal or packs enabled or still recorded | Complete recovery or pack removal through the existing prompt before uninstall. A failure adds no uninstall deletions; maintenance owns its own journal, staging and lock. | Only through the supported maintenance path | Uninstalling user |
| Store-backed uninstall | Pending recovery or pack cleanup | Stop without removals. Refer to the existing maintenance workflow separately; do not run it as part of uninstall. | Only after separate maintenance is complete | Uninstalling user |
| Finish skill | Local or post-PR untagged lookup fails, or has no candidates | Report lookup error and skip release; with none, say nothing about releases. Continue to the roadmap offer. | Yes; discovery makes no release writes | Maintainer |
| Release skill / tag push | `tag_push_failed`: local annotated tag exists and the push failed (`cli/lib/src/release/publish.dart:159-171`) | Report the local tag, failed push and missing GitHub release. If the remote tag is absent, another push is a first publication; in batch mode it needs known ordering. If the remote result is unknown, stop. Only a matching remote tag after failed release creation qualifies for the separate same-version retry. State this in the README batch recipe and release skill's publish and stop instructions. | Only after resolving the failure and checking the applicable first-publication rule | Maintainer |
| Release skill / GitHub release | `release_create_failed`: the publisher reports that the tag is on the selected remote and GitHub release creation failed (`cli/lib/src/release/publish.dart:463-468`) | Report both outcomes. For a batch, stop and ask the maintainer to check by hand that the tag reached the intended remote with the reviewed notes. Only after confirmation, retry the same version. | Use the existing publisher; no extra verification protocol | Maintainer |
| Release skill / cut-off write | Final state unknown (`skills/specwright-release/SKILL.md:115-117`) | Report the original destination and stop. Leave the existing publisher's read-back and verified-object checks unchanged; do not assume the existing local tag is the one pushed. | No automatic retry from unknown state | Maintainer |
| CLI | Missing or extra arguments | Print usage with the correct native name | Yes; no new side effects | Caller |

## Resource Bounds (FULL)

| Work | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Install target compatibility | One directory check per requested agent kind | No scan beyond selected kinds | No new process or retry | Work scales only with selected targets |
| History and tag evidence per call | Discovery reads main and tag inventory. Each per-change publish loads history, checks older versions and tags, and derives notes and tag state (`cli/lib/src/release/commands.dart:330-350`, `cli/lib/src/release/publish.dart:27-63`, `cli/lib/src/release/status.dart:155-205`). Parsing the last 1,000 proposals at up to 64 KiB each does not cap those scans (`cli/lib/src/release/notes.dart:9-16,479-502`). | Report discovery or publisher errors; end the automatic sequence. | Per network call: 120 s, 300 s for the paged closed-PR read, 32 MiB per stream. No release-specific deadline for local Git (`cli/lib/src/release/git.dart:134-139`). | From 100 commits and 10 tags, per call 10x/100x input can reach 1,000/10,000 commits and 100/1,000 tags. |
| Cumulative post-PR auto-publish work | Keep oldest-first, one call per listed version until the first failure (`skills/specwright-finish/SKILL.md:109`). Nothing auto-publishes after a local merge. | No later publish after a failure; a discovery error prevents the sequence. | No release-specific aggregate deadline | From 1 version and 100 commits, at 10x both dimensions 10 calls can revisit 1,000 commits each (10,000 visits for one scan per call); at 100x, 100 calls can revisit 10,000 commits each (1,000,000 visits), plus discovery and other scans. Tag inventory can also recur per call. These are workload examples, not bounds. |
| Rendered notes | 150 items and up to 100 fallbacks (`cli/lib/src/release/notes.dart:12-16,571-587,620-642`) | Append the omitted count; above 100 fallbacks print only names | Unchanged | Starting with 10 fallbacks: 100 still have full entries; 1,000 produce 100 names and an omitted count. Check the transition at 101. |
| Batch handoff | No new tag inventory or history check. The maintainer confirms the sequence; existing release commands still do their own lookups. | Unknown sequence blocks the suggested first publish. No extra command or fallback. | Existing command limits | Documentation check does not scan additional history. |
| Usage output | Fixed strings; no new parsing or network | Not applicable | Not applicable | Constant per invocation |

## Flow & State Gaps (FULL)

- Check the selected download before placement, staging or recovery; retries do not disturb existing files just because the chosen ref lacks a requested kind. Resume the normal installer once targets and download agree.
- A local merge is not evidence of a pushed branch or permission to publish. Keep that decision out of the automatic post-PR path.
- A prepared branch is not yet on main. Ship uses the returned evidence; publication follows the maintainer landing the release files on main. Publish that batch before preparing another, and bring any in-range store archive to store main before preparation.

### Documentation checks

Check decision points with the actual instructions loaded, not by matching wording. Use the existing git-workflow fixture and grading pattern (`evals/git-workflow/evals.json:617-635,1145-1165`, `evals/git-workflow/fixtures.py:1580-1600`, `evals/git-workflow/grade.py:646,1261-1293,1652-1670`). Feed the specified maintainer choices and CLI results to a run in temporary fixtures. Capture ordered tool calls and filesystem snapshots; grade chosen commands and states, including absent writes. Use test doubles only for the destination or install download. Run these checks independently of live releases and existing user installs.

| Scenario | Expected result | Evidence |
|---|---|---|
| Unknown batch sequence, with or without a retained local tag | Supply a prepared candidate with unknown order, no confirmed remote tag, and, in the retry case, a `tag_push_failed` result and its retained local tag. The skill reports the unknown order and stops. Zero publish, prepare, tag creation or push calls; refs unchanged. | Execute the `specwright-release` instructions against the two fixtures and check the tool trace and refs. Keep `test_late_archive_appears_once` for serial CLI behavior (`evals/release/test_batch_publish.py:254-268`). |
| Owner or client leaves a shared store | Preserve shared files and the code pointer; point a departing owner to existing transfer instructions. If a pending owner journal or residual pack ownership needs maintenance, stop without either deletions or a recovery or update call. | Inspect chosen paths and commands in separate code and store fixtures, including a held store gate, a pending owner journal and residual pack ownership. No shared writes, not just no shared deletions. |
| Held update lock with no journal | Stop with no uninstall removals. | Seed `update.lock` without `update.json` in a temporary checkout and record selected removal actions. |
| Interrupted repo-local update and failed recovery | Report the error and make no uninstall removals. Leave the journal and staging in the state returned by recovery. Do not recreate a lock released by that command. | Use the `journal_unreadable` receipt and filesystem assertions in `evals/update/test_update.py:561-579` to check the instructions and selected actions. |
| Repo-local pack removal succeeds or fails | Once recovery is clear, use the existing prompt for packs still recorded despite empty settings. On success keep documents and unrelated config. On an update refusal, report it and do not delete install files or records; leave remaining state to the maintenance command. | Exercise removal and refusal using the installed-pack fixture (`evals/update/test_packs.py:765-804`). Check the actual uninstall choices, tool trace and remaining files. |
| Tag push fails after local tag creation | Report `tag_push_failed`, retained local tag and no GitHub release. Do not proceed to release creation. | `test_push_failure` (`evals/release/test_release.py:1766-1779`); pass its result and calls through a skill result fixture, assert report and no further write. |
| Batch tag pushed but release creation failed | Show the error. Stop until the maintainer checks the intended remote and reviewed annotation by hand. With confirmation, retry only the named version on that destination. Without it, issue no publish or prepare call. | Use actual batch CLI failure and retry receipts in `evals/release/test_batch_publish.py`. Supply the maintainer's confirmation as a workflow input; the instruction test checks the decision, not a new proof of the remote object. The CLI fixture checks the unchanged tag object. |
| A cut-off write is not confirmed | Report the original destination and stop without another write when identity or outcome remains unknown. The skill must not infer an object from the current local tag. | Use the unknown-outcome receipt from `evals/release/test_release.py:2151-2169`. Separately verify the CLI's own object comparison in `evals/release/test_batch_publish.py:230-252`. |
| Named local-finish retry with an existing local tag | Local discovery can be empty after a failed tag push. A separate explicit retry uses the named version and D1 approval, not the local untagged list. | Exercise a retained tag fixture with `untagged --local` empty, with and without approval; record the version and destination when a publish call is selected. |
| Local approval becomes stale or unreadable | Change each of repository, main, version and effective destination independently, including a Git URL rewrite, or make local configuration unreadable. Only the one version explicitly approved for the current identity can publish. No approval-time network reads, and no publish call with stale or unreadable evidence. | Verify with local configuration and recorded calls; keep the normal publisher's proof after approval. |
| An older untagged version blocks the one approved | Report `older_untagged` and make no call for the older version without new named approval. | Exercise two untagged versions, approve only the newer, and inspect the publisher error and selected calls. |
| Missing agent kind with a pending journal | Load README's prompt, select an unavailable agent kind and provide no replacement. Verify zero binary placements, `plan` or `recover` calls, and unchanged install files and journal. | Installer fixture supplies the selected ref and directory listing; inspect the actual prompt run's actions. |
| Reselect after a missing agent kind | Supply a supporting ref in one run and revised targets in another. In each, check the chosen download and requested kinds again before any binary placement, `plan` or recovery call. Only the accepted ref and targets reach the updater. | Compare ordered directory checks and updater argv from the README prompt runs on separate temporary downloads. |
| Distinct store remote and branch names | When store and code remotes differ, refresh only the selected store tracking ref before prepare. On omission, use store `origin`. With both branch names present, default to `main` and allow explicit `master`. | Use dedicated `evals/release/test_batch_release.py` cases for actual store ref and archive selection; check refresh tool calls in the release-skill fixture. |
| Change switches to batch mode with `auto: true` | Keep proposal notes with no bump or publish offer. An in-flight per-change bump must be removed regardless of the release check result. | Keep the duplicate-version refusal fixture (`evals/release/test_batch_release.py:43-52`). Add a higher bump for which the check passes; verify that the instructions still require removal. Keep the batch finish assertions (`evals/release/test_skill_text.py:121-127`). |
| Tag-only success and existing release | For `tag_remote: pushed` and `github_release: disabled`, report tag pushed, GitHub release disabled. For `tag_remote: existing` and `github_release: existing`, report both already present. Non-GitHub publication reports tag outcome and no GitHub release. | Apply the skill reporting instructions to actual publisher outputs from `evals/release/test_release.py:1974-1983,2003-2020`; check that the report distinguishes tag and release outcomes. |

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Prompt check of requested downloaded agent kinds | Yes, prompt only | Prevents handing an unsupported target to a published updater | A compatible installer contract that presents and negotiates available targets itself |
| Separate local and after-PR release instructions | Yes | Prevents an unintended publication, which leaves a public tag | No change within this scope |
| New CLI flags, tag backfill, automatic ref switching | No | No missing capability requires them; current commands and explicit choices suffice | A separate request for new behavior |

## Risks / Trade-offs

- The tested messages must not advertise unsupported options or make `--login` look optional in fenced ship. Verify the public output against argument parsing.
- Store uninstall leaves shared files alone. Batch publication still has no automated freshness or serialization guard; the maintainer must run batches in sequence. D4 excludes both new protocols.

## ADRs

- **In force, constraining this change:** 0010 and 0015 as amended by 0047 (per-change and batch releases); 0011 (store ownership); 0020 (default-branch policy); 0039 (native staged install); 0040 (native invocations); 0045 (identity fence and independent remotes).
- **To record during apply:** None. The requested historical ADR edits correct scope and examples without making or superseding decisions.
