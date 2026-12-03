# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | Route selection, bounded launcher and output readers already join an external CLI (`cli/lib/src/review/run.dart:235-278`, `cli/lib/src/review/run.dart:1694-1734`). A custom command is another adapter at that seam. |
| T2 State | No | Reuse the settings reader and existing per-head review records (`cli/lib/src/review/settings.dart:21-54`, `cli/lib/src/review/run.dart:2044-2089`). No persistent registration or cap counter is introduced by `sw`. |
| T3 Concurrency | Yes | Reviewer launch and capture already run asynchronously with a deadline (`cli/lib/src/review/run.dart:1716-1734`). Custom commands inherit those semantics. |
| T4 Boundaries | Yes | New local YAML, new reviewer argv/stdin/stdout contract, and Codex TOML projection. The old route settings permit only known built-ins (`cli/lib/src/review/routes.dart:225-254`). |
| T5 Volume | No | Review streams and time are already bounded (`cli/lib/src/review/run.dart:37-42`, `cli/lib/src/review/run.dart:1722-1726`). Custom stdout is bounded at 2 MiB. |
| T6 Risk | Yes | A command or provider crosses the operating-system and provider boundaries. Codex currently rejects profile and settings-source flags (`cli/lib/src/review/routes.dart:136-160`). |

TIER: FULL

## Context

- Branch gate: the pinned `sw` 0.44.0/interface 3 was bootstrapped from this checkout. `openspec list --json` resolved this worktree as its own repo-local planning root. `sw vcs state` reported clean and stopped the normal path at `on_main: false`; the approved manual check confirmed `HEAD`, `main` and fetched `origin/main` at `6f2d5ae0`, and no active or archived `reviewer-settings` on main. Keep the existing branch; do not switch main or recreate it.
- #169 is partially delivered. Built-in `review.routes` tool/feature/arg settings are present, including `agy.args` from #317 (`cli/lib/src/review/routes.dart:53-61`). The parser still rejects new route names (`cli/lib/src/review/routes.dart:235-248`), while Codex always receives `--ignore-user-config` (`cli/lib/src/review/routes.dart:589-601`) and the only projected user value is `windows.sandbox` (`cli/lib/src/review/routes.dart:496-524`). The fallback instructions already stop when no subagent is installed (`skills/specwright-review/SKILL.md:54-59`). Add Codex-specific guidance, not a harness install target.
- #172 is partially delivered. FULL change design already uses `design_max_rounds` (positive integer, default 3, `cli/lib/src/review/design_progress.dart:33-47`). Roadmap baseline still escalates after two consecutive revisions (`skills/specwright-roadmap/SKILL.md:66`); the common review template repeats 2 (`schemas/specwright/templates/review.md:25`). Pre-ship offers fix/waiver before checking the hard-coded two-round cap, then commits code before its behaviour-change checkpoint (`skills/specwright-review/SKILL.md:109-118`). `sw review rounds` already derives the maximum trailer across both repos (`cli/lib/src/review/run.dart:1028-1065`).
- #222 is already delivered by `native-cli-review`. The actual OMP allowlist is `read,grep,glob` (`cli/lib/src/review/routes.dart:53-55`, `cli/lib/src/review/routes.dart:698-703`), the overlay disables `find` (`cli/lib/src/review/routes.dart:672-687`), and the executable fixture asserts the exact default list (`evals/review-routes/test_review_run.py:448`). The native trial records OMP 18.19.0 and the allowed tools (`evals/review-routes/trial.md:48-52`). Local OMP reports 19.4.1. No OMP review or agy invocation is needed for this change.

## Decisions

### D1: Register trusted commands outside project settings

- **Choice:** Use the operator-provided absolute `SPECWRIGHT_REVIEW_CONFIG` path for custom `review.routes` entries and Codex config reuse. Parse at most 64 KiB with the existing YAML reader. Refuse any field outside custom `command`/`output` or Codex `user_config`/`profile`. Project YAML chooses the order; it cannot add arguments, model or thinking for a custom command. Select checks executable availability without running a version probe. Unknown names still fail; pass a registered name as `--runtime` to skip it.
- **Rejected:** Running project-controlled argv directly (a branch can change what executes); a yes/no trust toggle over project argv (approval survives arbitrary edits); reimplementing each custom CLI's isolation. The operator points at the installed read-only reviewer or adapter and owns the confinement.
- **Path checks:** Refuse the operator file, custom executables and absolute path arguments (whole tokens or after the first `=`) in the code and supplied store workspaces. Check both the named and resolved paths, including Windows junctions and letter-case aliases. Check Codex's opt-in sources the same way. Workflows pass `--store` to `select` and `run` when store-backed. `run` also checks any tip snapshot before launching. Refuse Windows network paths and Windows batch-script executables. Other dependencies remain the operator's responsibility.
- **Reversal cost:** medium
- **Important:** yes, binds execution authority and a user-facing configuration format
- **Chosen by:** agent

### D2: Reuse the bounded runner and validated review payloads

- **Choice:** Start custom commands in a new scratch working directory and send the prompt through stdin. In both review kinds set `SPECWRIGHT_REVIEW_KIND` and `SPECWRIGHT_REVIEW_CODE` to the kind and built-in working directory. When `--store` is given, set `SPECWRIGHT_REVIEW_STORE` to the store directory. Use `text` for native payloads or `json` for a single `result` envelope. Keep current design checkpoint and pre-ship record paths. Keep built-in argv and capture paths intact except for opted-in Codex. Validate before publishing either custom output format.
- **Scratch boundary:** Reject the temp parent by name and after resolving links if it overlaps a reviewed workspace; create scratch from the checked parent.
- **Rejected:** Launching inside the checkout (would invite incidental workspace config), custom event or schema plugins (no need for another output stream protocol), interpolating prompt/paths into argv (quoting and data boundary failures).
- **Reversal cost:** medium
- **Important:** yes, binds the adapter interface
- **Chosen by:** agent

### D3: Import selected Codex provider data, not the config loader

- **Choice:** With local `user_config: true`, read `config.toml` from Codex home. Use optional explicit local `profile` to overlay `$CODEX_HOME/<name>.config.toml` or the legacy `[profiles.<name>]` table. Restrict profile names and provider ids to `[A-Za-z0-9_-]+`. Only `model`, `model_provider` and `model_reasoning_effort` can be imported from the config or profile outside the selected provider table. Project model and thinking override imported defaults. Forward only the selected provider's `name`, `base_url`, `env_key`, `wire_api`, `requires_openai_auth` and `env_http_headers` as literal TOML argv values. With no table, forward only the provider id for provider selection. Reject any other field in the selected table, naming the field but never its value. Refuse endpoint userinfo, query strings and fragments. Credentials come from environment references or the supported OpenAI auth marker, not literal values or credential commands. Preserve `--ignore-user-config`, fixed flags and the existing base-file-only Windows sandbox projection. The receipt gives the effective requested model and records reuse without printing the imported settings.
- **Endpoint and availability:** Require HTTPS except for `127.0.0.1`, `::1` and `localhost`. Validate opt-in data before the Codex availability probe; an unusable file stops selection even when Codex isn't installed. Ignore `profile` in `config.toml` itself.
- **Rejected:** Removing `--ignore-user-config` (may load MCP, hooks, roles, permissions and command-backed auth); passing all TOML or all provider tables through (parallel paths for future unsafe settings); requiring people to duplicate existing provider details in YAML. Explicit environment-backed auth avoids passing a secret literal on argv.
- **Reversal cost:** medium
- **Important:** yes, changes the outbound provider boundary and settings contract
- **Chosen by:** agent

### D4: Keep distinct round policies and decide before committing

- **Choice:** Add read-only `sw review limits` with `max_preship_rounds` and `max_revise_rounds` in one JSON response. Each is a positive YAML integer with default 2; refuse invalid types or values with `bad_settings`. Use the limits in both workflows. Check an unresolved round's cap before fixes or waiver offers; resolve all spec behaviour-change findings selected for that round before any fix commit. Read `n` once before the first commit of the round. Use `Preship-Round: <n+1>` for every fix or amendment commit in the round, in either repo. Keep the baseline's consecutive-verdict check and the FULL change-design checkpoint unchanged.
- **Rejected:** A single shared cap (three different policies and counters); moving the prompt-only baseline workflow into a new persisted state machine; counting only code-fix commits (a spec-only loop bypasses the limit).
- **Reversal cost:** low
- **Important:** yes, changes when a workflow asks the user and names a configuration key
- **Chosen by:** agent

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Remaining settings and fallback docs | Redo OMP/agy or add Codex install target | low | yes | agent |
| D1 | Authority | Operator file; project orders routes | Execute project argv | medium | yes | agent |
| D2 | Adapter | Bounded stdin and validated text/JSON output | Custom event or schema plugins | medium | yes | agent |
| D3 | Codex config | Project selected provider data only | Load ambient config | medium | yes | agent |
| D4 | Round policies | Keep each counter; decide before committing | Shared or new persistent counter | low | yes | agent |

## Assumptions

- **A1:** In the installed Codex CLI, literal `-c` overrides can select a projected provider while retaining `--ignore-user-config` and `-s read-only`. The [configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference) and documented CLI layer precedence describe the settings, but they are not evidence of this exact installed invocation. Depends on it: D3. Verify with a disposable fixture and a local inference stub before implementing the dependent path; do not send this change to Codex.

## Carried constraints

- **C1:** A project may choose a custom route name but may not provide or override executable argv; run that operator-registered command without a Specwright shell. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: Operators register custom reviewer commands outside the checkout
- **C2:** A custom command must enforce read-only access itself; Specwright bounds its execution and validates its result but does not confine its tools. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: Custom reviewers use the same validated results and bounds
- **C3:** Codex config reuse does not activate the ambient config loader or command-backed provider credentials. Kind: rejected alternative. Destination: spec: specs/review-routes/spec.md → Requirement: Codex reviews can reuse provider settings without loading user automation
- **C4:** Ask about every behaviour-changing spec finding addressed in a round before any fix commit, even if a separate code fix is ready. Kind: invariant. Destination: spec: specs/preship-review/spec.md → Requirement: Spec findings are clarifications or behaviour changes
- **C5:** Neither code nor store review workspaces can supply the operator config, custom executable or its absolute-path arguments, or opted-in Codex config/profile, including through symlinks or a pre-ship snapshot. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: Trusted reviewer inputs are outside review workspaces

## Diagrams

```mermaid
flowchart LR
  P[Project review order and caps] --> S[sw review]
  O[Operator route YAML] --> S
  U[Codex user TOML] -->|opt-in projection| S
  S --> B[Bounded launcher and validation]
  B --> C[Built-in CLI or registered command]
```

```mermaid
sequenceDiagram
  participant S as sw review
  participant L as Bounded launcher
  participant C as Reviewer CLI
  S->>L: prompt and fixed argv
  L->>C: start private process tree
  alt succeeds within bounds
    C-->>L: answer and exit
    L-->>S: result for validation
  else output or time limit
    L-->>C: stop process tree
    L-->>S: failure, no pass
  end
```

```mermaid
flowchart LR
  Y[Project and operator YAML] --> V[Validate separate authorities]
  V --> A[Literal argv and stdin]
  A --> R[Reviewer]
  R --> J[Decode text or JSON]
  J --> G[Existing verdict or findings checks]
```

## State & Ownership

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Project order and caps | Project owner | Project | Read from settings each invocation | Project YAML |
| Custom registrations and Codex opt-in | Operator | Operator chooses | Read on review selection and run | Environment-selected YAML |
| Codex provider data | Operator | User settings | Read at opt-in and project to selected values | Codex home TOML |
| Pre-ship round | Fix commits | Change | Re-read highest trailer from code/store history | Git |
| Baseline revise streak | Roadmap workflow | Baseline review loop | Reset on pass | Validated verdict sequence |

## Failure & Visibility

| Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|
| Bad local YAML, cap, command, or Codex projection | Fix the named setting; no alternate provider | After correcting configuration | Operator or project owner |
| Registered executable missing at select | Continue order; direct run stops | Yes | Selection receipt |
| Reviewer fails, times out, or returns invalid data | No report or pass; ask before retry | Existing bounded-run contract | Change author |
| Unresolved blocking findings at cap | Stop; owner may permit another round, waive or stop | Not without the owner | Owner |

## Resource Bounds

| Input/output | Bound | When exceeded |
|---|---|---|
| Pre-ship patches | Existing `review.max_diff_kb` | Refuse before reviewer launch |
| Custom stdout/stderr and duration | 2 MiB / 8 MiB / `review.timeout` | Stop the process tree; no report or pass |
| Operator YAML and projected TOML | 64 KiB each | Fail closed before command execution |
| Review progress | Existing FULL setting; 2 default pre-ship and consecutive baseline rounds | Existing respective owner handoffs |

## Flow & State Gaps

- Selection is not authorization: direct `run` rereads trusted registration and validates it; saved selection is receipt data. A removed registration cannot launch via stale selection.
- Invalid responses never turn into a successful empty review. Pre-ship records still name exact heads and design output is written after validation.
- For a resumed pre-ship review use the trailers, not lost machine-local review records, to decide whether another fix is allowed.
- A roadmap baseline keeps the earlier requirements for prior findings and user override; the cap does not affect a fresh streak after an approved baseline changes.

## Mechanism Ledger

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Operator-owned registration file | Yes | Repo YAML must not grant an arbitrary execution path | A platform-owned command registry with the same authority |
| Narrow Codex provider projection | Yes | Preserve fixed isolation while reusing provider configuration | A documented native allowlist for config layers |
| Per-CLI read-only sandbox for custom commands | No | A generic launcher cannot infer safe flags and tools | A portable sandbox contract supported by all target platforms |
| New round progress record | No | Existing Git trailers and baseline workflow already track the two counters | Loss of a counter that cannot be reconstructed at its existing seam |

## Risks / Trade-offs

- Only register trusted, read-only adapters. Specwright checks executables and absolute-path arguments. The command still inherits the agent's environment, including values such as `NODE_OPTIONS` and `PYTHONPATH`, and Specwright does not confine the command's tools or inspect other dependencies. Use custom commands only from a trusted host session.
- Explicit Codex provider reuse can send review content to a different endpoint. Document the endpoint and environment-auth scope; unsupported executable credentials fail rather than falling back to another provider.
- No new live OMP or agy review. The unchanged native OMP list is covered by its existing argv test; agy interactions stay stubbed.

## ADRs

- **In force, constraining this change:** 0007, 0035, 0038, 0044, 0048.
- **To record during apply:** ADR 0049, operator-owned reviewer registration and containment of trusted paths outside reviewed workspaces. Amend 0007 and 0035 for custom route authority and Codex provider projection. Keep fixed isolation for built-ins and do not amend 0048.
