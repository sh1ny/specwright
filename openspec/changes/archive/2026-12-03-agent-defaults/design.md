# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | The install prompt, update planner, native Codex agent definitions and apply schema interact (`README.md:114-128,316-331`; `cli/lib/src/update/plan.dart:175-196`; `schemas/specwright/schema.yaml:764-786`). |
| T2 State | Yes | Update changes which installed agent files and model values survive the stage and swap (`cli/lib/src/update/stage.dart:84-118`). |
| T3 Concurrency | Yes | Apply waits for a dispatched worker before touching task state; Antigravity already spells out the incomplete-worker path (`schemas/specwright/schema.yaml:783-787,799-805`). |
| T4 Boundaries | Yes | Codex agent roles are a new TOML input and spawn by name crosses the native tool boundary. The current agent planner only picks `.md` (`cli/lib/src/update/plan.dart:175-196`). |
| T5 Volume | No | This adds two shipped files to the existing agent copies, not a new unbounded workload. |
| T6 Risk | Yes | Wrong-harness dispatch can spend another provider's quota (#208). A worker that finishes late can still alter edits (`skills/specwright-commit/SKILL.md:43-44`). |

TIER: FULL

## Context

- The full and light OMP definitions both ship `pi/smol` (`agents/omp/specwright-implementer.md:2-6`; `agents/omp/specwright-implementer-light.md:2-6`). Stage currently keeps the installed Markdown model line without distinguishing defaults and overrides (`cli/lib/src/update/stage.dart:24-45`).
- The prompt offers Codex skills only (`README.md:114-128`) and checks all selected agent kinds against the download before any placement or recovery (`README.md:181-190`). The planner selects Markdown agents and reports unmatched Markdown agents as orphans (`cli/lib/src/update/plan.dart:175-209`).
- Apply defines native availability and post-dispatch failure for Antigravity, then uses generic availability language (`schemas/specwright/schema.yaml:764-787,799-805`). The review skill already stops Codex without a compatible fallback (`skills/specwright-review/SKILL.md:54-64`).
- The existing update test exercises real plan, stage and swap on isolated targets (`evals/update/test_update.py:223-261`). There is already a TOML dependency and parser use (`cli/pubspec.yaml:18-25`; `cli/lib/src/review/codex_config.dart:123-134`).

## Decisions

### D1: Use native role selection

- **Choice:** Require the loaded native tool to offer the full Specwright implementer by name. Codex uses `spawn_agent` with that `agent_type`, no model override and no forked authoring context. If the full role is missing, work inline. A failed dispatch or incomplete result stops the group. Keep Antigravity's catalog, invocation and failure instructions. For `subagent` reviewer fallback, require an available native reviewer by name.
- **Rejected:** Treat a definition on disk or a generic or external worker as equivalent. That can run on a different harness or omit the role's model and instructions.
- **Reversal cost:** medium
- **Important:** yes, defines who may perform delegated work
- **Chosen by:** agent

### D2: Use harness defaults for full roles and pin the light role

- **Choice:** Use OMP `"@default"` for full and keep `pi/smol` for light. Let Codex full inherit native subagent settings and pin its light twin to `gpt-6-luna` at `high`. The pin is a product default that users can override if their Codex plan or provider does not offer it.
- **Rejected:** Pin a full Codex model, add a Specwright model setting, or pass model IDs at dispatch. A full pin overrides a user's chosen provider defaults; a new setting or per-call override duplicates existing agent configuration. The light pin follows ADR 0013.
- **Reversal cost:** low
- **Important:** yes, changes the model selected for implementation
- **Chosen by:** agent

### D3: Extend the existing staged update

- **Choice:** Use `.toml` for the `codex` agent kind and keep `.md` for existing kinds. Reuse update's target, orphan, manifest, and recovery flow. Offer `.codex/agents/` and explain that Codex loads it only in a trusted project; resolve the user target under the effective Codex home. Preserve top-level Codex `model` and `model_reasoning_effort` string values through the existing TOML library; copy no other user keys. Refuse an unreadable or malformed installed role before staging. When the incoming OMP full default is `"@default"`, retire only the exact old full pin; preserve every different installed line. Update `README.md:330-331` and Step 8: report the exception when updating OMP agents, explain how to choose `pi/smol` again explicitly, and say that deleting a model key uses the shipped default on the next update.
- **Rejected:** Copy Codex files by hand outside `sw update`, or retain every old OMP full model line. The first bypasses staged verification and rollback; the second keeps the bug on upgrades. The exact old line doesn't tell us whether someone deliberately chose that same value.
- **Reversal cost:** medium
- **Important:** yes, changes installed files and what updates preserve
- **Chosen by:** agent

### D4: Keep generic examples usable

- **Choice:** Keep portable examples and label real defaults. Edit these baseline ranges:
  - `CONTRIBUTING.md:99`: point to `review.order` in the checked-in settings instead of giving a fixed order.
  - `README.md:755,761-763,866-869` and `templates/openspec/specwright.yaml:49,59-68,175-180`: use a placeholder request login and report text, and placeholder model values or labeled selector syntax. Label `@default` and `[codex, claude, omp]` as product defaults where applicable.
  - `schemas/specwright/schema.yaml:273-280,407-408`: name processes, threads and workers in the generic triggers and typed-contract idiom. Keep isolates as one example alongside those terms, not as the only example. Match T3 wording in `README.md:975` and `schemas/specwright/templates/design.md:11`.
  - Leave `schemas/specwright/schema.yaml:656`, `skills/specwright-roadmap/SKILL.md:65` and `skills/specwright-roadmap/references/architecture.md:11,23` as written: these list isolates alongside other boundaries.
- **Rejected:** Remove examples or describe the Specwright project's review setup as the default. Users need the setting syntax, not the maintainer's values.
- **Reversal cost:** low
- **Important:** yes, affects the setup people follow
- **Chosen by:** agent

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope of Codex agents | Implementer pair; native review fallback only | New Codex reviewer | low | yes | agent |
| S2 | Prior fixes and examples | Keep prior fixes; edit live examples | Rework prior changes or archives | low | yes | agent |
| D1 | Native role selection | Named native agents; inline if missing, stop after failed dispatch | File, generic worker or external CLI | medium | yes | agent |
| D2 | Model defaults | OMP and Codex full defaults; light pin | Full Codex pin or a new selection setting | low | yes | agent |
| D3 | Update | Stage native files and preserve model choices; retire exact old full OMP pin | Manual copy or leave old default on upgrade | medium | yes | agent |
| D4 | Examples | Keep portable examples and product defaults | Document the maintainer's choices or delete examples | low | yes | agent |

## Assumptions

- **A1:** The target Codex client accepts standalone project/user TOML roles and selects one by `agent_type`; OMP accepts `@default` for a native agent's model. External harnesses are not in this checkout. Before implementation, verify role selectors, trust and model behavior against the [Codex subagent guide](https://learn.chatgpt.com/docs/agent-configuration/subagents), [Codex configuration guide](https://learn.chatgpt.com/docs/config-file/config-basic) and [OMP task agent discovery guide](https://github.com/can1357/oh-my-pi/blob/main/docs/task-agent-discovery.md). Also verify that the Codex native tool separates start from completion and allows the parent to wait, stop a worker using the installed tool's close or interrupt operation, and confirm the worker stopped. Depends on it: D1, D2, C2; the native role task group and ADR 0051.

## Carried constraints

- **C1:** Apply and the reviewer subagent fallback must not cross harnesses. Kind: invariant. Destination: ADR 0051.
- **C2:** Select native availability before sending a task; do not retry an uncertain Codex dispatch inline. Kind: invariant. Destination: spec: specs/agent-delegation/spec.md → Requirement: Apply delegates only within the running harness.
- **C3:** Keep model overrides and replace only the exact retired full OMP default. Kind: invariant. Destination: spec: specs/cost-tiers/spec.md → Requirement: The light implementer is a pinned copy of the implementer.
- **C4:** Codex agent files use the same staged install as other agents; a missing kind stops before placement or recovery. Kind: invariant. Destination: spec: specs/install-update/spec.md → Requirement: Codex users can install native implementers in either scope.

## Diagrams

### T1/T4: Install and native dispatch

```mermaid
flowchart LR
  Prompt[Install prompt] --> Update[sw update plan stage swap]
  Download[Agent definitions in download] --> Update
  Update --> Installed[Selected native agent directory]
  Installed --> Native[Native harness role catalog]
  Apply[Apply schema] --> Native
  Native --> Work[One task group]
  Work --> Verify[Orchestrator verifies and commits]
```

### T2: Installed role update

```mermaid
stateDiagram-v2
  [*] --> Installed
  Installed --> Staged: merge model settings and verify manifest
  Staged --> Swapped: existing swap transaction
  Swapped --> Installed: stamp and finish
  Staged --> Installed: discard incomplete stage
```

### T3: Dispatch and completion

```mermaid
sequenceDiagram
  participant A as Apply
  participant N as Native tool
  A->>N: Read available roles
  alt Full role unavailable
    A->>A: Report once and work inline
  else Dispatch succeeds
    A->>N: Spawn selected role for one group
    N-->>A: Worker completion report
    A->>A: Verify, tick and commit
  else Dispatch or completion unconfirmed
    A->>A: Stop; confirm exit and inspect partial edits
  end
```

## State & ownership

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Agent instructions | Specwright source | Release | `stage`/`swap` update the copies | Download's definitions |
| Installed model overrides | User | Until edited | Stage carries selected values; exact retired OMP default migrates | Installed agent definition |
| Native availability and worker status | Running harness | Agent session and task group | Restart after install; wait for native completion | Native tool catalog and result |
| Task and commit evidence | Orchestrator | Change history | Fresh verification after worker stops | `tasks.md` and Git evidence |

## Failure & visibility

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Install prompt | Download lacks selected agent kind | Ask for a compatible ref or revised targets before placement | Yes, after a new choice | User |
| Update | Malformed role or interrupted stage/swap | Name invalid role without replacing it; fix it or use the existing journal recovery for an interruption | After repair or recovery | User |
| Native dispatch | Full role absent | Work inline, report once | No speculative dispatch | User |
| Update | Exact old full OMP pin retired | Report names the replacement and the explicit override | Yes | User |
| Native dispatch | Failed or partial invocation | Stop group; confirm exit and inspect edits | Only after inspecting edits | Orchestrator and user |
| Native review fallback | No named native reviewer | Stop and report how to enable a compatible route | After configuration | User |

## Resource bounds

| Resource | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Shipped Codex definitions | Two files per selected directory; each is one task prompt | No duplicate skills target for Codex and Antigravity | Existing update operation | Targets multiply existing staging work; no accumulated history |
| Installed role data | One local role file read at a time through the existing manifest and stage flow | Invalid TOML names the file and stops; no new cache | Local filesystem only | Work scales with the selected roles and their bytes |
| Apply work | One task group per worker, one packet | Wait for that worker before using its report | Native tool lifecycle; stop on stalled or unconfirmed work | No worker reuse across groups |

## Flow & state gaps

- Before dispatch, a file present but not offered by the tool is not an available role. No test dispatch checks availability.
- A successful launch receipt is not a completed task group. No ticks, commits or replacement worker follow an unconfirmed dispatch.
- The update stages and verifies all selected files before swap; plan, swap and recovery retain their existing transaction boundaries. A mid-stage model edit either agrees with the manifest or fails verification.
- An existing stopped or untrusted Codex session can work inline; only a new session tests whether the install exposed native roles.

## Mechanism ledger

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Native-by-name availability and stop after failed dispatch | Yes | Prevents quota crossover and two workers editing the same group | A separately approved external worker contract |
| TOML handling in existing stage flow | Yes | Codex does not load Markdown definitions; users can override its models | A different supported Codex role format |
| Dedicated installer, config keys or runner | No | The existing staged update and native harness interfaces suffice | The installer or native APIs cannot express the contract |
| Codex fallback reviewer | No | Not needed for apply; Codex users keep the existing CLI review option | Separate approval of permissions and output contract |

## Risks / trade-offs

- An exact `model: pi/smol` full OMP line is indistinguishable from the old shipped default. The documentation explains how to set it again with a distinct line.
- Some Codex plans or providers lack the cheap model. Document the override; do not substitute another role after dispatch failure.
- Native review fallback inherits the harness's permissions. It is not the isolated CLI route.

## ADRs

- **In force, constraining this change:** 0007 (role split and fresh review), 0013 (bounded work on a named cheap agent), 0025 and 0026 (grounding and carried constraints), 0039 and 0040 (update and installed CLI), 0048 (Antigravity reviewer limits).
- **To record during apply:** 0051, native subagents only for apply and review fallback. Add it to the architecture index without changing accepted ADR text.
