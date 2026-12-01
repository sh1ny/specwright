# 0048. Opt-in `agy` reviewer route and its isolation limits

- Status: accepted
- Date: 2026-12-01
- Supersedes: —
- Amends: 0007 (accepted reviewer route list), 0035 (per-run isolation and refused-tool boundary for `agy`)

## Context

Specwright's reviewer routes (`codex`, `claude`, `omp`) run isolated, read-only cross-model reviews (ADRs 0007 and 0035). Antigravity CLI (`agy`) supports headless execution (`--input-format stream-json --output-format stream-json`), session-scoped `--settings` permission rules, `--add-dir`, `--disable-slash-commands`, `--json-schema`, and `agy models`. However, `agy 1.5.21` has no `--tools` allowlist flag, no `--ephemeral` switch, and no per-run flag to disable hooks, global rules, `GEMINI.md`/`AGENTS.md`, or plugins.

## Decision

- **Add `agy` as an opt-in reviewer route (amends 0007).** `review.order` accepts `codex`, `claude`, `omp`, and `agy`. The default `review.order` remains a separate `[codex, claude, omp]` constant so users who leave `review.order` unset do not silently start sending diffs to `agy`. When `--runtime agy` runs and `agy` appears in `review.order`, selection skips `agy` with reason `current runtime`.
- **Fixed core and probe.** `agy` requires version `1.5.21` or newer (`agyMinVersion`) and probes sign-in and optional model availability solely through the documented `agy models` subcommand (never reading Antigravity credential or token files). The route passes `--input-format stream-json`, `--output-format stream-json`, `--disable-slash-commands`, `--add-dir <checkout>` (plus `--add-dir <store>` when store-backed), `--json-schema` for pre-ship, and a temporary `--settings` file denying `write_file(*)`, `command(*)`, `read_url(*)`, `execute_url(*)`, `download_url(*)`, and `mcp(*)`. `review.routes.agy` accepts only `args` and refuses all 28 flags of `agy 1.5.21`.
- **Workspace hooks, plugins, and MCP servers fail closed before launch.** Because `agy 1.5.21` has no documented per-run switch to disable workspace hooks (`hooks.json`), workspace plugins (`plugins/`, `plugins.json`), or workspace MCP server configs (`mcp_config.json`, whose stdio `command` starts before `mcp(*)` tool rules apply) under Antigravity's `.agents/`, `.agent/`, `_agents/`, or `_agent/` roots, Specwright checks for these entries before launching `agy`. `select` checks the code checkout (`cwd` up to its git root) and skips `agy` with a reason naming that path so selection moves to the next route. Direct `run --route agy` checks the reviewed directory (including the pre-ship tip snapshot when it differs from `HEAD`, and `--store` when store-backed) and exits 1 (`agy_workspace_config`) before starting `agy`. Specwright never edits, moves, or hides workspace files.
- **Documented isolation limits (amends 0035, C2).** Under `agy`'s `Deny > Ask > Allow` precedence across Global, Project, and Shared scopes, `--settings` `permissions.deny` blocks model file writes, model command tools, URL/browser actions, and MCP tool calls. The following remain outside `permissions.deny` in `agy 1.5.21`:
  - User-level global hooks (`~/.gemini/config/hooks.json`), global plugins (`~/.gemini/config/plugins/`), and global MCP servers (`~/.gemini/config/mcp_config.json`) still load outside `permissions.deny` (user-owned machine config, outside the repo threat model).
  - Global rules and project rules (`GEMINI.md`/`AGENTS.md`) still load.
  - Non-permissioned tools (`search_web`, MCP `list_resources`/`read_resource`, `invoke_subagent`, `schedule`, `delete_knowledge`, and others outside the seven `permissions.md` action namespaces) remain mounted. Specwright's `AgyStreamScanner` stops the `agy` process tree and fails closed (`status: invalid`, exit 3, writing nothing) as soon as a `step_update` in `agy`'s stdout stream executes any tool outside the read-only local set (`read_file`, `view_file`, `grep_search`, `find_by_name`, `list_dir`, `list_permissions`, `finish`) without `Matches user-configured deny rule` (any deny-covered tool state other than `ACTIVE` or `ERROR` also fails closed; recheck when bumping `agyMinVersion`). This check is after the fact for that first call (the request has already reached the network or MCP) and sees only tool steps echoed in `agy`'s own stdout stream (not un-echoed subagent calls).
  - Headless runs have no ephemeral flag in `agy 1.5.21`, so conversation history may persist under `agy`'s state directory.
  - When `review.models.agy` is unset, `agy 1.5.21` omits `init.model`, so receipts record `actual_model: unknown` and cross-model family cannot be verified unless `review.models.agy` is set.

**Rejected: adding `agy` to the default `review.order`,** because its isolation boundary is weaker than `codex`, `claude`, and `omp` and requires explicit user opt-in. **Rejected: overriding `HOME` or `USERPROFILE` to hide hooks and rules,** because that breaks `agy`'s cached sign-in and keyring lookup. **Rejected: inventing undocumented `--settings` rules,** because Specwright uses only documented `agy` interfaces.

## Consequences

- Teams running Claude Code, Codex, or OMP can opt into `agy` as a cross-model reviewer by listing `agy` in `review.order`.
- Receipts record the six deny rules in `disabled` and the count of deny-rule `TOOL_ERROR` steps in `denied_attempts`.
- Reversal cost: medium. Changing the default order or tightening `agy` isolation if upstream adds `--tools`, `--no-hooks`, or `--ephemeral` flags is straightforward, but data sent by an opted-in run cannot be recalled.
