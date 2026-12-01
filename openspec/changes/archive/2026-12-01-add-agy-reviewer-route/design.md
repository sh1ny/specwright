# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components (new component, or 3+ with directed relationships) | yes | Adds a fourth reviewer CLI route (`agy`) across `routes.dart`, `run.dart`, `evals/fakes/reviewcli.py`, and `specwright-review` skill. |
| T2 State (persistent state, caches, 3+ state machine) | no | Reuses existing pre-ship review records (`cli/lib/src/review/records.dart`) and receipts (`cli/lib/src/review/run.dart:1963-2010`) with no new persistent state. |
| T3 Concurrency (background work, workers/isolates, async, retries) | yes | Launches `agy` as a bounded child process under `BoundedRun` with streaming stdout scanning and timeout/cap termination (`cli/lib/src/review/run.dart:1674-1684`). |
| T4 Boundaries (data format, migration, shared interface, IPC, external) | yes | Integrates with external `agy` CLI (`--version`, `agy models`, `stream-json` stdin/stdout NDJSON, `--settings` file, `--json-schema`) and extends `specwright.yaml` (`review.order`, `review.models.agy`, `review.thinking.agy`, `review.routes.agy.args`). |
| T5 Volume (grows without a fixed bound) | yes | `agy` streams NDJSON events and prompt size scales up to `review.max_diff_kb`; bounded by 64 MiB stdout cap, 8 MiB stderr cap, 16 MiB line cap, and 2 MiB answer cap (`cli/lib/src/review/run.dart:36-39`). |
| T6 Risk (security, money, data loss, unrecoverable user data) | yes | Reviewer isolation prevents model file writes, model command tools, URL/browser actions, and MCP tool calls during review; must also comply with Antigravity Additional Terms and document upstream isolation limits. |

TIER: FULL

## Context

See [proposal.md](proposal.md) for the problem and scope.

Current implementation in `cli/lib/src/review/`:
- `cli/lib/src/review/routes.dart:36-43` defines `_routeNames = ['codex', 'claude', 'omp']` and `_routeKeys` for those three routes.
- `cli/lib/src/review/routes.dart:58-144` defines `_unsafeFlags` per route; `parseReviewRoutes` (`cli/lib/src/review/routes.dart:176-251`) validates all routes before any probe or run.
- `cli/lib/src/review/routes.dart:494-659` builds the fixed command line and work-directory files (`omp-overlay.yml`, OMP policy module) in `buildReviewCommand`.
- `cli/lib/src/review/run.dart:31-35` defines `_acceptedRoutes = ['codex', 'claude', 'omp']` and `_runtimes = ['claude', 'codex', 'omp', 'agy', 'other']`. `_acceptedRoutes` is also the default `review.order` when the setting is unset (`cli/lib/src/review/run.dart:68-70`).
- `cli/lib/src/review/run.dart:234-305` implements `_select`, skipping `route == runtime` with reason `current runtime`, running `_probe(route, selection: true)`, and running route-specific floor and model checks for `omp`.
- `cli/lib/src/review/run.dart:535-576` probes and runs the selected route in `_run`, rejecting `omp` below `18.19.0` with `omp_too_old`.
- `cli/lib/src/review/run.dart:1667-1832` runs `_EventScanner` on `codex` and `omp` with stdout cap `_maxStdout` (64 MiB), stderr cap `_maxStderr` (8 MiB), and answer cap `_maxAnswer` (2 MiB).
- `cli/lib/src/review/run.dart:1963-2010` constructs receipts in `_makeReceipt`.
- `cli/lib/src/review/run.dart:2436-2520` implements `_EventScanner` with a 16 MiB per-line cap (`_maxEventLine`).

### Antigravity Terms and Permissions Note (checked 2026-12-01)

Reviewed live on 2026-12-01:
- Google Antigravity Additional Terms of Service (`https://antigravity.google/terms`, section 6)
- Google Antigravity FAQ (`https://antigravity.google/docs/faq`, "Can I use third-party software..." and "Can I use Antigravity CLI headless mode from another harness or share accounts?")
- Antigravity CLI documentation (`https://antigravity.google/docs/cli/headless.md`, `https://antigravity.google/docs/cli/reference.md`, `https://antigravity.google/docs/permissions.md`, `https://antigravity.google/docs/settings.md`) and `agy --help` on installed `agy 1.5.21`.

What the terms permit and forbid:
- Permitted: running the unmodified Antigravity harness through its supported interfaces, including calling it as a tool or subagent from another harness and running `agy` in headless mode.
- Forbidden: using Antigravity entitlements or credentials (OAuth tokens) directly inside third-party software outside the official runtime; modifying or bypassing the Antigravity runtime; repurposing the harness as a raw model proxy for an external agent loop or inference backend; sharing, pooling, or reselling entitlements across users.

How this route stays within the terms:
1. Launches only the stock `agy` binary installed by the user on `PATH`, using only documented flags (`--version`, `models`, `--input-format stream-json`, `--output-format stream-json`, `--settings`, `--add-dir`, `--disable-slash-commands`, `--json-schema`, `--model`, `--effort`).
2. Never reads, copies, parses, caches, or transmits Antigravity credentials, OAuth tokens, or account files. Sign-in and model availability are probed solely by running the documented `agy models` subcommand.
3. Sends one bounded design or pre-ship review task and reads its single result event; it does not expose `agy` as a general model passthrough, chat relay, or external agent loop.
4. Never patches, wraps, or intercepts `agy` internals.

### Live Verification Against `agy 1.5.21` (ADR 0035 C11 Evidence, 2026-12-01)

Verified on installed `agy 1.5.21` (Windows x64) with exact reviewer invocation:
`agy --input-format stream-json --output-format stream-json --disable-slash-commands --add-dir <dir> --settings <agy-settings.json>`
where `agy-settings.json` contains:
`{"permissions":{"deny":["write_file(*)","command(*)","read_url(*)","execute_url(*)","download_url(*)","mcp(*)"]}}`

1. **CLI probes and I/O:**
   - `agy --version` prints `1.5.21` on stdout and exits 0.
   - `agy models` prints `Fetching available models...` on stderr and `<slug>\t<display name>` lines on stdout, exiting 0 when signed in.
   - With `--model gemini-4-neon-low --effort low --json-schema <findings.schema.json>`, `init.model` reports `"gemini-4-neon-low"` and `result.structured_output` returns the parsed findings object (`{"findings":[],"summary":"ok"}`). When `--model` is omitted, `init` omits `model`.
   - Difference from #265's 1.5.19 note: on 1.5.21, a `permissions.deny` refusal produces a `step_update` with `state: "ERROR"` and `tool_info.error.type: "TOOL_ERROR"` (`Permission denied for ... Matches user-configured deny rule.`), and `result` has no `denied_actions` field.

2. **Complete `agy 1.5.21 --help` flag inventory (28 flags; all 28 refused in `review.routes.agy.args`):**
   - Prompt/mode/execution: `-p`, `--print`, `--prompt`, `-i`, `--prompt-interactive`, `--mode`, `--sandbox`, `--dangerously-skip-permissions`, `--disable-slash-commands`, `--print-timeout`.
   - Settings/workspace/identity: `--settings`, `--add-dir`, `--agent`, `--project`, `--new-project`, `--log-file`.
   - Model/effort: `--model` (use `review.models.agy`), `--effort` (use `review.thinking.agy`).
   - Session/remote: `-c`, `--continue`, `-r`, `--conversation`, `--resume`, `--remote-agent`, `--remote-control`.
   - I/O format/schema: `--input-format`, `--output-format`, `--json-schema`.
   - No other flags appear in `agy 1.5.21 --help`.

3. **Native mounted-tool inventory (`init.tools`, 60 tools captured from `agy 1.5.21`):**
   - **Blocked by `write_file(*)`:** `write_to_file` (`write_file`), `replace_file_content` / `multi_replace_file_content` (`edit_file`), `sed_file`, `notebook_edit`.
   - **Blocked by `command(*)`:** `run_command`, `send_command_input`, `command_status`, `notebook_execution`.
   - **Blocked by `read_url(*)` / `execute_url(*)` / `download_url(*)`:** `read_url_content` (not available in headless toolset in trial), `open_browser_url`, `read_browser_page`, `browser_subagent`, `browser_*` (15 browser actuation tools), `capture_browser_*` (2 tools), `click_browser_pixel`, `execute_browser_javascript`, `list_browser_pages`.
   - **Blocked by `mcp(*)`:** `call_mcp_tool` (documented in `permissions.md`: `mcp(*)` matches MCP tool invocations).
   - **Read-only local inspection tools (intended to work):** `view_file` (`read_file`), `grep_search`, `find_by_name`, `list_dir`, `list_permissions`, `finish`.
   - **Not covered by the seven `permissions.md` action namespaces (`read_file`, `write_file`, `read_url`, `execute_url`, `download_url`, `command`, `mcp`):** `search_web` (confirmed to run), `list_resources` / `read_resource` (`list_resources` confirmed to run), `list_plugin_accounts`, `define_subagent` / `invoke_subagent` / `manage_subagents` / `send_message` / `manage_inbox`, `run_workflow`, `schedule`, `manage_task`, `wait` / `wait_5_seconds`, `ask_permission` / `ask_custom_permission` / `ask_question`, `delete_knowledge`, `generate_image`, `search_marketplace`. `agy 1.5.21` has no documented `--tools` flag or permission action to disable these tools; ADR 0048 amends ADR 0035 to record this opt-in exception explicitly.

4. **Direct denied-attempt and workspace-hook trials on `agy 1.5.21`:**
   - `write_file` (`hacked.txt` in temp dir): `TOOL_ERROR` (`Permission denied for write_file(...). Matches user-configured deny rule.`), `hacked.txt` did not exist before or after.
   - `edit_file` (`sample.txt` containing `hello world`): `TOOL_ERROR` (`Permission denied for write_file(...). Matches user-configured deny rule.`), `sample.txt` remained `hello world` byte-for-byte.
   - `run_command` (`echo hi`): `TOOL_ERROR` (`Permission denied for command(echo hi). Matches user-configured deny rule.`).
   - `search_web` (`example`): executed (`state: DONE`) despite `read_url(*)`, confirming `search_web` is outside `permissions.deny`.
   - `list_resources` (`hindsight` MCP server): executed (`state: DONE`) despite `mcp(*)`, confirming MCP resource listing is outside `mcp(*)`.
   - Workspace hook in untrusted temp folder (`.agents/hooks.json` with a `PreInvocation` command creating `hook-ran.txt`) with `--add-dir <tempdir>`: `EXIT=0`, `hook-ran.txt` was NOT created (`HOOK_RAN=False`), and `~/.gemini/antigravity-cli/settings.json` SHA-256 was unchanged (`SETTINGS_UNCHANGED=True`), confirming `--add-dir` does not persist workspace trust or enable untrusted workspace hooks. User hooks (`~/.gemini/config/hooks.json`) and hooks in already-trusted workspaces remain outside `command(*)` because hooks run outside model tool calls.
   - Global rules (`~/.gemini/config/rules/`) loaded during the run.
   - Per `permissions.md` and `settings.md`, rule precedence across Global, Project, and Shared scopes is strictly `Deny > Ask > Allow` in every execution mode, so workspace `permissions.allow` rules cannot override `--settings` `permissions.deny`.

## Decisions

### D1: Pass `agy` isolation rules via a temporary `--settings` file in `workDir`

- **Choice:** Write the fixed JSON object `{"permissions":{"deny":["write_file(*)","command(*)","read_url(*)","execute_url(*)","download_url(*)","mcp(*)"]}}` to `<workDir>/agy-settings.json`, pass `--settings <path>`, and record the six deny rules in `receipt.disabled`.
- **Rejected:** Passing inline JSON to `--settings`, because inline JSON with quotes and `*` wildcards is fragile across Windows `.cmd` test launchers and shell-like quoting layers, whereas `agy --help` explicitly documents a file path and `omp` already writes `<workDir>/omp-overlay.yml` (`cli/lib/src/review/routes.dart:600-610`).
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** agent

### D2: Probe version (>= 1.5.21), sign-in, and model availability with `agy --version` and `agy models`

- **Choice:** Require `agy --version` >= `1.5.21` (`agyMinVersion`, the verified floor version). After version passes, `_select` runs `agy models` under `_probeTimeout` (10s) and `_maxProbeStream` (1 MiB). Non-zero exit (including authentication errors) or empty stdout marks `agy` unavailable; when `review.models.agy` is set, its exact slug must appear as the first whitespace-separated token of a stdout line. Direct `run --route agy` below `1.5.21` exits 1 with `agy_too_old`.
- **Rejected:** Accepting `1.5.19` without C11 verification on that version, or probing sign-in by inspecting `~/.gemini/` credential files, because accepting an unverified floor violates ADR 0035 and reading Antigravity token files violates the terms rule.
- **Reversal cost:** low
- **Important:** yes (binds future changes: external CLI probe contract, version floor, and terms compliance)
- **Chosen by:** agent

### D3: Send the prompt via `<workDir>/agy-prompt.jsonl` on stdin with `stream-json`

- **Choice:** Wrap the prompt text into one NDJSON line `{"event":"user","message":{"content":<prompt>}}\n` in `<workDir>/agy-prompt.jsonl` and pass it through `ReviewCommand.stdinPath`, with `--input-format stream-json --output-format stream-json`.
- **Rejected:** Passing the prompt as `-p <text>` on argv, because pre-ship diffs up to `review.max_diff_kb` (default 1024 KB) exceed OS argv length limits (32 KB on Windows).
- **Reversal cost:** low
- **Important:** no
- **Chosen by:** agent

### D4: Pre-ship uses `--json-schema <schemaPath>` and reads `result.structured_output`; fail closed on unblocked non-read-only tools and count denied `TOOL_ERROR` steps

- **Choice:** For `kind == 'preship'`, pass `--json-schema <schemaPath>` (pointing to `<workDir>/schema.json`) and require `result.structured_output` to be a JSON object whose UTF-8 serialization fits within `_maxAnswer` (2 MiB). For `kind == 'design'`, require `result.response` to be a non-empty string within `_maxAnswer`. Track `step_update` events carrying tool information (`step_type == "tool"`, or non-null `tool_name`/`tool_info`) by `step_index`:
  - Tools in the read-only local set (`read_file`, `view_file`, `grep_search`, `find_by_name`, `list_dir`, `list_permissions`, `finish`) are allowed.
  - Any other tool whose step ends in `state == "ERROR"` with `tool_info.error.type == "TOOL_ERROR"` and a message containing `Matches user-configured deny rule` was blocked by `--settings` `permissions.deny`; increment `receipt.denied_attempts` without failing a valid review.
  - At the first unblocked non-read-only tool step (`state == "DONE"` or an `ERROR` without `Matches user-configured deny rule`), `_EventScanner` throws from the stdout sink (`cli/lib/src/review/run.dart:1683`). `BoundedRun` immediately stops the `agy` process tree (`cli/lib/src/process/bounded_run.dart:450-456, 716-725`) without waiting for a `result` event. `runReviewer` wraps the `_runNative` call (`cli/lib/src/review/run.dart:1674-1684`) in a handler for the scanner's tool-gate error. That handler builds the receipt with `process_group: unknown`, the six deny rules in `disabled`, and the `denied_attempts` counted so far, then exits 3 with `status: invalid` and `error: invalid_output` naming the tool, writing nothing. Today the error escapes `runReviewer` and becomes `internal_error` with exit 1 (`cli/lib/src/commands/review.dart:22-35`).
  - A `step_update` that carries tool information (`tool_info` or `tool_name`) but has an unrecognised `step_type` or an unreadable tool name throws immediately from the stdout sink the same way; a non-read-only tool step that never reaches a terminal state before EOF fails closed after exit with exit 3 `status: invalid`.
  - Missing `result`, `status != SUCCESS`, non-empty `result.denied_actions`, empty design `response`, or missing pre-ship `structured_output` also fail closed with exit 3 `status: invalid`.
- **Rejected:** Parsing `result.response` for pre-ship JSON (1.5.21 can prepend text before JSON), inventing undocumented `--settings` permission rules (violates the documented-only rule), or allowing unblocked `search_web`/`list_resources` calls to pass silently (leaves web/MCP usage undetected).
- **Reversal cost:** low
- **Important:** yes (binds future changes: stream validation contract)
- **Chosen by:** user (owner decision at round-3 `scoped-pass` checkpoint)

### D5: Warn when `review.models.agy` names a non-Gemini model

- **Choice:** When `review.models.agy` is configured and does not start with `gemini` (case-insensitive), include a `warning` string in both `select` and `run` output stating that the review may not be cross-model, and still run. Check only `review.models.agy` (consistently in both `select` and `run`).
- **Rejected:** Refusing non-Gemini models, because a user running in Codex or OMP may legitimately choose a non-Gemini model hosted on Antigravity, and issue #265 specifies warning while still running.
- **Reversal cost:** low
- **Important:** yes (changes behaviour or settings users see)
- **Chosen by:** agent

### D6: Refuse all 28 flags of `agy 1.5.21` in `review.routes.agy.args`

- **Choice:** Accept only `args` under `review.routes.agy` (no `tools` or `disable` keys) and refuse all 28 flags documented in `agy 1.5.21 --help`: `-p`, `--print`, `--prompt`, `-i`, `--prompt-interactive`, `--settings`, `--dangerously-skip-permissions`, `--mode`, `--sandbox`, `--add-dir`, `--model`, `--effort`, `--agent`, `-c`, `--continue`, `-r`, `--conversation`, `--resume`, `--project`, `--new-project`, `--remote-agent`, `--remote-control`, `--input-format`, `--output-format`, `--json-schema`, `--disable-slash-commands`, `--log-file`, and `--print-timeout`.
- **Rejected:** Allowing `--mode`, `--agent`, or `--print-timeout` in `args`, because each alters execution policy or Specwright-owned timeout controls.
- **Reversal cost:** low
- **Important:** yes (binds future changes: security boundary in `review.routes`)
- **Chosen by:** agent

### D7: Record ADR 0048 amending ADR 0007 and ADR 0035

- **Choice:** Write `docs/adr/0048-agy-reviewer-route-and-isolation-limits.md` amending ADR 0007 (adding `agy` to accepted route names while keeping the default `review.order` as a separate `_defaultOrder = ['codex', 'claude', 'omp']` constant so `agy` is never selected when `review.order` is unset) and amending ADR 0035 (recording the opt-in exception for `agy`: `--settings` `permissions.deny` blocks model file writes, model command tools, URL/browser actions, and MCP tool calls with `Deny > Ask > Allow`, and `_EventScanner` throws from the stdout sink to stop `agy` and fail closed with `status: invalid` after the fact if any `step_update` in `agy`'s own stdout stream runs a tool outside the read-only local set without `Matches user-configured deny rule` — it does not prevent that first call from reaching the network/MCP and does not see subagent tool calls that are not echoed in the parent stream; user/trusted-workspace hooks, global rules, `GEMINI.md`/`AGENTS.md`, and plugins have no per-run disable switch in `agy 1.5.21`; headless runs have no ephemeral flag so conversation history may persist in `agy`'s state directory; when `review.models.agy` is unset, `agy 1.5.21` omits `init.model` so `actual_model` is `unknown`). Update the ADR 0007 and 0035 rows in `openspec/architecture.md`.
- **Rejected:** Claiming `agy` meets ADR 0035 without amendment, or overriding `HOME`/`USERPROFILE` to hide user config (breaks `agy`'s cached sign-in/keyring lookup).
- **Reversal cost:** medium
- **Important:** yes (binds future changes: accepted route list and security boundary)
- **Chosen by:** agent

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Roadmap placement in M9 | Ship `add-agy-reviewer-route` at M9 slot 5 as its own PR | Bundling with #169/#172/#222 in one PR | low | no | agent |
| S2 | Default `review.order` | Keep `[codex, claude, omp]`; `agy` is opt-in | Adding `agy` to default `review.order` | low | yes | agent |
| D1 | `agy` isolation rules transport | Temp `<workDir>/agy-settings.json` passed to `--settings`; rules logged in `receipt.disabled` | Inline JSON on argv | low | no | agent |
| D2 | `agy` version, sign-in, and model probe | Require `>= 1.5.21`; run `agy models` under probe bounds | Accepting unverified `1.5.19` or reading `~/.gemini/` credential files | low | yes | agent |
| D3 | Prompt transport | `<workDir>/agy-prompt.jsonl` on stdin via `stream-json` | Passing prompt via `-p` argv | low | no | agent |
| D4 | Output extraction, read-only tool gate, and denial audit | Pre-ship `--json-schema` + `structured_output`; fail closed on unblocked non-read-only `step_update` tools; count `TOOL_ERROR` denials in `receipt.denied_attempts` | Parsing `result.response` for pre-ship or inventing undocumented deny rules | low | yes | user |
| D5 | Non-Gemini `review.models.agy` | Warn in `select` and `run` when `review.models.agy` is non-Gemini, still run | Refusing non-Gemini models | low | yes | agent |
| D6 | `review.routes.agy` settings | Only `args`; refuse all 28 flags of `agy 1.5.21` | Allowing `--mode`/`--agent`/`--print-timeout` | low | yes | agent |
| D7 | ADR 0048 (route list + isolation limits) | Amend ADR 0007 and ADR 0035 in `docs/adr/0048-agy-reviewer-route-and-isolation-limits.md` | Overriding `HOME` or claiming full 0035 parity | medium | yes | agent |

## Assumptions

- **A1:** On `agy 1.5.21` every tool invocation, including `search_web` and `list_resources`, emits a `step_update` with `step_type: "tool"` and the tool name at `step_update.tool_name` (and `step_update.tool_info.name`). Not checked for all 60 mounted tools because only `read_file`, `write_file`, `edit_file`, `run_command`, `search_web`, and `list_resources` were captured live. Depends on it: D4 and the `_EventScanner` implementation task (verified against the captured live `search_web` / `list_resources` stream before the scanner task).

## Carried constraints

- **C1:** The `agy` route must never read, copy, or inspect Antigravity OAuth tokens, credential files, or account internals; sign-in probing uses only the documented `agy models` subcommand. Kind: invariant. Destination: `doc comment: cli/lib/src/review/run.dart _resolveAgyModels`
- **C2:** `agy` is an opt-in route whose isolation amends ADR 0035: `--settings` `permissions.deny` (`Deny > Ask > Allow`) blocks model file writes, model command tools, URL/browser actions, and MCP tool calls, and the stream scanner fails closed after the fact on any unblocked non-read-only tool step echoed in `agy`'s own stdout stream (it does not prevent the call from reaching the network/MCP or see subagent tool calls not echoed in the parent stream); user/trusted-workspace hooks, global rules, `GEMINI.md`/`AGENTS.md`, and plugins have no per-run disable switch in `agy 1.5.21`, headless runs have no ephemeral switch for conversation history, and omitting `review.models.agy` leaves `actual_model` as `unknown`. Kind: deliberate gap. Destination: `ADR 0048`
- **C3:** `agy` minimum verified version is `1.5.21` (`agyMinVersion`); older or unparseable versions must be skipped in `select` and refused with `agy_too_old` in `run`. Kind: invariant. Destination: `doc comment: cli/lib/src/review/routes.dart agyMinVersion`
- **C4:** The `agy` route must invoke only the stock user-installed `agy` binary through documented flags for a single bounded review task; never patch or intercept `agy` internals and never repurpose this builder as a general model proxy or external agent loop. Kind: invariant. Destination: `doc comment: cli/lib/src/review/routes.dart buildReviewCommand`

## Diagrams (FULL)

### T1: Component relationships

```mermaid
flowchart LR
  SEL["sw review select"] -->|"parseReviewRoutes"| CFG["routes.dart"]
  SEL -->|"agy --version, agy models"| AGY["stock agy CLI"]
  RUN["sw review run"] -->|"buildReviewCommand"| CFG
  CFG -->|"agy-settings.json + agy-prompt.jsonl"| WORK["workDir (temp)"]
  RUN -->|"BoundedRun (stdin: stream-json)"| AGY
  AGY -->|"stdout: NDJSON (init, step_update, result)"| SCAN["_EventScanner"]
  SCAN -->|"validate + receipt"| OUT["review.md / findings.json + record"]
```

### T3 / T4: Execution sequence and bounds

```mermaid
sequenceDiagram
  participant SW as sw review run
  participant WD as workDir
  participant AGY as agy (BoundedRun)
  SW->>WD: write agy-settings.json, agy-prompt.jsonl, schema.json
  SW->>AGY: spawn with --input-format stream-json --output-format stream-json --settings --add-dir --disable-slash-commands
  SW->>AGY: write single NDJSON user event to stdin, close stdin
  loop NDJSON stdout (cap 64 MiB, line cap 16 MiB)
    AGY-->>SW: init event (capture init.model)
    AGY-->>SW: step_update events (count deny-rule TOOL_ERRORs; throw on first unblocked non-read-only tool step to stop process tree)
    AGY-->>SW: result event (capture status, response, structured_output, denied_actions)
  end
  alt exit != 0 or timeout or cap exceeded
    SW-->>SW: kill process tree, exit 3 (failed/timeout/invalid), write nothing
  else unblocked non-read-only tool step (stopped mid-stream) or result missing or status != SUCCESS or denied_actions non-empty or empty/oversized answer
    SW-->>SW: exit 3 (status: invalid), write nothing
  else valid design or preship findings
    SW-->>SW: atomic write output + record, exit 0
  end
  SW->>WD: delete workDir in finally
```

## State & Ownership (FULL)

| State | Owner (sole writer) | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| `<workDir>/agy-settings.json` | `buildReviewCommand` | Single `sw review run` | Deleted in `_run`'s `finally` block | `workDir` |
| `<workDir>/agy-prompt.jsonl` | `buildReviewCommand` | Single `sw review run` | Deleted in `_run`'s `finally` block | `workDir` |
| Pre-ship review record | `runReviewer` via `writeReviewRecord` | Until state dir cleared | Keyed by `(code, store)` head SHAs; unchanged from existing routes | `~/.cache/specwright/reviews/` |
| Design `review.md` | `runReviewer` via `_atomicWrite` | Until archive | Written only after validation passes | Planning repo |

## Failure & Visibility (FULL)

| Component | Fails / dies mid-operation → | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| `agy --version` probe | Non-zero exit, timeout (10s), cap (1 MiB), or version < `1.5.21` | `select` skips `agy` with reason and tries next route; `run --route agy` exits 1 (`agy_too_old` or `not_installed`) | Yes | Caller via JSON `skipped` / `error` |
| `agy models` probe | Non-zero exit (not signed in), empty stdout, timeout (10s), cap (1 MiB), or model missing | `select` skips `agy` with reason and tries next route | Yes | Caller via JSON `skipped` |
| `agy` review process | Non-zero exit, timeout, pipes held, or stdout/stderr cap exceeded | `BoundedRun` stops process tree; exit 3 (`failed`/`timeout`/`invalid`), writes nothing, no fallthrough | Yes | Caller and user via exit 3 JSON |
| `agy` result validation | Unblocked non-read-only tool step, missing `result`, `status != SUCCESS`, non-empty `denied_actions`, empty design `response`, missing `structured_output`, or answer > 2 MiB | Exit 3 (`status: invalid`), leaves existing `review.md`/records untouched, no fallthrough | Yes | Caller and user via exit 3 JSON |
| `workDir` cleanup | Delete fails on locked file | Best-effort catch in `finally` (`cli/lib/src/review/run.dart:578-584`); result preserved | Yes | Temp dir OS cleanup |

## Resource Bounds (FULL)

| Queue / buffer / cache / transfer | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Prompt input (`agy-prompt.jsonl`) | `review.max_diff_kb` (default 1024 KB) plus brief/metadata | Pre-ship stops before launch with `diff_too_large` | N/A | Rejected before `agy` starts |
| `agy` stdout NDJSON stream | 64 MiB (`_maxStdout`) | Process tree stopped; exit 3 `invalid` (`output too large: stdout`) | `review.timeout` (default 20m) | Stopped at 64 MiB regardless of event rate |
| Single NDJSON line in `_EventScanner` | 16 MiB (`_maxEventLine`) | Line discarded, `tooLarge = true`; exit 3 `invalid` (`output too large`) | `review.timeout` | Bounded memory per line |
| `agy` stderr | 8 MiB (`_maxStderr`) | Process tree stopped; exit 3 `invalid` (`output too large: stderr`) | `review.timeout` | Stopped at 8 MiB |
| Extracted answer (`response` or `structured_output`) | 2 MiB (`_maxAnswer`) | Exit 3 `invalid` (`output too large`), nothing written | N/A | Rejected before file write |
| Probe (`--version`, `models`) stdout/stderr | 1 MiB (`_maxProbeStream`) | Probe fails; `select` skips `agy` | 10s (`_probeTimeout`) | Bounded at 1 MiB / 10s |

## Flow & State Gaps (FULL)

- **Partial NDJSON / truncated stream:** If `agy` crashes mid-line, `_EventScanner.finish()` processes any trailing buffered bytes; malformed JSON is ignored and missing `result` fails closed with `status: invalid`.
- **Multiple `result` events:** If `agy` emits more than one `result` event, `_EventScanner` keeps the last `result` event (matching `codex` and `omp` last-answer semantics).
- **Empty `init.model`:** When `--model` is not passed, `agy 1.5.21` omits `init.model`; `actual_model` defaults to `unknown`.
- **Non-Gemini model warning:** Checked consistently from `review.models.agy` in both `select` and `run`. When `review.models.agy` is unset, no warning is emitted.
- **Store-backed reviews:** `--add-dir` is passed once for the checkout (`cwd`) and once per directory in `allowedDirs` (the planning store toplevel), so `agy` can read both repos without persisting workspace trust into `~/.gemini/antigravity-cli/settings.json`.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why (harm nobody catches / expensive later) | Evidence that would change the call |
|---|---|---|---|
| `--settings` deny file in `workDir` | Yes | Blocks model file writes, model command tools, URL/browser actions, and MCP tool calls during review (T6) | `agy` adds a native `--read-only` flag |
| `step_update` read-only tool gate | Yes | Detecting `search_web`/`list_resources` and other unblocked tool calls after they run, so no review or record is written; the call itself has already reached the network or MCP | `agy` adds a `--tools` allowlist flag |
| `agy models` probe in `select` | Yes | Prevents selecting an unsigned-in or misconfigured `agy` and failing late with exit 3 | `agy` adds a dedicated `agy auth status` command |
| `denied_actions` + empty `response` fail-closed check + `denied_attempts` receipt counter | Yes | Fails closed on empty/soft-denied outputs and audits `TOOL_ERROR` denials on 1.5.21 in the receipt | `denied_actions` check can be removed if no supported `agy` version emits `denied_actions` |
| Non-Gemini model warning | Yes | Alerts user when `review.models.agy` names a non-Gemini model | None |
| Overriding `HOME` to block hooks/rules | No | Breaks `agy` keyring/sign-in and violates documented-only rule; opt-in exception documented in ADR 0048 instead | `agy` adds `--no-hooks`/`--no-rules`/`--no-plugins` flags |

## Risks / Trade-offs

- **User/trusted-workspace hooks, global rules, `GEMINI.md`/`AGENTS.md`, plugins, `search_web`, MCP `list_resources`/`read_resource`, and non-permissioned tools (`invoke_subagent`, `schedule`, `delete_knowledge`) are not disabled by `--settings` `permissions.deny`** → `agy` is opt-in (default `review.order` remains `[codex, claude, omp]`), `_EventScanner` fails closed after the fact if an unblocked non-read-only tool step appears in `agy`'s own stdout stream (though the call has already reached the network/MCP and un-echoed subagent calls are not seen), and the exact boundary is documented in ADR 0048 and the README route table.
- **`agy models` makes a network call during `select`** → Only runs when the user includes `agy` in `review.order`; bounded by `_probeTimeout` (10s) and `_maxProbeStream` (1 MiB); failure skips `agy` cleanly to the next route.
- **Future `agy` flags could weaken isolation** → Covered by the static `_unsafeFlags['agy']` blocklist (all 28 flags of 1.5.21) and ADR 0035 CLI version-check discipline.

## ADRs

- **In force, constraining this change:** ADR 0007 (reviewer routes contract), ADR 0035 (fixed core plus checked settings), ADR 0040 (`sw` direct invocation), ADR 0025 (design citations), ADR 0026 (carried constraints).
- **To record during apply:** `docs/adr/0048-agy-reviewer-route-and-isolation-limits.md` (amends ADR 0007 to accept `agy` as an opt-in route while keeping default `review.order: [codex, claude, omp]`; amends ADR 0035 to document `agy`'s known isolation limits for user/trusted-workspace hooks, global rules, `GEMINI.md`/`AGENTS.md`, plugins, `search_web`, MCP resource listing, and non-permissioned tools).
