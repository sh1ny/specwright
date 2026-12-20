# Workflow

How a change moves through Specwright, from the first branch to the archive, and the rules each phase follows.

## How it fits together

```mermaid
flowchart LR
    R["specwright-roadmap<br/>init · next · close"] -.-> P
    B["specwright-branch"] --> P[proposal] --> S[specs] --> D["design<br/>LIGHT | FULL"] --> V[review] --> T[tasks]
    T --> A["apply<br/>specwright-commit"] --> Q["pre-ship review<br/>specwright-review"] --> F["archive<br/>specwright-finish"]
    Q -. "finish: pr" .-> PR["specwright-pr<br/>ship · feedback · watch"]
    PR -.-> F
    F -.-> R
```

| Phase | Owned by | What happens |
|---|---|---|
| Start a change | [`specwright-branch`](../skills/specwright-branch/SKILL.md) | Clean `main` check, then `<prefix>/<change-name>` branch |
| proposal → specs → design → review → tasks | [`schemas/specwright`](../schemas/specwright/schema.yaml) | Artifacts with architecture triage and a review gate |
| Apply | [`specwright-commit`](../skills/specwright-commit/SKILL.md) and the [implementer agents](reference.md#agents) | The orchestrator verifies delegated work and commits each task or group. In Antigravity it uses the loaded agent catalog and waits for each worker's result. |
| Pre-ship review | [`specwright-review`](../skills/specwright-review/SKILL.md) | Ship and local merge wait for a pass. An archive commit with a Specwright change, archive or merge trailer needs `Specwright-Archive` to carry its review forward. `sw` disables Git external diff drivers and text conversion when reading pre-ship patches and changed paths; binary files appear as binary diff summaries. Antigravity's native fallback reviews pinned Git commits and writes a fresh, standalone JSON report. It needs no change bundle for roadmap branches. |
| PR | [`specwright-pr`](../skills/specwright-pr/SKILL.md) | Ship, address feedback, watch CI (`finish: pr`) |
| Archive | [`specwright-finish`](../skills/specwright-finish/SKILL.md) | Archive commit, then local `--no-ff` merge or push to the PR |
| Release (opt-in) | [`specwright-release`](../skills/specwright-release/SKILL.md) | Version bump as the last task, tag and GitHub release after merge. Store-backed local releases require `Specwright-Merge` when a commit has a Specwright change, archive or merge trailer. |
| Across changes | [`specwright-roadmap`](../skills/specwright-roadmap/SKILL.md) | Strategy, architecture baseline, milestones |

The decision settings that control how much you are asked are in [Settings](settings.md#decision-settings).

## First steps after install

1. **Start a change** — `specwright-branch` checks for a clean `main` and creates the branch first:
   - `/opsx:propose <idea>` or `/opsx:ff <name>` writes every artifact in one go;
   - `/opsx:new <name>` scaffolds it, then `/opsx:continue` writes one artifact per run.
2. **Review gate:** the design triage picks LIGHT or FULL; FULL designs are reviewed in a fresh context (by a different model unless `review.cross_model: false`) before tasks can be written. Every claim a design makes about existing code cites the `path:line` that shows it, and claims nobody checked are listed as numbered `## Assumptions`. The review re-reads each citation (the LIGHT re-check does too), and tasks verify each assumption that work depends on before relying on it. Facts a later change must respect (invariants, deliberate gaps, rejected alternatives) are listed as `## Carried constraints`, each with one destination: a doc comment on the code, a spec requirement or an ADR. Apply writes each one there, the design review flags a fact left off the list, and the pre-ship review blocks ship when one is missing at its destination. Once a change is archived its design is history only: no step reads it again.
3. **Apply** with `/opsx:apply`. The orchestrator verifies each group's work and commits by the configured granularity. With `cheap_tier.enabled: true`, delegated LIGHT groups go to `specwright-implementer-light` when available.
   - Apply delegates only to named native implementers in the running harness. Without its own full `specwright-implementer`, it works inline, even when the light role is available. It never uses another harness's definition, another CLI or an external worker as a substitute. A failed Codex or Antigravity dispatch stops the group before any task tick or commit.
   - **Pre-ship review:** once every task is committed, `specwright-review` has another model's CLI review the whole change (`review.order`, skipping the harness you run in; the `specwright-reviewer` agent when none is installed; a route that is installed but fails its check stops the review with the reason, unless a later route in the order passes and runs with a warning). P0/P1 findings block: fix them (commits `address pre-ship review`; after two rounds it asks you) or waive them with your reason. `specwright-pr` ship and the local merge first check for a pass on the current head. Opt out with `review.preship: false`.
   - **BREAKING (0.2.0):** the pre-ship review is on by default, so apply ends with a review that can take up to `review.timeout` (20m). Set `review.preship: false` to keep the 0.1.x flow.
4. **PR mode:** the PR opens when apply finishes; `specwright-pr` **watch** handles reviews and CI, and once it is green offers to archive on the branch. Then merge on GitHub, or let watch merge it with `pr.merge: agent`.
5. **Archive** with `/opsx:archive` — `specwright-finish` merges locally or pushes the archive commit to the PR.

**Several agents at once?** Give each change its own `git worktree`: the skills switch branches in the checkout they run in.

**A whole project instead of one change?** Give the idea to `specwright-roadmap` **init**, then use **next** to start each change and **close** to finish a milestone: once every change of the milestone is done, **next** offers **close** instead of starting anything. Only the current milestone is split into changes, unless you explicitly agree a split for the next one; **close** then keeps it.

How much **init**, **close** and **pack** ask you is set by `project.decision_making`; see [Settings](settings.md#decision-settings).

<details>
<summary><b>Design triage</b> — which changes get the full architecture treatment</summary>

| Trigger | Applies when the change… |
|---|---|
| T1 Components | adds a component, or touches 3+ with directed relationships |
| T2 State | adds or changes persistent state, caches, or a 3+ state machine |
| T3 Concurrency | adds background work, workers (processes, threads or isolates), async pipelines, timers, retries |
| T4 Boundaries | touches a data format, migration, shared interface, IPC or external system |
| T5 Volume | handles data or work that can grow without a fixed bound |
| T6 Risk | involves security, money, data loss, or unrecoverable user data |

No trigger → **LIGHT** (triage, context, decisions). Any trigger → **FULL**: diagrams, state & ownership, failure & visibility, resource bounds, flow & state gaps, mechanism ledger. When unsure, a trigger applies.
</details>

<details>
<summary><b>Review verdicts</b></summary>

| Verdict | Means |
|---|---|
| `SKIPPED_LIGHT` | LIGHT tier; triage re-checked, no review needed |
| `APPROVE` | Tasks may be written |
| `APPROVE_WITH_CHANGES` | Apply the listed changes; tasks wait for `CHANGES_APPLIED: yes`. The reviewer adds `CHANGES_KIND: wording` when the changes only reword the artifacts, otherwise `CHANGES_KIND: design` |
| `REVISE` | Fix and re-review until the configured owner checkpoint; the verdict stays in force there |
| `USER_OVERRIDE` | Historical change-design override or a separate roadmap baseline disposition; not issued by the change-design checkpoint |
| `DEFERRED` | The user declared a FULL-tier change a parking change that is never applied; `Deferred to:` names where its parts get reviewed. Tasks may be written; apply refuses it |
| `WAIVED` | The user explicitly decided to apply with no design review; their quoted words and `No design review ran.` are recorded. The pre-ship review still runs |

The agent never offers `DEFERRED` or `WAIVED`. A project that recorded a deferral as `USER_OVERRIDE` may rewrite it as `DEFERRED`.

A verdict covers only what was reviewed; the existing Required Changes confirmation and Release Notes exemption are unchanged.
</details>

## Standing requirements and design checkpoint

Create a rules file for your project, such as `rules/review-criteria.md`. Commit it to the code branch and list its repository-relative path under `review.standing_rules` in the **code repository's** `openspec/specwright.yaml`:

```yaml
review:
  standing_rules:
    - rules/review-criteria.md
  design_max_rounds: 3
```

Rules must be UTF-8 text in regular Git blobs, not links. Paths use `/` and are relative to the code repo root. The FULL brief includes the whole text in declaration order (up to 32 paths and 256 KiB total; it stops rather than truncating), including instructions to check existing tests the design preserves. These files are sent to the selected reviewer; do not list secrets or unrelated policy. Empty or omitted `standing_rules` adds no criteria to the brief. LIGHT, roadmap baseline and pre-ship do not use this section.

`review.design_max_rounds` defaults to **3** for projects that set nothing, replacing the old two-consecutive-`REVISE` change-design escalation. At the limit, the report shows open findings and repairs, then waits for the owner to authorize one scoped pass, record a scope change with a reason, or stop. None of those choices grants approval.

A conditional approval marked `CHANGES_KIND: wording` does not wait for the owner. At the limit, or after a scoped pass, it gets one confirmation run instead. That run counts as a round. If it does not resolve the review, the owner checkpoint applies as before, and raising the limit only to the current round does not reopen it. `design-step` reports `confirmation: true` while that run is due. A result without `CHANGES_KIND`, or marked `design`, stops at the limit as before. `pr.max_fix_rounds` and `pr.after_limit` still govern PR feedback only; their defaults and project values are unchanged.

`review.max_preship_rounds` and `review.max_revise_rounds` default to **2**. The first counts completed pre-ship fix rounds for the change. Below the cap, ordinary blocking findings go straight to fixes. If a round needs a decision about changing the spec's behaviour, Specwright asks before it commits any of that round's fixes. At the cap it asks whether to continue, waive a finding or stop.

The second counts consecutive `REVISE` results for roadmap baseline reviews. A pass ends the streak. Neither setting changes the FULL change-design checkpoint.

<details>
<summary><b>Branch prefixes and commit messages</b></summary>

| Change name starts with | Branch |
|---|---|
| `add`, `feat`, `feature`, `implement`, `introduce` | `feat/` |
| `fix`, `bugfix`, `hotfix`, `patch`, `resolve` | `bugfix/` |
| `refactor`, `restructure`, `cleanup` | `refactor/` |
| `docs`, `doc`, `document` | `docs/` |
| `chore`, `bump`, `deps`, `ci`, `build` | `chore/` |
| anything else | `feat/` |

These are the defaults. To replace the map, give `branch.prefixes` a map
from branch prefixes to lists of keywords and set `branch.default_prefix`
to one of those prefixes. Specwright matches the first part of the change
name before `-`. A prefix can have more than one path segment. Use only
ASCII letters, digits, `.`, `_`, `-` and `/` in a Git-valid prefix. Specwright
reports invalid settings before creating any branch or change files.
If `sw update` refuses an older prefix setting, correct the map and rerun the update.

```yaml
branch:
  prefixes:
    feature: [add, feature]
    fix: [fix, patch]
    teams/core: []
  default_prefix: teams/core
```

Changing the map does not rename a branch already in use. Specwright
records a nondefault branch in the change's first planning commit.

| When | Message |
|---|---|
| Apply start | `<type>(<change>): add planning artifacts` (`<type>` = first prefix component, with `bugfix` written as `fix`) |
| Each task | `<type>(<change>): task X.Y <task text>` (≤ 72 chars) |
| Each task group (`commit_granularity: group`) | `<type>(<change>): group N <group heading>` (≤ 72 chars), plus one `Specwright-Task: X.Y` trailer per covered task, before any user trailers |
| User ticks with no agent work pending | `<type>(<change>): record user checks <ids>` (≤ 72 chars); every commit that stages `tasks.md` carries a `Specwright-User-Task: X.Y` trailer per user tick it brings in |
| After archive | `<type>(<change>): archive change` |
| Local merge | `merge: <change>` |

The table gives the default subjects. `commit.subject_limit` sets a positive
character limit; it defaults to 72. `commit.subject_format` replaces the
displayed subject for OpenSpec change commits. Use a single line ending in
`{summary}`, with optional `{type}` and `{change}` fields. For example:

```yaml
commit:
  subject_limit: 88
  subject_format: '[PROJ-42] {type}: {summary}'
```

Specwright keeps the fixed part and cuts only the summary at word boundaries.
If the first word does not fit, it stops without committing. With a custom
format, Git trailers preserve task, archive, and local merge evidence.

Files are always staged by name — never `git add -A`, never all of `openspec/` — and pre-existing untracked files are left alone.
</details>

<details>
<summary><b>PR modes</b></summary>

| Mode | Does | Never |
|---|---|---|
| `ship` | Determine the PR set, check for a pre-ship review on the first publication, validate and push only expected repos (store first), then open the PRs and request review | Push a default branch; open/update a PR if any planned push failed |
| `feedback` | Snapshot, judge and handle findings across the expected PRs. A missing planning-store PR target hands the planning branch back for manual sharing | Fix, count rounds or archive an off-host or local-only store in PR mode; resolve needs-human threads |
| `watch` | Wait for reviews and CI, then apply the archive and merge policy. When the store has no PR target, report the code PR status and “Share the planning branch by hand” instead of pair readiness | Archive or merge on a manual store handoff; rebase, force-push, approve runs, dismiss reviews |

If a separate planning store has no remote on `github.host`, `ship` can still open the code PR. Share and archive the planning branch yourself; automated finish leaves any existing archive edits untouched. After an independent code PR merge, code cleanup is still available. `finish: local` is unchanged. For a later release to include the archived change, bring the store archive onto the store's main branch.
</details>

<details>
<summary><b>Tasks only you can tick</b> — playtests, sign-offs, checks against a real system</summary>

Mark a task as yours with `[user]` right after its id, lowercase: `- [ ] 4.3 [user] Play the first level and judge the jump`. An `[evidence]` task is the agent's: it saves what your check needs to one file under the change's `evidence/` folder (`- [ ] 4.2 [evidence] Save the build note → evidence/build.md`), ticked only once that file is committed (ADR 0024).

- **Apply** never ticks, implements or delegates a `[user]` task. It skips it, lists it as waiting on you, and a group commit does not wait for it. Telling the agent in chat that the check passed is not enough: it asks you to tick the box.
- **Tick it yourself** in `tasks.md`. The agent commits your tick with a `Specwright-User-Task` trailer.
- **Verify and archive** wait: verify reports the task as waiting on you, and archive moves nothing while any `[user]` task is unticked.
- **The agent merge** (`pr.merge: agent`) reads `tasks.md` at the ready head before it archives and before every merge request, reports `ready, waiting on the user: <ids>` and merges nothing until your tick is pushed and the new head is ready.
</details>
