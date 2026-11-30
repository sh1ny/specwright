# Batch release design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | Release dispatch calls VCS to create a branch and commit files, and the publication path consumes the merged notes. The existing backend dispatch is in `cli/lib/src/commands/vcs.dart:95-120`. |
| T2 State | Yes | An uncommitted preparation, a prepared release branch, a batch on main and a published tag are distinct Git states. |
| T3 Concurrency | Yes | Main can move after preparation, and a push can outlive an interrupted publish command. |
| T4 Boundaries | Yes | New setting, subcommand and committed notes format. |
| T5 Volume | Yes | Untagged history and archive count grow independently of task count. Existing code materializes a first-parent range and archive addition list (`cli/lib/src/release/changes.dart:40-69,157-183`). |
| T6 Risk | Yes | Publishing an annotated release at the wrong commit or with unreviewed notes creates history that cannot be moved (ADR 0010). |

TIER: FULL

## Context

See `proposal.md` for the scope and the manual branch gate.

- The schema puts a bump in the last task group when releases are enabled (`schemas/specwright/schema.yaml:731-738`). The commit instructions already validate edits to a proposal's release notes on both local and store-backed changes (`skills/specwright-commit/SKILL.md:39`).
- Release dispatch reads and checks settings before starting repository Git reads where it can identify the checkout (`cli/lib/src/release/commands.dart:161-176`). `notes` has a separate, settings-free path (`cli/lib/src/release/commands.dart:146-152`).
- Publication proves main and applies the older-untagged check before deriving status (`cli/lib/src/release/publish.dart:23-50`). Status finds the first main commit carrying the version (`cli/lib/src/release/status.dart:63-79`) and checks its version files (`cli/lib/src/release/status.dart:100-109`). Git writes the tag with verbatim cleanup (`cli/lib/src/release/git.dart:649-657`).
- Status uses both local and published tags for the per-change range (`cli/lib/src/release/status.dart:110-113`). The release Git adapter distinguishes published tag names from local-only tags and can read a selected remote tag's peeled commit (`cli/lib/src/release/git.dart:555-627`). Archive lookup already orders additions on code main and can instead filter a planning store's archives by code-merge proof (`cli/lib/src/release/changes.dart:154-183,321-391`).
- Version rewrite planning checks UTF-8 and rejects overlapping captures before writing (`cli/lib/src/release/versions.dart:400-432`). The writer replaces files individually and reports any partial completion (`cli/lib/src/release/versions.dart:443-476`). Project command dispatch checks the installation stamp, not the primary file being bumped (`cli/lib/src/entry/project_version.dart:31-39,102-115`).
- Finish, watch, and roadmap close each offer per-change publication on their own path (`skills/specwright-finish/SKILL.md:109`, `skills/specwright-pr/SKILL.md:193`, `skills/specwright-roadmap/SKILL.md:91-96`).
- Git branches from the checkout and commits named paths (`cli/lib/src/vcs/git_backend.dart:411-475`); jj creates its bookmark at `@-` and advances it after commit (`cli/lib/src/vcs/jj_backend.dart:1006-1013,1022-1075`). GitButler checks its target on branch creation and commits to a named branch (`cli/lib/src/vcs/gitbutler_backend.dart:422-465,522-674`).

## Decisions

### D1: Keep pre-existing release settings compatible

- **Choice:** Keep `release.enabled` as the opt-in. Add `release.mode: per-change | batch` with `per-change` as the default. Read `release.auto` only for per-change workflows. An unknown mode is `bad_settings` for commands that read release settings.
- **Rejected:** A separate `release.batch` switch. An explicit mode names which workflow owns the bump and publish offer.
- **Reversal cost:** medium. Install/update and existing `specwright.yaml` files will use the key.
- **Important:** yes, a new configuration key and a default users rely on.
- **Chosen by:** user

### D2: Use the notes reviewed in the release PR

- **Choice:** `sw release prepare --to V` creates `release/vV` at current main and commits the version files plus `release-notes/vV.md` in one `chore(release): vV` commit. The release skill can open a PR but does not merge. A project's maintainer can instead merge locally. The committed notes body is the changelog entry and becomes the tag annotation; a separate Markdown comment records the captured main commit.
- **Rejected:** Recompute notes at publish time. Those notes could differ from the notes approved in the release PR.
- **Reversal cost:** high. The committed file format and tag bodies outlive this workflow run.
- **Important:** yes, the decision binds the release PR, its committed format and public publication behavior.
- **Chosen by:** user

Review the notes in the release PR when there is one. The notes describe the archive snapshot taken at preparation, not anything that landed while the branch was open.

### D3: Keep the install prompt usable between published releases

- **Choice:** A prompt change alone does not require a release. The prompt on main must work with the latest published release and be safe to rerun over existing installs. If it needs unreleased CLI behavior or assets, keep it compatible with both versions or publish the supporting release before merging it.
- **Rejected:** Cut a batch for each install-prompt change, including one that works with the current release. That puts the release cadence back under each change without protecting readers of main before assets are published.
- **Reversal cost:** medium. The contribution policy affects which prompt changes can merge before release.
- **Important:** yes, the safety and timing rule is visible to contributors and anyone installing from main.
- **Chosen by:** user

### D4: Validate the release commit, not how it reached main

- **Choice:** Trust the maintainer who invokes publish. Select the version commit from main using the existing destination checks, verify its configured version files and use its committed notes. Do not query for PR merge evidence, require GitHub, require a particular commit shape, compare the release's first parent to the preparation base, or coordinate publishers across checkouts. Keep the existing tag conflict and no-move rules. Run batches one at a time so each preparation starts from the intended previous published tag.
- **Rejected:** Make GitHub PR evidence, freshness proof or a shared publication lock a prerequisite to tagging. These would reject intentional local releases or impose a new cross-repository protocol. The maintainer already decides what to publish.
- **Reversal cost:** medium. This decision sets the scope of validation for the public publish command.
- **Important:** yes, it changes which projects and commits can publish a batch.
- **Chosen by:** user

### D5: Compare a cut-off push to the verified tag object

- **Choice:** A batch publish binds the verified tag object and body before pushing. If the push is cut off, compare the remote object to that same ID. Use the same body for the release.
- **Rejected:** Resolve the local tag name again after a timeout. A changed local ref could make a completed push look unsuccessful.
- **Reversal cost:** medium. A bad comparison can prevent recovery of a published release.
- **Important:** yes, this defines what a publisher reports and does after a partially observed write.
- **Chosen by:** user

### D6: Start a following batch after the last prepared main

- **Choice:** Record the main commit captured by `prepare` in the notes file. Read that commit from the preceding published batch's notes when selecting the next range. If the preceding release has no batch notes file, start after its tag commit. With no qualifying tag, start at the beginning of main.
- **Rejected:** Always start after the previous tag. A change archived after preparation but before the release branch merges would be missing from both batches.
- **Reversal cost:** high. Every published batch can anchor a later batch from its committed notes file.
- **Important:** yes, this defines the persistent notes format and what the next release contains.
- **Chosen by:** user

### D7: Accept round 5 once the four contract edits land

- **Choice:** The owner accepted the `APPROVE_WITH_CHANGES` result after the author applied the four listed corrections. There was no further design round; full pre-ship review still applied.
- **Rejected:** Run another design review round after the four contract edits.
- **Reversal cost:** low; the round 5 verdict and required edits remain in the review record.
- **Important:** yes, this clears the gate for apply.
- **Chosen by:** user

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope of #255 | Link it and fix the batch range only | Change per-change recovery | medium | yes | user |
| S2 | This change's release | Skip the bump, tag and release | Publish under the paused workflow | high | yes | user |
| S3 | Roadmap placement | Off-milestone, ahead of remaining M9/M10 work | Add to a milestone or wait | low | yes | user |
| D1 | Mode setting | `release.mode`, default `per-change` | `release.batch` boolean | medium | yes | user |
| D2 | Authority for notes | Review and merge the file before publishing it | Recompute notes when publishing | high | yes | user |
| D3 | Install-prompt policy | Keep main compatible between releases | Publish after every prompt change | medium | yes | user |
| D4 | Publication evidence | Main version commit, agreeing files and committed notes | Mandatory PR proof, freshness proof or cross-checkout lock | medium | yes | user |
| D5 | Tag push read-back | Compare to the pre-push verified tag object | Resolve the local tag again | medium | yes | user |
| D6 | Next batch range | Start after the prior batch's recorded main; use the tag for older releases without a notes file | Always start after the tag | high | yes | user |
| D7 | Design checkpoint | Owner accepts the four round 5 changes as applied; full pre-ship review stays | Another design review round | low | yes | user |

## Assumptions

None.

## Carried constraints

- **C1:** An unset `release.mode` keeps the existing workflow. Batch mode has no automatic release. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: Release timing is configurable.
- **C2:** A batch commits only the version rewrites and notes. Before reporting readiness, check the named tip for the captured base as sole parent, the promised subject, exact paths and blob contents, unchanged version-file modes and a regular notes entry. Preparation never publishes. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: A batch is prepared on its own branch.
- **C3:** An untagged bump is not a boundary for a following batch. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: A batch collects archives across unpublished versions.
- **C4:** Only the notes committed at the release commit supply a new annotation. Publication needs no PR evidence or hosting-specific merge shape. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: Batch publication uses committed release notes.
- **C5:** A per-change release still reads its archive at its version commit. This change does not close the late-archive case in #255. Kind: deliberate gap. Destination: spec: specs/releases/spec.md → Requirement: Notes list the changes merged since the previous release.
- **C6:** Only a batch's release PR, not every change PR, holds generated changelog text. The explicit batch path is the only change to ADRs 0010 and 0015. Kind: invariant. Destination: ADR 0047.
- **C7:** The install prompt on main must work with the newest published release and remain safe to rerun over existing installs. Kind: invariant. Destination: ADR 0047.
- **C8:** A failed preparation names any branch it left and never resets, force-pushes or deletes refs. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: A batch is prepared on its own branch.
- **C9:** Use a regular UTF-8 notes blob at most 1 MiB with the exact preparation comment, one blank separator line, and a body containing non-whitespace text and a single terminal LF. Publish compares existing tag annotations to that exact body and carries the verified object and body through push and release creation. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: Batch publication uses committed release notes.
- **C10:** The maintainer runs batches sequentially. Publication does not enforce freshness when main or an earlier tag moves after preparation, and does not coordinate across checkouts. Kind: rejected alternative. Destination: ADR 0047.
- **C11:** A store archive needs to reach store main before its in-range code merge is released. An archive that arrives later does not on its own qualify for another batch. Kind: deliberate gap. Destination: spec: specs/releases/spec.md → Requirement: A batch collects archives across unpublished versions.
- **C12:** The release PR push binds the verified commit and named release ref. A retry takes the same commit, destination and base from the previous report. Report a successful handoff only when the PR's observed head and base match. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: The release skill ships only the prepared batch branch.
- **C13:** A version-matched binary can still predate batch support. Stop on missing `prepare` and never substitute `bump`. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: Batch preparation requires a batch-capable installation.
- **C14:** Batch preparation records captured main in the notes. The following batch starts after that commit, not after the release's tag, so late archives appear once. Fall back to the tag commit only if a successful tree lookup confirms the earlier release has no notes file. Refuse preparation if tag, tree, blob or history evidence needed for the range is incomplete. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: A batch collects archives across unpublished versions.
- **C15:** After a cut-off batch tag push, only the remote's copy of the verified pre-push tag object at the release commit counts as done. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: A cut-off tag push or release creation is decided by a read-back.

## Diagrams (FULL)

### T1: Module responsibilities

```mermaid
flowchart LR
  A[release prepare] --> B[Main proof and published tags]
  A --> C[Archive reader and notes renderer]
  A --> D[Version rewrite planner]
  A --> E[Selected VCS branch and commit]
  E --> F[Release PR]
  F --> G[release publish]
  G --> B
  G --> H[Annotated tag and GitHub release]
```

### T2: Release evidence

```mermaid
stateDiagram-v2
  [*] --> NoCandidate
  NoCandidate --> Preparing: create release branch
  Preparing --> Prepared: verify the release commit
  Prepared --> Merged: merge or squash
  Merged --> TagLocal: validate candidate and create tag
  TagLocal --> TagPublished: push tag only
  TagPublished --> Released: create optional GitHub release
```

### T3: Main moves after preparation

```mermaid
sequenceDiagram
  participant A as prepare
  participant M as main
  participant R as Release PR
  participant P as publish
  A->>M: Capture main tip A
  A->>R: Commit notes for A
  M->>M: Merge change B
  R->>M: Batch reaches main with V
  P->>M: Find first commit carrying V
  P->>P: Read its committed notes; do not regenerate
```

### T4: Artifact ownership

```mermaid
flowchart TD
  A[Archived proposal sections] --> B[Rendered notes body]
  B --> C[Committed release-notes/vV.md]
  M[Captured main commit] --> C
  C -->|captured main| N[Next batch range]
  C -->|body only| E[Annotated tag]
  E --> F[GitHub release body]
```

## State & Ownership (FULL)

| State | Owner (sole writer) | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| `release.mode` | Project maintainer | Until changed | Unset keeps `per-change` | `openspec/specwright.yaml` |
| Release branch and candidate | `prepare` creates it through the configured VCS; maintainer reviews and merges it | Until merged or abandoned | Refresh before merge if the maintainer wants to include new archives. Do not amend, force-push or remove a branch automatically. | Named branch commit |
| Candidate notes | `prepare` generates them; the maintainer reviews them before release | Permanent on main once merged | Read the committed blob. Do not recompute from history during publish. | `release-notes/vV.md` at the version commit |
| Local and remote tag / release page | Existing `publish` transaction through the bound GitHub policy | Published history | Matching published tags resume the missing release page. Conflicts remain untouched. | Selected code remote, GitHub release |

## Failure & Visibility (FULL)

| Component | Fails / dies mid-operation → | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Candidate preflight | No branch or tracked edits | Fix the setting, checkout, version files or network failure named by the stop. | Yes, from the same clean base | User sees a refused preparation |
| VCS branch or file write | An empty or partially prepared branch may remain; main is untouched | Inspect the named branch and paths. Leave them in place. This includes a Git checkout hook that fails after creating the branch. | Re-entry refuses a pre-existing branch | User sees the branch and failing operation |
| Named-path commit | A backend error or postflight mismatch may leave files, an index edit, or a commit not at the named tip | Inspect the commit and branch. A jj advance failure is not an accepted candidate. GitButler assignment or target mismatches do not justify bypassing its backend. | No automatic second commit, advance, reset or delete | User sees the branch and failing check |
| PR open | A push can succeed while PR creation fails, or the PR can have a different head or base | Report the branch, SHA, repository, base and bound account. Retry the PR step with those values; do not rerun `prepare`. `ensure-pr` can reuse an open PR and a new PR's result lacks `head_sha`; re-read the returned PR before reporting success (`cli/lib/src/pr/workflow.dart:1291-1310,1338-1350`). | Only after rechecking, never by changing the PR's head or base | User sees the push, PR error or mismatch |
| Committed version or notes missing, invalid or inconsistent | No new tag or release | Name the version file, notes path, or mismatched annotation. If already on main without valid notes, prepare a subsequent version. | The same invalid input stops again | User sees the reason |
| Publish cut off after a network write | Read-back compares the original destination against the tag object validated before the push, not the current local ref | Keep the original destination and the verified notes body. Follow the existing conflict and resume rules. | Only from observed state | User sees the error and state |
| Installed binary lacks `prepare` | No batch branch is prepared | In a source checkout that ships the feature before tagging it, use its documented source bootstrap to build, install and stamp `sw` and the skills from the same tree. Do not change the project's version to get a command. | Yes, after installing | User sees that the installed release command does not support batch mode |

## Resource Bounds (FULL)

| Queue / buffer / transfer | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Main and tag fetch, closed-PR read | Existing release Git bounds, 32 MiB per output stream | Refuse without partial evidence | 120 s, 300 s for paginated PR reads (ADRs 0012 and 0014) | Same bound; no unbounded fallback or extra per-change network lookup |
| First-parent history and archive names | Linear in history or the selected range, as today; no work grows with old batches' notes blobs | No additional persistent index. Restrict full archive traversal to the selected range, or to all main only when there is no release anchor. | Local Git, unchanged | Reuse its batch Git reads. History can be large; use a measured regression to justify adding a new index. |
| Archive proposals and rendering | Up to 1,000 section proposals and 100 Why fallbacks, 64 KiB per blob; at most 62.5 MiB of proposal payload in a section batch (excluding framing and decoded objects). Skip reading `tasks.md` in batch mode because there is no bump-task summary (`cli/lib/src/release/notes.dart:338-370`). Process only bounded fallback blobs on the batch path; per-change behavior is unchanged (`cli/lib/src/release/notes.dart:401-421`). | Oversized proposals contribute a name and warning. Reuse the 150 rendered item and 100 fallback line rules (`cli/lib/src/release/notes.dart:8-15,443-448`). | Local Git | No extra parsing or rendering past the caps. |
| Store planning-only markers | Batch path checks sizes and reads only eligible markers, in chunks of at most 128; cap one marker at 64 KiB, or 8 MiB of payload per chunk. Per-change scan remains as in `cli/lib/src/release/changes.dart:316-325`. | Refuse an oversized marker rather than assume the change had code work. | Local Git | Store directory enumeration grows linearly, marker input remains bounded per chunk. |
| Committed notes and existing annotation | 1 MiB per notes file and 2 MiB per existing tag object, checked before object reads | Refuse an invalid or oversized object instead of truncating text. A temporary tag read leaves no user ref. | Local Git after the bounded fetch | Independent of the size or number of prior notes files |

## Flow & State Gaps (FULL)

1. Normalize `release.mode` in release settings. The schema and skills use that mode for bump planning and post-merge offers. Keep `release check` on existing ship/watch/local finish paths. If it detects a conflicting manual bump in batch mode, tell the author to remove that change branch's bump and prepare a batch instead. An ahead manual edit is not permission to add a bump task or offer release; explicit `publish` checks the committed notes.
2. Prepare from a clean checkout at current main. Use the exact GitHub fetch or local main for another target (`cli/lib/src/release/git.dart:356-425`). On Git use HEAD with a named current branch. On jj use the working-copy parent and verify that branch creation selected the expected bookmark. On GitButler require a clean workspace at the target, check pinned settings, and verify the release branch by name. Recheck before file writes. Branch and commit through the selected VCS.
3. Before creating the branch, refuse reused versions, a target not ahead of main or the previous tag, an existing release branch or tag, and an existing, ignored or unsafe notes path. Plan rewrites and use the repository's path-specific clean filters to compute expected Git blob IDs. After committing, check the captured main as sole parent, subject, exact paths and blob IDs, version agreement, and version-file modes against the captured base. Check that the notes entry is regular and has the planned bytes. A mismatch reports the branch and operation. Do not push, reset or delete.
4. Select the highest semver in main's first-parent version history with a tag matching `release.tag`. Use the selected remote's tags if there is a remote; otherwise use a strict local inventory (`cli/lib/src/release/git.dart:555-583`). Accept lightweight and annotated tags; require the selected tag to point at that version's first main commit. Ignore tags for versions not present in the verified main history. Use a successful tree lookup at the tagged commit to distinguish an absent notes path from an existing entry. Use the tagged commit only for confirmed absence, regardless of tag kind. Read an existing entry as a bounded, regular notes blob and verify the recorded main is on the tag's first-parent history. A lookup failure, unreadable object, invalid file, unrelated recorded commit, or incomplete history needed to select the range stops prepare before branch creation. Start at the beginning of main only when complete evidence shows there is no qualifying tag.
5. Select repo-local archives present at captured main and absent at that lower bound. For nested planning use `--prefix`, relative to the code repo. For a separate store resolve it as `specwright-branch` does and pin its main to a commit, not a feature branch. Reuse the store's code-merge proof over the same code range, excluding planning-only changes. Group proposal items and fallbacks under `Changes in <tag>:`. The notes file starts with `<!-- specwright-batch-main: <oid> -->` (40 or 64 lowercase hex digits), LF, then a second LF. The body follows, contains non-whitespace changelog text, and ends in exactly one LF. Keep the prefix out of the tag and GitHub release. Report captured main, preceding release and effective range, notes path, and warnings.
6. Use the body of `release-notes/vV.md` as committed, with the file checks in C9. Check existing tag target, kind and object identity as today. Fetch a remote-only tag into a private ref, verify its object and annotation, then remove the private ref on all outcomes. Adopt only the verified object into the still-missing local tag ref. A local-only annotation must match before push. Once the tag object ID and body are verified, use the pinned object ID as the push source, only to `refs/tags/<tag>`; compare the read-back to that ID and use the verified body for release creation. Do not resolve the tag name again for any of those steps. Keep Git signatures separate from the notes. Per-change publication keeps its existing behavior (`cli/lib/src/release/publish.dart:60-105,292-302,324-341`; `cli/lib/src/release/git.dart:635-675`).
7. For a supported PR target, bind the repository, base and account and run configured validation. Push the expected `release/vV` tip to the explicit release ref. For Git and GitButler use the verified SHA. For jj bind the current operation ID, verify the named bookmark at that operation, then push the exact bookmark at that same operation. Keep the existing backend guards. Read back the remote branch before opening or looking up a PR. Verify the selected PR's actual head and base using its number; the normalized result includes both (`cli/lib/src/pr/workflow.dart:427-437`). Check that the expected head, base and repository all match before reporting handoff success. Retry with the retained branch, commit, repository, base and account. Skip the push only if the remote branch already points at the recorded commit. With `finish: local` or no supported PR host, leave merge and main push to the maintainer. With no remote, prepare uses local tags and publish retains the missing-remote stop (`cli/lib/src/release/publish.dart:54-58`).
8. Batch publish selects the first main version commit, checks its files and notes, and keeps the tag conflict and destination checks. It skips the per-change shape and `older_untagged` rules. Batch `status` reports version, selected main, release commit, version files, notes path, notes, and tag and release state. It does not reconstruct `changes`, archive `range`, `warnings`, or store provenance. Per-change `status` and diagnostic `untagged` keep their existing shape.
9. Use the source installation steps in `CONTRIBUTING.md:25-35` before the first batch from a tree not yet available as a release. Install the tree's binary and skills with the matching stamp, without editing any tracked version file. If `release prepare` reports unsupported command despite a matching version, stop and give the install instructions. Do not try the old bump. Test the stop with a version-matched CLI lacking the command, then use the current CI-built binary via the normal source-install path to prepare in the same fixture.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Use the committed notes body and verify the named release branch | Yes | Publish the changelog reviewed for V. Confirm that preparation did not select or commit on a different base. | A smaller contract that proves the same selected version and bytes |
| PR lookup, freshness gate, or single-publisher lock | No | The owner requires a trusted explicit publish to work without a GitHub PR. The maintainer controls which batch and notes to publish. | New owner request to enforce provenance or serialize different version tags across checkouts |
| Reuse native VCS and existing GitHub destination proof | Yes | Direct Git checkout or commit would bypass jj/GitButler safeguards. The main proof checks the destination without requiring PR evidence. | A deliberate change to the VCS or identity contract |
| Automatic merge, branch reset, retry journal | No | The owner reviews the release PR. An automatic rewrite could discard changes, while Git already shows what preparation created. | Evidence that recovery cannot determine the candidate from Git |
| Recompute or redact release notes on publish | No | Publication must not edit reviewed text. | Owner decision to change what is reviewed before release |

## Risks / Trade-offs

- An archive on main after preparation is not in the current notes. It falls after that batch's recorded main, so the next preparation includes it even if the archive landed before the previous release commit. Publish does not enforce freshness or revise the reviewed body.
- Run one batch at a time. Different version tags can be published from separate checkouts without detecting overlapping prepared notes. The existing same-tag conflict rules remain.
- A store archive that reaches store main after its in-range code change was released is not automatically included later. Bring the archive to store main before preparing the batch.
- `release.enabled` projects that stay in per-change mode keep the existing late-archive limitation and backfill rule. Batch migration does not change historical tag messages.

## ADRs

- **In force, constraining this change:** 0003, 0006, 0010, 0014, 0015, 0018, 0019, 0031, 0037, 0038, 0040 and 0045.
- **To record during apply:** ADR 0047, batch releases use a dedicated branch, committed notes and a recorded preparation boundary. Amend 0010's bump placement, shape check and older-untagged rule and 0015's note-source timing and summary only for batch mode. Keep the tag conflict rules and the per-change archive guarantees in force.
