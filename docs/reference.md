# Reference

The schema, skills, agents and `sw` commands that Specwright installs.

## Schema

[`schemas/specwright/`](../schemas/specwright/schema.yaml) — forked from OpenSpec's `spec-driven` (1.16.0). `proposal` and `specs` stay close to upstream so archive and validate keep working.

| Artifact | Template | Adds over `spec-driven` |
|---|---|---|
| `proposal` | [proposal.md](../schemas/specwright/templates/proposal.md) | Names its roadmap milestone when one exists |
| `specs` | [spec.md](../schemas/specwright/templates/spec.md) | A failure/edge scenario per requirement; assertable THENs |
| `design` | [design.md](../schemas/specwright/templates/design.md) | Six-trigger triage → `TIER: LIGHT \| FULL`; FULL sections; ADR rules |
| `review` | [review.md](../schemas/specwright/templates/review.md) | **New.** Fresh-context, cross-model review; machine-readable `VERDICT:` |
| `tasks` | [tasks.md](../schemas/specwright/templates/tasks.md) | Verdict precheck; scenario → test map; failing test first |

## Skills

| Skill | Activates on | Owns |
|---|---|---|
| [`specwright-branch`](../skills/specwright-branch/SKILL.md) | New change (`/opsx:new`, `/opsx:propose`, `/opsx:ff`) | Clean-main gate, prefix, feature branch |
| [`specwright-commit`](../skills/specwright-commit/SKILL.md) | Apply (`/opsx:apply`) | Planning commit, one commit per task or task group, end-of-apply check, PR handoff |
| [`specwright-finish`](../skills/specwright-finish/SKILL.md) | Archive (`/opsx:archive`) | Archive commit, local merge or PR push, post-merge cleanup (a branch is deleted only when main or the merged PR's head holds its commits) |
| [`specwright-review`](../skills/specwright-review/SKILL.md) | End of apply, ship and local merge (pre-ship); design reviews | `sw review`; built-in and custom routes, review limits, receipts, fixes and waivers. See the [brief](../skills/specwright-review/references/brief.md) and [findings schema](../skills/specwright-review/references/findings.schema.json). |
| [`specwright-pr`](../skills/specwright-pr/SKILL.md) | "open a PR", "address review comments", "watch the PR" | `ship` / `feedback` / `watch` — see [description guide](../skills/specwright-pr/references/description.md) and [feedback rubric](../skills/specwright-pr/references/rubric.md) |
| [`specwright-debug`](../skills/specwright-debug/SKILL.md) | Unexpected failures, bug reports, failing CI | Reproduce → trace → hypothesis → test-first fix; CI mode |
| [`specwright-release`](../skills/specwright-release/SKILL.md) | "release", "tag", "publish v0.5.0" (with `release.enabled`); finish, watch and roadmap close offer only per-change releases | `bump` per change or `prepare` on a batch release branch; `publish` tags the version commit on main and optionally creates a GitHub release |
| [`specwright-roadmap`](../skills/specwright-roadmap/SKILL.md) | "plan this project", "what's next on the roadmap", "close the milestone" | `init` / `next` / `close` / `status` — templates for [strategy](../skills/specwright-roadmap/references/strategy.md), [architecture](../skills/specwright-roadmap/references/architecture.md), [roadmap](../skills/specwright-roadmap/references/roadmap.md) |

The workflow skills keep shared rules and settings in `SKILL.md`. Use its routing table to read the procedure for the current mode and any helpers whose conditions apply; for example, roadmap status does not need the close procedure. Repo-local planning skips the shared planning-store reference, and ordinary per-task apply keeps its procedure inline.

### Reviewer route controls

`review.routes` is validated before any CLI probe: malformed controls stop with `bad_route_setting`, known unsafe tools/flags with `route_setting_unsafe`. Unsupported YAML stops with `bad_settings`, naming its line. Extra `args` never override fixed isolation. Receipts expose effective `tools`, `disabled`, `extra_args` and `overlay`; OMP adds `policy_id` and `policy_sha256`.

`sw review select` walks `review.order` and probes each installed reviewer: its `--version`, then for `omp` and `agy` its model list. Each probe failure names the probe, the resolved path and the cause (`exited 3: <last stderr line>`, `took longer than 60s`, `could not start: <error>`); a long path or message keeps its start and end around `...`. Model probes wait up to 60 seconds, because a CLI may refresh its model catalog before it answers. A route that is installed but fails its probe, its version floor or its model check is passed over. When a later route in `review.order` passes, `select` uses it and adds a `warning` naming each route passed over and why. When none passes, `select` stops with `reviewer_unavailable` and the reasons, and the review does not fall back to the `specwright-reviewer` agent. That agent reviews only when every route is the current harness, not installed or not approved, or when `review.cross_model` is `false`. To change the outcome, fix the reviewer it names or change `review.order`.

Antigravity passes `--runtime agy` to `sw review select`. It skips `agy` with reason `current runtime` when `agy` is in `review.order`, and can use any other configured CLI reviewer below.

| Route | Fixed/default controls | Optional settings |
|---|---|---|
| `codex` | Fixed read-only isolation; disables `apps`, `browser_use`, `browser_use_external`, `computer_use`, `in_app_browser`, `image_generation`, `memories`, `hooks`, `plugins`, `remote_plugin`, `tool_suggest`, `skill_search`, `skill_mcp_dependency_install`, `goals`, `sleep_tool` | Project `disable` adds features to turn off; `args` adds unprotected tokens. Project arguments cannot choose a profile or change provider endpoints. The operator can opt into user provider settings below. |
| `claude` | Restricted invocation; default tools `Read`, `Grep`, `Glob` | `tools` replaces the list (`[]` = none); `args` adds unprotected tokens. |
| `omp` | ≥18.19.0; default `read`, `grep`, `glob`; private session; memory/auto-learning/find/fetch disabled; exactly one fixed trusted local-target module, user extensions disabled; bare open-ended reads forced explicitly local | `tools` replaces the list (`[]` = none); `args` adds unprotected tokens. Network `fetch` is refused in settings and the hook, not only disabled by the overlay. Optional LSP permits nine read-only actions. The policy is not an OS sandbox: provider transport, filesystem mounts, trusted native tools and language servers are outside its lexical target boundary. |
| `agy` | Opt-in (not in default `review.order`); ≥1.5.21; skipped/refused before launch if the workspace has `hooks.json`, `mcp_config.json`, `plugins.json`, or `plugins/` under `.agents/`/`.agent/`/`_agents/`/`_agent/`; probed via `agy models`; `stream-json` stdin/stdout; `--disable-slash-commands`; `--add-dir`; `--json-schema` (pre-ship); temporary `--settings` denying `write_file(*)`, `command(*)`, `read_url(*)`, `execute_url(*)`, `download_url(*)`, `mcp(*)`; stops and fails closed on unblocked non-read-only tool steps in stdout | Requires the operator's `review.routes.agy.executable`. Project `args` adds unprotected tokens (no `tools` or `disable` keys). Known limits (ADR 0048): user-level global hooks (`~/.gemini/config/hooks.json`), global plugins (`~/.gemini/config/plugins/`), global MCP servers (`~/.gemini/config/mcp_config.json`), global rules, and `GEMINI.md`/`AGENTS.md` still load; `search_web` and MCP `list_resources` can complete before the stdout tool gate stops `agy` (so a query built from a private diff can leave the machine before the run fails), and the gate sees only steps in `agy`'s own stream; headless runs have no ephemeral switch; omitting `review.models.agy` leaves `actual_model: unknown`. |
| Custom name | No Specwright sandbox. Bounded execution and the same result validation as built-ins. | Operator-owned `command` and `output`; include the name in project `review.order` to use it. |

### Register a custom reviewer or use Codex provider settings

Set `SPECWRIGHT_REVIEW_CONFIG` in the operator's environment to the absolute path of a local YAML file outside the repositories under review. Include only the routes you need. For example:

```yaml
review:
  routes:
    team-review:
      command: ["/opt/review/bin/team-review", "--read-only"]
      output: text
    codex:
      user_config: true
      profile: gateway  # optional
```

In the project's `openspec/specwright.yaml`, set `review.order`, for example `[team-review, claude]`. Do not put custom commands or the Codex opt-in in the project file. Custom routes use lowercase kebab-case names that do not match a built-in route, `other` or `subagent`.

The command runs outside the checked-out repositories and reads the prompt on stdin. `SPECWRIGHT_REVIEW_KIND` is `design` or `preship`. Use `SPECWRIGHT_REVIEW_CODE` for relative paths in the prompt and `SPECWRIGHT_REVIEW_STORE` for a separate planning store. With `output: text`, print design Markdown or the pre-ship findings JSON. With `output: json`, put that Markdown string or findings object under `result`. Keep logs on stderr. Only register a trusted command that enforces read-only access. Specwright bounds its time and output but does not sandbox its tools or strip its inherited environment.

The Codex opt-in reads `config.toml` from `CODEX_HOME` (default `~/.codex`). It applies `<profile>.config.toml` or the legacy `[profiles.<profile>]` entry only when `profile` is named in the operator YAML. It imports the model, reasoning level and selected provider, leaving `--ignore-user-config` and the read-only controls on. Use `name`, `base_url`, `env_key`, `wire_api`, `requires_openai_auth` and `env_http_headers` in the selected provider table. Use HTTPS for `base_url` except on `127.0.0.1`, `::1` or `localhost`. Do not put credentials in the URL or use literal-token or command-backed credentials. Other fields in the provider table stop the review. Unusable opt-in data stops route selection before checking if Codex is installed. `review.models.codex` and `review.thinking.codex` override the imported defaults.

### Enable Antigravity as a reviewer

Find the actual installed binary from a trusted directory, outside the repositories under review:

- **macOS and Linux:** `command -v agy` shows the path when it is on `PATH`. The official installer defaults to `$HOME/.local/bin/agy`.
- **Windows:** In PowerShell, `(Get-Command agy.exe -CommandType Application).Source` shows the path when it is on `PATH`. The official installer defaults to `$env:LOCALAPPDATA\agy\bin\agy.exe`. If the result is a launcher shim, find the installed `agy.exe` instead.

Put the full path, with no `~` or environment variable, in the operator YAML file named by `SPECWRIGHT_REVIEW_CONFIG`. For example:

```yaml
review:
  routes:
    agy:
      executable: '/opt/antigravity/bin/agy'
```

Both the path and its resolved target must be outside the code and planning checkouts. Windows `.bat` and `.cmd` paths are refused. Specwright uses this executable for all Antigravity probes and reviews; it does not search `PATH` for `agy`.

Add `agy` to the project's `review.order`, for example `[agy, claude]`. Without `review.routes.agy.executable` in the operator file, selection skips `agy` and an explicit `sw review run --route agy` stops. Using Antigravity as the host does not require this setting.

The fallback uses a fresh `specwright-reviewer` available by name in the running harness. Specwright does not ship a Codex fallback reviewer. If you have no compatible native one in Codex, enable cross-model review and put an available reviewer CLI in `review.order`.

## Agents

| Agent | Claude Code | OMP | Codex | Antigravity | Role |
|---|---|---|---|---|---|
| `specwright-implementer` | [`sonnet`](../agents/claude/specwright-implementer.md) | [`@default`](../agents/omp/specwright-implementer.md) | [Codex subagent defaults](../agents/codex/specwright-implementer.toml) | [`pro`](../agents/agy/specwright-implementer.md) | Implements one task group test-first from a packet; never commits |
| `specwright-implementer-light` | [`haiku`](../agents/claude/specwright-implementer-light.md) | [`pi/smol`](../agents/omp/specwright-implementer-light.md) | [`gpt-6-luna`, high reasoning](../agents/codex/specwright-implementer-light.toml) | [`flash`](../agents/agy/specwright-implementer-light.md) | Same instructions and tools as the full implementer. Gets each delegated LIGHT group with `cheap_tier.enabled: true` (ADR 0013) |
| `specwright-reviewer` | [`inherit`](../agents/claude/specwright-reviewer.md) | [`pi/slow`](../agents/omp/specwright-reviewer.md) | Not shipped | [`pro`](../agents/agy/specwright-reviewer.md) | Reviews designs and pre-ship changes when no reviewer CLI is available or `review.cross_model: false` |

The Antigravity fallback reviewer can write its named report and run read-only Git and OpenSpec commands. Its instructions and Antigravity's permissions limit that access; it does not have Specwright's CLI reviewer isolation.

OMP's full implementer uses the `@default` role. The light implementer uses `pi/smol`; OMP configures these roles in `~/.omp/agent/config.yml`. In Codex, use a model your plan or provider offers if the shipped light model is unavailable. Edit the installed agent definition to set a model explicitly.

## Commands

These commands are in the `sw` binary (`sw --help` lists them); the skills run them as `<sw> ...`, defined in each skill. Review operations need git, no `gh` and no production Node interpreter.

| Command | Does |
|---|---|
| `sw as` | Explicitly runs a command under the stored login's verified identity on `github.host` (default `github.com`), even when the workflow uses ambient credentials. The helper gives Git the verified token only for HTTPS to that host, disables SSH and prompts, scrubs inherited headers, and refuses URL userinfo with exit 3. Run from inside the target repo. `sw as --resolve` prints the active account on that host, ignoring caller tokens. |
| `sw pr snapshot` | One GraphQL call → the whole PR as JSON (checks, unresolved threads and resolved ones with an unanswered reviewer comment, unhandled or edited comments, stale `CHANGES_REQUESTED` verdicts, and a `complete` flag when a list was cut off). `--reviewer-config <file>` (written by `sw pr context` and `policy`) adds whether each reviewer has reported on the current head (`reported` / `waiting` / `timed_out`, with `by` and `evidence`), counting reports from the head's push, or from when a snapshot first saw the head if the push is not in the activity log (`head_cutoff` says which). Bodies cut for length are marked `clipped: true`; `--full <id>` prints one item whole. `--wait` polls in-process and wakes once (at once if the snapshot is already incomplete); one watcher per PR: a newer `--wait` on the same PR takes over and the older one exits 4, and a watcher's exit never ends a newer one's ownership; `--wait --until attention` (what watch runs) keeps waiting while the only change is check progress (a CI check still pending, `checks.ci_pending` above 0, no new failing check, merge state not `DIRTY`) and reports the skipped polls as `filtered`; `--logs` appends failed CI logs. |
| `sw pr` | The deterministic half of ship, feedback, watch and cleanup for one PR or a code/store pair. `policy --repo <owner>/<name> --pr <number> --head <sha> --snapshot code=<file>` reads default-branch merge policy; a pair adds `--store --store-repo <owner>/<name> --store-pr <number> --snapshot store=<file> --reviewed-head store=<sha>`. Use IDs from current discovery; a snapshot for another host, repository or PR cannot authorize policy or feedback. `tier --code <dir>` reads `cheap_tier.enabled` for apply and is true only for a YAML boolean `true`. |
| `sw review` | All eight commands: `select`, `preflight`, `run`, `record`, `gate`, `waive`, `rounds`, `archive-only`. Native route controls are validated before probes; reviewer output is bounded in memory and fails closed (exit 3, never the next route). Machine-local records retain pre-port paths and fields, including Windows profile-home lookup rather than a customized Bash `HOME`, so existing gates and waivers still work. For state safety, record change names must be single directory components. Native batch launches reject held output pipes instead of returning incomplete output as success. Snapshots preserve safe cyclic symlinks when supported, with target-byte fallbacks otherwise. A missing or mismatched `sw` stops before any reviewer starts. |
| `sw pr reply` | Replies over REST, checks for a pending review, resolves the thread, optionally adds a +1 or -1 reaction (`--react`), and marks the item handled on GitHub itself. `--rev` binds the reply to the revision that was judged: the item is read again first and nothing is posted if it changed (exit 5), and the marker counts only while the item keeps that revision. `react` answers a follow-up with a reaction only; `--waiting` marks a "waiting on owner" reply, which keeps the item listed; `resolve` retries only a failed resolution. A missing, unreadable or empty body file is refused before any GitHub call, and the temp file is removed on every exit. |
| PR target selection | Snapshot and reply use the role's configured remote unless you give `--repo`; neither uses `GH_REPO`. A PR URL must match the configured host. Reply proves item ownership before posting, even without `--rev`. Watch claims, head cutoffs and feedback are separate per GitHub host. |
