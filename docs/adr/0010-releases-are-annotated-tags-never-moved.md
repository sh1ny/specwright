# 0010. Releases are annotated tags on the merged main commit, never moved

- Status: accepted
- Date: 2026-10-16
- Batch mode amends this decision in [ADR 0047](0047-batch-releases-commit-notes-with-version-files.md).

## Context
Specwright had no release step: the version lives in `VERSION`, the README badge and the `metadata.version` of every skill, bumped by hand in a change's last task, and no tag or GitHub release records which main commit shipped it. Consumers will install from a tag (#36), so a tag is published history: one on the wrong commit, or moved after someone fetched it, silently changes what they install. Merge evidence is uneven. `pr-pair.sh merge` returns a merge commit SHA, but a user merge, a local `merge: <change>` and a backfill give the scripts none, while main's first-parent history always has the answer. The pre-ship review record is keyed by head (ADR 0007), so any commit after a pass voids it. A store-backed project has two repositories, and one store serves several projects (ADR 0006).

## Decision
Releases follow these rules.

- **Per-change: the bump is a reviewed task on the change branch (D2).** With releases enabled, the schema puts the bump in the last task group. `specwright-commit` commits it, pre-ship reviews it, and it merges with the PR. Batch mode prepares the bump and notes separately.
- **The release commit is found from main's history (D3).** The release commit of V is the first commit in main's first-parent history, oldest first, whose primary version file reads V. Per-change bump and publish refuse `pr.merge_method: rebase`, and per-change publication rejects a single-parent release commit without a squash PR number in its subject. Batch mode does not require a merge shape.
- **A tag is created once and never moved (D6).** Publish is a sequence of idempotent steps judged by observed state: `ls-remote` and local `rev-parse` first, a conflict stops with both commits named, a tag that exists only on origin is fetched (never a second tag object), `git tag -a` when absent, a push of `refs/tags/<tag>` only, then `gh release create` with the tag's own message. Specwright never uses `--force`, `--tags`, or a tag move or deletion, and keeps no state file. A wrong tag is fixed by the user by hand.
- **Only the code repo is tagged (D5).** A store-backed project's notes read the store's archive, but the store gets no tag.

**Rejected (D2): a separate release PR after merge.** It doubles the PRs per change, runs the review gates again for a three-line diff and leaves main, between merge and release, with a version naming the previous release. **Rejected: a bump commit after pre-ship**, because it voids the head-keyed pass.

**Rejected (D3): `merge_commit_sha` from `pr-pair.sh merge`**, because user merges and backfill have none. **Rejected: tagging `origin/<main>` at publish time**, because a later merge may already have landed and the tag would name the wrong commit.

**Rejected (D5): tagging the store as well**, because several projects share a store with independent versions, so one tag namespace would collide.

**Rejected (D6): a publish journal**, because the tag and the release are the evidence (ADR 0003) and a journal could disagree with them. **Rejected: moving a wrong tag with `--force`**, because consumers may already have installed it.

**Reversal cost.** D2: medium, the schema instruction and task convention change but no stored format. D3: low, `release.sh` logic only. D5: medium, store tags could be added later without changing code tags. D6: high for the never-move rule, which binds #36's install-from-tag and every tag already published; relaxing it needs a superseding ADR.

## Consequences
- Each release has one annotated tag on the commit where its version first reached main. The merge-shape restriction applies only to per-change releases.
- A failed or interrupted publish is recovered by running it again; two sessions converge on the same tag and release.
- A tag at another commit stops publication. An older untagged version stops per-change publication only. Specwright never repairs a published tag.
- Projects using rebase merges can use batch mode. For per-change releases, use merge or squash, or tag by hand.
- Store-backed projects get code-repo tags only; a store tag would supersede this ADR.
