# Specwright Strategy

## Purpose
Specwright is a spec-driven development bundle for AI coding agents, built on unmodified OpenSpec. It takes a change from idea to merged PR with architecture reasoning scaled to the change, test discipline, review gates and a safe git and GitHub workflow. It removes the manual rescue work that agents otherwise leave behind: broken branches, unverifiable commits, missed review findings and half-finished PRs.

## Users
- **Primary: the maintainer**, who runs 4-5 projects at once with several agents in parallel (Claude Code, Codex, OMP), often unattended. They need changes that finish without hand-fixing git or PR state, reviews that catch problems before PR bots do, and updates that never break work in progress. Their workflow decides trade-offs.
- **Secondary: public adopters** who install through the README prompt. The install prompt and the documented settings stay usable and safe to re-run for them, but they do not get extra compatibility promises before 1.0.

## Boundaries
- No OpenSpec core changes: only a custom schema, skills, agents and templates.
- First-class host agents: Claude Code, Codex, OMP and Antigravity CLI. Others are best-effort.
- Runtime dependencies of shipped skills and scripts: `bash` with a POSIX userland (`sed`, `grep`, `mktemp` and similar; Git Bash on Windows), `git`, `gh` (2.48+), `python3` (standard library; the scripts accept 3.8+, but store-backed feedback needs 3.10+ until #46) and the OpenSpec CLI. No Node runtime of our own, no daemons, no hosted service.
- Specwright never merges a PR on GitHub, pushes `main`, rewrites published history or acts as another GitHub account unless a documented, opt-in setting says so. Known exceptions to the account boundary are tracked in #38: the empty default login, unfenced `git fetch`/`git pull` on main and one post-merge `gh pr view`, and credentials embedded in a remote URL, which can make a push authenticate as another account (see the architecture's GitHub identity contract). The only merges it makes are local, with `--no-ff`, and never pushed: with `finish: local` (the default), `specwright-finish` merges the change branch (store-backed: the store branch, then the code branch), and `specwright-roadmap` merges its `docs/` branch.
- Cross-model review sends the change and the repo files the reviewer reads to another model provider. It is on by default and documented in the settings; `review.cross_model: false` turns it off.
- Not a package publisher (npm, crates.io, PyPI) and not a CI system.

## Success measures
1. The evals (`evals/git-workflow`, `evals/pr-pair`) pass on every first-class harness, including a cheaper-model stress tier.
2. A change goes from branch to merged PR with no manual git, commit or PR-state rescue.
3. Reviews catch defects before PR review bots do. Measured over the maintainer's merged PRs, compared with the PRs merged before the pre-ship review shipped (0.2.0): the number of actionable bot findings per PR, and the findings still open or filed as issues at hand-off. Fewer fix rounds alone does not count, because the rounds are capped.
4. Re-running the install prompt never loses local settings or breaks a change in flight. Local settings are kept today; keeping changes in flight safe is a target, not yet met (sh1ny/specwright#36).

## Tracks
- **Workflow reliability:** branch, commit, finish and PR steps that recover from interruption and fail closed.
- **Review quality:** design review, pre-ship review and PR feedback handling across models.
- **Cost:** cheaper model tiers for bounded work, without losing quality.
- **VCS backends:** Git first; jj and GitButler as selectable backends.
- **Distribution:** versioning, tags, releases and safe updates.

## Assumptions
- Versions follow pre-1.0 semver: minor for a feature, a config key or a workflow change; patch for a fix. 1.0.0 is the maintainer's deliberate call (see sh1ny/specwright#28).
- GitHub is the only forge supported.
- OpenSpec stays pinned (1.16.0 today) and is upgraded deliberately, in its own change.

## Decision summary

- close M6 2026-11-04: important (source: setting)
- close M7 2026-11-07: important (source: setting)
- close M8 2026-11-19: important (source: setting)
- close M9 2026-12-04: important (source: setting)
- close M10 2026-12-09: important (source: setting)

| # | Run | Decision | Choice | Rejected | Reason | Important | Chosen by |
|---|---|---|---|---|---|---|---|
| R1 | close M6 | Native CLI milestone scope | M7 proves distribution and migrates the first scripts; M8 completes the remaining migration | Put the whole migration in M7 | The migration is larger than six PR-sized changes; splitting retains the full outcome and tests the risky distribution path first | yes | user |
| R2 | close M6 | M7 change order | Spike, distribution, VCS, commit, finish | Migrate scripts before the spike | Prove binary delivery and process handling before depending on them, then migrate related interfaces incrementally | no | agent |
| R3 | close M6 | Open known gaps | Place #167-#173 in M9 | Expand M7 with unrelated configuration changes | Keep the native migration focused while scheduling the reported gaps | no | agent |
| R4 | close M7 | M8 split | Six changes: pr-io (`as.sh`, `pr-reply.sh`, `pr-snapshot.sh`), pr-pair (`pr-pair.sh`, `reviewers.py`), review, release, update, retire-scripts | One PR-tooling change for all of specwright-pr's scripts; update path second | Leaf scripts first keep each port near one PR, `pr-pair.sh` gets its own change at about 3,000 lines, and removal waits for every port's parity | yes | user |
| R5 | close M7 | M9 as Next | Paragraph, split at M8 close | Agree a split now | The `sw`-based configuration surface is not known until M8 ends | no | user |
| R6 | close M7 | Gaps filed during M7 | #202 into `native-cli-pr-io`, #211 into `native-cli-release`, #201 and #208 into M9; #206 and #209 stay filed parity follow-ups | Fix them in the M8 ports' scope | Each rides with the change that touches its code; parity defects stay out of a port | no | agent |
| R7 | close M8 | M9 split | Six changes: sw port gap fixes, spec wording sweep, GitHub connection options, reviewer settings, project conventions, agent defaults | One change per issue; configuration before the gap fixes | Each change groups the issues that touch the same code; the gap fixes and the wording sweep come first so later changes build on fixed code and current spec wording | yes | agent |
| R8 | close M8 | M10 as Next | Pack reach (#177, #189, #192-#194, #178), as a paragraph split at M9 close | Agree a split now | The pack surface depends on M9's settings work | no | agent |
| R9 | close M8 | Gaps filed during M8 | #206, #209, #214, #215, #223, #224, #227, #231, #232, #235 into `fix-sw-port-gaps`; #222 into `reviewer-settings`; #234 into `spec-wording-sweep`; #161, #175, #176, #180, #181, #191 stay in Later | Leave every gap in Later | Defects the ports kept for parity are due now that no script is left to match; the hardening gaps are low-risk edge cases | no | agent |
| R10 | close M9 | Engine pack naming and scope | Pack `unreal` with skill `unreal-engine` (likewise `unity` and `defold` in M12), with the `godot` pack's run-and-check scope plus where input, UI, audio and networking live and docs pinned to the detected version | `unreal-engine` as the pack name; engine facts only | Matches the shipped `godot` pack and its `godot-engine` skill; the `[evidence]` task needs a run-and-check route | yes | user |
| R11 | close M9 | Networking reference | Engine-neutral reference in `gamedev-design`; the `unreal` pack stays standalone, with its own replication section that names the reference when `gamedev` is installed | `unreal` requires `gamedev` | A non-game Unreal project works without `gamedev`, as with `godot`; the Unity and Defold packs reuse the reference | yes | user |
| R12 | close M9 | Unreal dogfood | A real Unreal project's own skill is brief input only; its run in that project is a deferred follow-up that never blocks the M10 close, and shipped files name no project | Make the dogfood run an exit criterion | A user-verified check against a published release cannot pass before close (M3) | yes | user |
| R13 | close M9 | M10 split | Two changes: `unreal-stack-pack`, then `skill-progressive-loading` for all six skills; existing eval assertions are kept: hard-rule, front-matter, version and `interface` assertions read `SKILL.md` alone, mode-specific ones read through one shared skill-text loader | Split the skill change in two; keep "existing evals pass unchanged" | The routing eval needs all six skills; Evals read `SKILL.md` directly, so mode-specific text they check must be read from the references too, while hard rules must stay in the entry | yes | user |
| R14 | close M9 | Issues left open by M9 changes | Close #232 with the reason recorded by `fix-sw-port-gaps` and #222 with the evidence that `native-cli-review` fixed it | Leave them open until a later change | Both were settled by merged changes; only their issue state was stale | no | user |
| R15 | close M9 | Gaps filed during M9 | The open bugs open M11 as a gap-fix change; the other issues (documentation, test coverage, maintenance, hardening and enhancements) stay unscheduled in Later | A third M10 change | Keeps the Unreal pack first and M10 at two changes | yes | user |
| R16 | close M10 | M11 split | Eight changes: `fix-ci-test-reliability`, `fix-install-release-gaps`, `fix-pr-review-vcs-gaps`, then `owner-intent-block`, `finding-triage-log`, `planning-section-contracts`, `no-owner-planning-results`, `readiness-and-closure` | Two gap-fix changes, one of them covering 15 issues | Three small gap-fix PRs grouped by the code they touch; the planned changes are ordered so each follows the change whose contract or files it shares | yes | user |
| R17 | close M10 | Too large for the gap-fix | #272 and the CI design part of #252 (sharding, building `sw` once) go to Later as unscheduled hardening; #252's in-test timing items stay in `fix-ci-test-reliability` | Fix them in the gap-fix | #272 needs open-file-description locks for a rare race; CI sharding is a CI design change, not a bug fix | no | user |
| R18 | close M10 | Gaps filed during M10 | #362, #364 and #367 into the gap-fix changes; documentation issues #368, #369, #370, #371 and #373 to Later | Fold the documentation issues into M11 changes | The bugs ride with the code they touch; #367 is a wrong command in a shipped skill | no | user |
| R19 | close M10 | #255 fix | Prepare and ship refuse a version whose change archive is not on main with it | Widen the release range to later archives | Smaller, and it stops the stale notes before a tag exists | no | user |
| R20 | close M10 | M12 as Next | Paragraph, split at M11 close | Agree a split now | M12 builds on M11's planning contracts | no | user |
| R21 | M11 amendment 2026-12-18 | Parallel lanes (#381) | Add `parallel-lanes` as M11 change 1 with the lane scope; the offer to start a second Now change in parallel goes into `readiness-and-closure`, next to its overlap check | Leave #381 in Later; one change with lanes and the parallel offer, after `readiness-and-closure` | Hardening work should be able to run beside a feature milestone, and changes that do not really overlap should be able to run in parallel; the parallel offer needs the overlap check that `readiness-and-closure` adds | yes | user |
