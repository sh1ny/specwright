---
name: specwright-review
description: "Reviewer routes and the pre-ship review for Specwright changes. Chooses a built-in CLI, a registered custom command, or the specwright-reviewer subagent from review.order. Uses sw to run bounded reviews and fail closed on invalid results. Pre-ship reviews main...<change branch tip>, blocks on P0/P1 findings, and governs fixes, waivers and spec amendments. Triggers: 'review before ship', FULL design or roadmap baseline review, and pre-ship calls from specwright-commit, specwright-pr and specwright-finish."
metadata:
  version: 0.45.0
---

# Specwright Review

**`<sw>`.** Specwright's own work runs in one binary, `sw`, which the install prompt places. Read `openspec/.specwright/VERSION` in the code checkout; it must be `x.y.z` with an optional `-<pre-release>` and `+<build>` suffix and nothing else. Any other value (a path, a space, an empty file, no file): stop before building any path and tell the user to rerun the install prompt. `<sw>` is `<home>/.specwright/bin/<VERSION>/sw` (`sw.exe` on Windows); `<home>` is `SPECWRIGHT_HOME` when set, else the user's home. Never run an `sw` found on `PATH`, another version's binary or a copy elsewhere. When that file does not exist, stop the step and tell the user to rerun the install prompt. Before the first other `<sw>` command of a run, run `<sw> version --json` with a 10-second tool timeout and stop unless it exits 0 in time and prints one JSON object whose `version` is `<VERSION>` and which reports interface 3: on any other result run no other `<sw>` command and tell the user to rerun the install prompt. A project at an older version, whose binary reports interface 2 or 1, stops the same way; tell the user to update this project. Any `<sw>` command that prints a `sw_mismatch` document (the binary and the project's `VERSION` differ) stops the step the same way, showing its `message`. Every `<sw>` command prints one JSON document unless its section says otherwise.

Run `<sw> review <sub>` from the code checkout. No `gh` call; one JSON document per call. Exit 0 = ok, 1 = stop (show its `message`), 2 = usage error, 3 = failed review.

## Settings

Read from `openspec/specwright.yaml`; every key is optional:

```yaml
review:
  cross_model: true          # false = the specwright-reviewer subagent only, no CLI
  order: [codex, claude, omp] # built-in or registered route names; skip the current harness
  models:                    # per route; omit = the CLI's default
    omp: "@default"          # an OMP role (@slow) or provider/id
  thinking: {}               # per route: codex reasoning effort, claude/agy --effort, omp --thinking (provider/id only)
  timeout: 20m               # per review run; the reviewer is killed after it
  max_diff_kb: 1024          # pre-ship input bound (code + store diff); over it, no review runs
  preship: true              # false = no pre-ship review and no ship/merge gate
  max_preship_rounds: 2      # positive integer; stop at this many completed fix rounds
  max_revise_rounds: 2       # positive integer; consecutive roadmap baseline REVISE verdicts
  routes:
    codex:
      disable: []            # additive; never removes fixed feature disables
      args: []               # extra argv tokens, not a shell command
    claude:
      tools: [Read, Grep, Glob]
      args: []
    omp:
      tools: [read, grep, glob]
      args: []
    agy:
      args: []               # extra argv tokens only; no tools or disable keys
```

`tools` replaces the Claude/OMP tool list; an empty list means no tools. Codex and `agy` have no `tools` setting. Codex `disable` adds to its fixed feature disables; an empty list cannot restore a disabled feature. All lists contain strings. Extra `args` cannot replace or weaken fixed isolation, tool selection, model/thinking, output capture or settings. Use `review.models`, `review.thinking` and the route's `tools` instead of their CLI flags. Known unsafe tools, protected flags and their aliases (including Codex `--yolo` and `--not-so-yolo`) stop with `route_setting_unsafe`; malformed route controls stop with `bad_route_setting`. Unsupported YAML (a plain `yes` or `no` for a boolean: write `true` or `false`) stops with `bad_settings`, naming its line. Validate every route before any CLI probe, even when `cross_model: false` or another route would run.

Refuse project overrides of Codex profile or provider settings, including `model_provider`, `model_providers` and endpoint overrides. Provider `auth.command` and `notify` programs run outside the tool sandbox. Refuse OMP `fetch` both in route settings and in the fixed hook, independently of its disabled overlay.

Codex always disables `apps`, `browser_use`, `browser_use_external`, `computer_use`, `in_app_browser`, `image_generation`, `memories`, `hooks`, `plugins`, `remote_plugin`, `tool_suggest`, `skill_search`, `skill_mcp_dependency_install`, `goals` and `sleep_tool`.

OMP must be version 18.19.0 or newer; older or unparseable versions are skipped. Its fixed overlay sets `autolearn.enabled`, `memories.enabled`, `find.enabled` and `fetch.enabled` to `false`, and it uses a private session. Never remove these controls or permit user settings, extensions or skills to restore the refused capabilities.

`agy` is not in the default `review.order`. To use it as a reviewer, set `review.routes.agy.executable` in operator settings and add `agy` to the project order. Specwright validates the absolute executable outside the workspaces and never looks up `agy` on `PATH`. Missing operator approval skips the route in `select` and stops a direct `run`; an invalid configured path stops either command before a probe.

`agy` must be version 1.5.21 or newer and probes sign-in and optional `review.models.agy` through `agy models` (never reading credential files). Workspaces with `hooks.json`, `mcp_config.json`, `plugins.json`, or `plugins/` under `.agents/`, `.agent/`, `_agents/`, or `_agent/` skip `agy` in `select` (code checkout) and fail closed (`agy_workspace_config`) before launch in `run` (reviewed checkout, pre-ship snapshot, and store). It runs `stream-json` stdin/stdout with `--disable-slash-commands`, `--add-dir`, `--json-schema` (pre-ship), and a temporary `--settings` file denying `write_file(*)`, `command(*)`, `read_url(*)`, `execute_url(*)`, `download_url(*)`, and `mcp(*)`. Unblocked non-read-only tool steps in stdout stop the process and fail closed (`status: invalid`). Known limits (ADR 0048): user-level global hooks (`~/.gemini/config/hooks.json`), global plugins (`~/.gemini/config/plugins/`), global MCP servers (`~/.gemini/config/mcp_config.json`), global rules, `GEMINI.md`/`AGENTS.md`, headless conversation history, and unset-model reporting (`actual_model: unknown`); `search_web` and MCP `list_resources` can run before the stdout gate stops `agy`, so a query from a private diff can leave the machine before the run fails. A non-Gemini `review.models.agy` warns and still runs.

## Routes

Every review (design or pre-ship) picks its reviewer the same way:

1. **Select:** `<sw> review select --runtime <runtime>` (store-backed: `--store <store toplevel>`). Name the current harness (`claude`, `codex`, `omp`, `agy` or a registered custom name); `other` skips nothing. In Antigravity, pass `--runtime agy`. Save the JSON as `--selection` for `run` or `record`. Exit 1 for invalid settings or an unknown `review.order` name: stop and show the message.
2. **CLI route** → `run` (below). `<sw> review` builds the fixed built-in command or runs the operator's registered command. Never assemble or change reviewer argv yourself.
3. **`subagent`** → dispatch the native `specwright-reviewer` by name in the running harness. Give it file paths, never your reasoning, and validate what it wrote with `record` (below). If no such role is available, stop and tell the user. Never use another harness's definition, a generic agent, another CLI or an external worker as this fallback.
   Specwright does not ship a Codex `specwright-reviewer` agent. In Codex, if no compatible fallback is installed, tell the user to enable cross-model review and put an available external reviewer in `review.order`. Never review in the authoring context.
   In Antigravity, use `invoke_subagent` for `specwright-reviewer` only when it appears in the loaded `<subagents>` catalog. Retain its conversation ID and wait for the worker to finish before checking the report. The launch receipt is not a result. If dispatch fails or the finished worker's report is missing or invalid, stop without replacing any published review, recording a pass or selecting another route. If it stalls, cancel it through Antigravity and confirm it has stopped. Its permissions are not CLI-route isolation.
4. **Background.** A CLI review can run up to `review.timeout`. Start `run` in the background (Claude Code: `run_in_background`; other harnesses: their background or blocking exec) and wait for it to finish; do not poll it.
5. **Exit 3 is a failed review** (`status: invalid`, `timeout`, or the reviewer crashed): nothing was reviewed. Never try the next route, never review the change yourself, and never treat it as a pass. Report the route, the status and the error, and offer to run it again. A failed pre-ship review stops ship and the local merge until a review passes.
6. **Receipt.** Report the receipt from the output: route, skipped routes and reasons, requested and actual model and level (`unknown` when the CLI does not say), effective tools, feature disables, extra args and overlay. OMP also reports `policy_id` and `policy_sha256` for the exact fixed module. `process_group` says how the reviewer's processes were held together (`job` on Windows, `session` on POSIX); `none` (with `process_group_reason`) means Windows could not make a job object, and a stopped reviewer's tree was then stopped from the reviewer's own process.

## OMP target boundary

With `--no-extensions` retained, Specwright loads exactly one fixed Specwright-owned `--trusted-extension` module inside OMP. User trusted-module arguments are refused; there is no custom policy setting or separate production interpreter. The hook rejects tool-directed remote targets before dispatch, including encoded, compound and aliased forms; optional `lsp` is restricted to its nine read-only actions. The fetch overlay also disables HTTP reads.

For a single bare extensionless open-ended read selector, the hook schema-replaces the path with its explicit local form (`README:50-` → `./README:50-`) and checks that effective input before dispatch. Widening only the guard regex is unsafe because native opaque-resource routing can remain reachable. Compound/encoded/aliased ambiguity still fails closed.

This is not an OS network or filesystem sandbox. Provider transport, underlying filesystem mounts, trusted native tools and language servers remain outside the lexical target boundary. Do not present the tool policy as a general no-network guarantee.

## CLI version checks

Before accepting a changed reviewer CLI, apply ADRs 0035 and 0036:

1. Record its version, exact argv and effective settings. Capture native tool definitions and the complete mounted-tool inventory. Prove their equivalence to the exact reviewer invocation in that version's source, accounting for diagnostic/RPC defaults, settings sources and tool mounting. Use version-matched source instrumentation when the CLI exposes no complete native capture.
2. Check refused capabilities against both captures. Add new writing, execution, network, agent-starting or memory tools to the route's refused list; extend fixed feature disables as needed. Inspect CLI option aliases and add aliases of protected flags to the static refused-flag lists.
3. Obtain direct child denied-write evidence, not a parent-relayed report. Keep all fixed isolation flags, including Codex's `--ephemeral` and `-s read-only`; request `fork_turns="none"` for the fresh child. Record the actual denied attempt and `git status --porcelain` before and after; the output must be unchanged.
4. For OMP, replay the production module with actual native tool calls. Pair every remote request with its tool error or denial; cover HTTP(S), SSH, encoded and compound targets, aliases, selectors and optional LSP actions. Count every accepted TCP connection, not only completed HTTP requests: both counters must be zero. Show successful local read, grep and glob results, including content, literal delimiters, selectors and multiple roots. Inject module-load and callback failures and prove that affected calls fail closed. Record the effective overlay, module identity/digest and matching controller receipt.
5. Model-authored lists and refusals are corroboration only. Missing proof or an infrastructure failure does not pass; stop dependent work.

Policy tests use Node 22 as development-only tooling; Node is not a production dependency. The emitted module runs in OMP's own runtime.

## Design reviews

The schema's review step (FULL tier) and the `specwright-roadmap` baseline review use the routes above. Only for the FULL change-design review, follow its schema instructions for `design-step`, pass `--change-review` to each of the calls below, and supply `--out <review file>` and `--branch <code change branch>` on scratch allocation. Also supply the branch on the CLI run. The CLI adds declared standing-rule text and any full-review instruction after an owner choice automatically; for the subagent, include `standing_requirements` and `review_instruction` verbatim when the scratch call returns them. Pass `--repairs <short summary>` when publishing a later round. The checkpoint is not a tasks/apply or pre-ship gate. Roadmap baseline calls do not use these options.
- **CLI route:** write the review request (the same request the review step describes: the files to read, the installed project skills that apply, the review template) to a temp file, then `<sw> review run --kind design --route <route> --prompt-file <request file> --out <review file> --change <change-name> --selection <select output>` (store-backed: `--store <store toplevel>`, so the Claude route can read the planning files). `<review file>` is the change's `review.md`; for the roadmap baseline it is `openspec/architecture-review.md` and `<change-name>` is `baseline`. The script writes it only after the output has exactly one `VERDICT: <v>` line (`<v>` is `APPROVE`, `APPROVE_WITH_CHANGES` or `REVISE`) and exactly one `CHANGES_APPLIED: <c>` line (`no` or `yes` after `APPROVE_WITH_CHANGES`, `n/a` after the other two); `BLOCKED`, `USER_OVERRIDE`, `SKIPPED_LIGHT`, `DEFERRED`, `WAIVED` or any other value is invalid, and the error names it. On exit 3 the file is untouched.
- **`subagent`:** first ask the script for a result file, `<sw> review record --kind design --change <change-name> --scratch`, which prints `scratch`, a fresh result file under the state dir, outside the change. The `specwright-reviewer` agent writes its review to that file, never to the review file. Then `<sw> review record --kind design --change <change-name> --result <scratch> --out <review file> --route subagent --selection <select output>`: it writes `<review file>` atomically only when the review validates (the same check as above) and removes the scratch file. Report its `receipt` (Routes step 6). Exit 3 → the review is invalid: `<review file>` is left as it was (an earlier review stays), the output names the scratch file, the tasks step does not start; run the review again. Bare `record` without `--out` still validates a file in place, but design reviews do not use it.

**Operator settings.** Only the operator sets `SPECWRIGHT_REVIEW_CONFIG` to the absolute path of a local YAML file outside the reviewed repos. It may register a custom `review.routes.<name>` with `command` (absolute executable and literal arguments) and `output: text|json`, opt Codex in with `review.routes.codex.user_config: true` and optional `profile`, or approve Antigravity with `review.routes.agy.executable`. Do not add these settings to the project file. Select never probes a custom command. Only register trusted commands that enforce read-only access. The launcher limits time and output but does not sandbox custom tools or remove the inherited environment.

Custom commands get the prompt on stdin and start outside the repositories. If the temp directory resolves inside a reviewed repo, `run` stops before launch. `SPECWRIGHT_REVIEW_KIND` is `design` or `preship`; `SPECWRIGHT_REVIEW_CODE` gives the code view, and `SPECWRIGHT_REVIEW_STORE` gives the store when supplied. For `text`, print design Markdown or the pre-ship findings JSON directly. For `json`, wrap the Markdown string or findings object in `{"result": ...}`. The receipt gives `custom_output` without the operator's argv.

**Codex config.** Codex always receives `--ignore-user-config`. By default `sw` forwards only a plain-name `[windows] sandbox` from its user config on Windows, when usable. Opt-in imports the model, reasoning level and selected provider's supported settings. Only a profile named in the operator file is applied. Require HTTPS except for `127.0.0.1`, `::1` and `localhost`. User hooks, MCP, plugins and command-backed provider credentials are never loaded. Project model and thinking settings still take precedence. An unusable opt-in config stops selection before the availability probe, even if Codex isn't installed. Show the refusal rather than retrying. The receipt marks `codex_user_config` without printing provider settings.

## Pre-ship review

Reviews the finished change, `<main>...<branch>` of the code repo (the tip of the change branch, which is HEAD on Git and jj) and, store-backed, of the store, before the change's first PR or a local merge. With `review.preship: false`, skip this whole section and the gate.

**Branch.** Every `<sw> review` call below that reads the change takes `--branch <prefix>/<change-name>` (the roadmap's `<branch>` for a roadmap branch, such as `docs/project-baseline`). The script resolves `refs/heads/<branch>` itself on every call for the diff, the record key, the `Preship-Round` count, the after-archive lookup, `heads_moved`, `gate` and `waive`; never pass a SHA. On GitButler HEAD is the workspace commit or another applied branch, so `--branch` is required there: without it the script stops with a usage error naming `--branch` and no review runs. On Git and jj pass it too; the tip equals HEAD, so ranges and record keys are the same as without it. Store-backed, the store side reads the store's HEAD (`--store-branch <name>` names its branch when needed).

**When.** `specwright-commit` step 3 runs this once every task is committed. `specwright-pr` ship and `specwright-finish` check the **gate** first. On `missing`, start at step 1. On `blocked`, start at step 3 with the current open findings.

1. **Review.** Resolve the planning repo as the calling skill does. Select (Routes step 1), then:
   - CLI route, in the background: `<sw> review run --kind preship --route <route> --change <change-name> --branch <prefix>/<change-name> --out <findings file> --base <main> --prefix <P> --selection <select output>`, store-backed adding `--store <store toplevel> --store-base <store main>`. `<P>` is the planning prefix, as `specwright-pr` defines it (default `openspec`, relative to the code toplevel). The script builds the input itself (both diffs, the changed files, the change's artifact paths, `references/brief.md`), checks it against the findings schema, and records the result for the reviewed head.
   - `subagent`: first `<sw> review preflight --kind preship --change <change-name> --branch <prefix>/<change-name> --base <main> --prefix <P>` (store-backed: `--store <store toplevel> --store-base <store main>`) and save its output. It applies `review.max_diff_kb` to the same combined diff `run` reads, before any reviewer starts (exit 1 `diff_too_large`: handle it as below). Allocate a fresh, nonexistent findings path per invocation in a private temporary directory. Never reuse an earlier report, even on the same head.
     Then dispatch `specwright-reviewer` in pre-ship mode with the name under review, the code base commit from `bases.code`, the change branch `<prefix>/<change-name>` (or the roadmap branch), the planning root (`root.path`) and `<P>`, the store id when the session selected a store (for `openspec list --json --store <id>`), the store toplevel and `bases.store` when store-backed, `references/brief.md`, `references/findings.schema.json` and the fresh findings path.
     Include applicable installed project skills by name and resolved `SKILL.md` path (project or user level), or say `none` if no skill applies. Do not name a `specwright-*` workflow skill.
     In Antigravity, include the preflight `bases` and `heads` and both Git repository roots. For a branch shipped by `specwright-roadmap` (`docs/project-baseline`, `docs/close-*`, `docs/pack-*`), specify `scope: roadmap` and omit the change artifacts. For an OpenSpec change, specify `scope: change` and pass the preflight `artifacts` (archived paths after an archive). Use the captured commits for the diffs and any artifacts. Other native reviewers use the preflight `artifacts` and diff `<base>...<branch>`, not HEAD.
     After the reviewer finishes, pass `record` only the file allocated for that invocation: `<sw> review record --kind preship --change <change-name> --branch <prefix>/<change-name> --result <findings file> --route subagent --preflight <preflight output> --selection <select output>` (store-backed: `--store <store toplevel>`). If it is missing, stop; do not substitute another file. If the branch tip moved since preflight, `record` exits 3 with `heads_moved` and writes nothing: run the review again.
   - Exit 1 `diff_too_large` → no reviewer ran. Report the size and ask the user to raise `review.max_diff_kb` or set `review.preship: false`. Never review a cut-down diff.
   - Exit 3 → Routes step 5.
2. **Read the result.** P0/P1 findings block. If none are open, report the pass and hand back to the caller. List P2/P3 findings in the PR description. Fix them only when the user asks or in a round you are making anyway (step 5).
3. **Blocked.** Show every open P0/P1 (id, file, title). Read `<sw> review limits` for `max_preship_rounds`, then `<sw> review rounds --change <change-name> --branch <prefix>/<change-name>` (store-backed: `--store <store toplevel>`). The latter gives `n`, the highest `Preship-Round:` trailer in either repo. On error, stop and show the message. At or above the cap, stop fixing and ask the user to authorize another round, waive or stop. Below the cap, proceed without asking whether to fix or waive.
   - To waive a finding, run `<sw> review waive --change <change-name> --branch <prefix>/<change-name> --prefix <P> --finding <id> --reason "<the user's reason>"` (store-backed: `--store <store toplevel>`) only after the user explicitly accepts that finding and gives a reason. Never waive a finding yourself. At a required owner decision, no answer means no pass and ship does not start. If every P0/P1 is waived, `gate` reports `pass`.
4. **Decide the round before committing.** Use the same `n+1` for the whole round. Check `spec_class` for every `category: spec` finding being addressed:
   - **clarification:** one reading fits every other scenario, and the code and tests already match it. If not, treat it as a behaviour change, never the other way round.
   - **behaviour_change:** the edit would permit different behaviour. Do not edit the spec. Ask the user whether to change the behaviour or make the code fit the spec. Get every behaviour-change decision before any fix or amendment commit in the round. Stop if an answer is missing.
5. **Apply the round.** Use `Preship-Round: <n+1>` on every fix and amendment commit in either repo. Do not recompute the number mid-round. Commit files by name under `specwright-commit`: `<sw> vcs commit --repo <toplevel> --role code --branch <branch> --message-file <msgfile> -- <files>` (store: `--repo "<store toplevel>" --role store --code "<code toplevel>"`). Fix test-first where behaviour changes, and run the affected tests.
   - Format each OpenSpec fix or amendment message as `other` using `specwright-commit`'s **Fit messages** rule. Keep existing round and amendment trailers in the final block.
   - On a clarification, edit the spec and commit `<type>(<change-name>): amend specs` with `Amendment: clarification`. Include the round trailer even when the amendment is the only fix. Run a new pre-ship review after the round's commits.
   - On an approved spec behaviour change, follow the apply drift rule: `amend specs` with `Amendment: behaviour-change`, a new design review step for FULL, then update tests and code. Use the same round trailer. If the user chose to keep the spec, fix the code to fit it instead.
   - Commit code, tests or docs fixes as `<type>(<change-name>): address pre-ship review`, one commit per changed repo, store first in a pair. Never use `address review feedback` or a `Feedback-Round:` trailer; those count PR fix rounds. Run a new pre-ship review once all round commits are in. The new head has no pass until one passes.
6. **Report:** the route and receipt, the findings by priority, what was fixed, amended or waived, and the P2/P3 findings left open.

## Gate

`<sw> review gate --change <change-name> --branch <prefix>/<change-name> --prefix <P>` (store-backed: `--store <store toplevel>`) prints `status`:
- `pass`: a record for the current head (or the head before the change's archive commit) has no unwaived P0/P1. Continue.
- `missing`: no record for this head (a new commit, another machine, a lost state dir). Run the pre-ship review.
- `blocked`: the record has open P0/P1 findings (`open`). Go to Pre-ship review step 3.
Records are machine-local (ADR 0007), so a `missing` from another checkout only costs a review.

## Archive-only check

`specwright-pr` watch runs `<sw> review archive-only --base <ready head> --head <archive head> --change <change-name> --dir <planning repo toplevel> --prefix <P>` after the archive push. `archive_only: true` means the only commit is the change's `archive change` commit and it touches only the archive paths and the synced main specs.

## Credits

The reviewer brief and findings format draw on compound-engineering's [`ce-code-review`](https://github.com/EveryInc/compound-engineering-plugin) skill and oh-my-pi's [`reviewer.md`](https://github.com/can1357/oh-my-pi) agent.
