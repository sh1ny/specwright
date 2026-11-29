# Antigravity as a Specwright harness

## Why

Antigravity can already find the skills installed for Codex, but Specwright does not offer Antigravity install targets, ship agents Antigravity can spawn, or recognize `agy` as the host for reviewer selection. This change serves M9, change 4. It advances the agent-verified exit criterion for Antigravity installation, reviewer selection and apply delegation ([#264](https://github.com/sh1ny/specwright/issues/264)).

## What Changes

- Offer Antigravity's project and user directories for skills and agents. Document which skills directory Codex shares, which copy Antigravity loads when both exist, and how to install OpenSpec's own files with `openspec init --tools antigravity`.
- Ship Antigravity definitions for `specwright-implementer`, `specwright-implementer-light` and `specwright-reviewer`. Use the same implementer instructions and tools in both tiers.
- Accept `agy` as a `sw review select --runtime` value. Antigravity uses the existing reviewer routes or its own `specwright-reviewer` fallback. The Antigravity CLI reviewer route, including its isolation and model settings, belongs to `reviewer-settings` (#265).
- In Antigravity, delegate only to a Specwright implementer that Antigravity can spawn by name. The rest of #208 belongs to `agent-defaults`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `install-update`: Antigravity target paths and skill precedence in the install prompt.
- `agent-delegation`: Antigravity-native dispatch and loading named skills by path.
- `cost-tiers`: Antigravity's pinned light implementer and twin rule.
- `review-routes`: `agy` is an accepted runtime, without adding it to `review.order`.

## Impact

The README install prompt, agent definitions, apply schema, review skill, runtime parser and their tests change. `sw update` keeps its existing `--agents KIND=DIR` interface. No new package or configuration key.

The worktree was already on `feat/agy-runtime`, so the standard branch gate refused to create the branch. The approved manual check resolved a repo-local planning root, bootstrapped `sw` 0.41.0 with interface 3 in this worktree only, and verified `HEAD`, `main` and the fetched `origin/main` at `b1a749b9`. The requested change was not active or archived; the only pre-existing untracked file was a local scoping note excluded from commits.

## Decision Making

DECISION_MAKING: important
- **Source:** setting

### S1: Support Antigravity as a harness first

- **Choice:** Implement #264 in M9 change 4; leave the Antigravity CLI reviewer route to #265 in `reviewer-settings`.
- **Rejected:** Ship both together. The CLI reviewer route adds a separate permission and process contract.
- **Reversal cost:** medium
- **Important:** yes; sets the contract for both changes.
- **Chosen by:** user

### S2: Make Antigravity apply independent of `agent-defaults`

- **Choice:** Apply the harness-local delegation rule to Antigravity in this change and leave other harnesses to #208.
- **Rejected:** Wait for `agent-defaults` or bring all of #208 into this change. Waiting leaves Antigravity delegation ambiguous; expanding scope changes other harnesses.
- **Reversal cost:** low
- **Important:** yes; changes what apply can dispatch in Antigravity.
- **Chosen by:** user

## Release Notes

Specwright 0.42.0 supports Antigravity as an OpenSpec host. Install its native agents, delegate apply work within Antigravity, and use the existing review routes or the native fallback reviewer.

### Added

- Project and user install targets for Antigravity CLI 1.5.19 or newer, with Pro implementer and reviewer agents and a Flash implementer for the cheap tier (#264).
- `sw review select --runtime agy` selects an existing reviewer CLI or Antigravity's native reviewer. It does not add an Antigravity CLI route (#264).

### Changed

- Apply in Antigravity delegates only to native Specwright implementers. If it cannot spawn the full implementer by name, it applies the change inline (#264).
- `sw review preflight` returns the resolved code and planning-store base commits in `bases`. The native Antigravity reviewer uses those commits for its diffs, and the review record keeps them (#264).
- Preflight, isolated CLI reviews and Antigravity's native pre-ship reviews use Git's `--no-textconv`. Configured text converters do not affect their diffs or the preflight byte count (#264).

### Fixed

- Pre-ship review now finds archived planning artifacts at the reviewed Git commit even if an uncommitted active change directory exists (#264).
