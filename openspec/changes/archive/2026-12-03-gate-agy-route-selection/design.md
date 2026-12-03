# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The operator settings reader and review runner already share the path validator (`cli/lib/src/review/run.dart:243-260`). No new component. |
| T2 State | No | Routing reads settings per command (`cli/lib/src/review/run.dart:306-325,551-573`); no state is added. |
| T3 Concurrency | No | `select` awaits version then model probes (`cli/lib/src/review/run.dart:354-383`). Keep that order and add no concurrent work. |
| T4 Boundaries | Yes | Extend the operator YAML contract (`cli/lib/src/review/operator_config.dart:126-141,159-165`). |
| T5 Volume | No | The operator file is bounded (`cli/lib/src/review/operator_config.dart:73-82`). Add one path. |
| T6 Risk | Yes | The path to a process that `sw` starts is currently taken from command lookup (`cli/lib/src/review/run.dart:2462-2477`). |

TIER: FULL

## Context

Scope and threat model: a user clones an untrusted repository and runs Specwright in it. The repository can change project settings, but cannot change the operator's external YAML or trusted install directory. Address only approval of `agy` and the executable it starts.

- `select` reads project settings from the checkout and accepts `agy` in `review.order` (`cli/lib/src/review/run.dart:232-240,313-325,82-93`; `cli/lib/src/review/settings.dart:26-29`; `cli/lib/src/settings/rules.dart:728-741`). It probes the route before the `agy` checks (`cli/lib/src/review/run.dart:354-383`). The probe looks up the route name and starts it with `--version` (`cli/lib/src/review/run.dart:2462-2477`); lookup walks `PATH`, including relative directories, and uses `PATHEXT` on Windows (`cli/lib/src/process/resolve.dart:48-88`). Direct `run` has its own lookup and forwards the result to the probe and reviewer (`cli/lib/src/review/run.dart:582-585,660-663,697-714`).
- `SPECWRIGHT_REVIEW_CONFIG` is read from the environment, with the code and supplied store roots (`cli/lib/src/review/run.dart:243-260`). `ReviewerPaths.check` rejects unqualified paths and overlap with a workspace by name and after resolving links (`cli/lib/src/review/operator_config.dart:19-70`). Pre-ship adds a separately materialized view to these roots (`cli/lib/src/review/run.dart:629-639`). Project `review.routes.agy` allows only `args` (`cli/lib/src/review/routes.dart:54-62`).
- Branch gate checked manually for a linked checkout (#258): the assigned branch was clean and pointed to `3f34c4b9`, the fetched `origin/main` and local `main` tip. The planning root was in the same checkout; neither its in-flight list nor the main archive contained this change. The normal gate requires `on_main` and would choose the default `feat/` prefix; the owner supplied `bugfix/gate-agy-route-selection`.

## Decisions

### D1: The approved path grants execution authority

- **Choice:** Require `review.routes.agy.executable` in operator YAML. Reuse the local path and workspace checks; refuse Windows batch paths and pass the resolved absolute path to every `agy` launch in one invocation. The project still chooses order, not executable authority.
- **Rejected:** An operator boolean plus validated `PATH` lookup. It protects workspace roots but leaves `PATH` precedence to choose between different external installs.
- **Reversal cost:** Medium; operators may depend on the setting.
- **Important:** yes — sets a public key and changes how operators enable this route.
- **Chosen by:** user

Google's [CLI Quickstart](https://antigravity.google/docs/getting-started?tab=cli#download-and-install) links the [PowerShell](https://antigravity.google/cli/install.ps1) and [cmd](https://antigravity.google/cli/install.cmd) installers. Both copy the downloaded binary to `agy.exe` under `%LOCALAPPDATA%\agy\bin` by default; neither installs a batch launcher. The Quickstart gives `~/.local/bin/agy` for macOS and Linux.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Gate only the Antigravity reviewer | Change discovery for every reviewer | Low | yes | user |
| D1 | Execution authority | Operator-owned absolute executable | Operator boolean plus validated `PATH` lookup | Medium | yes | user |

## Assumptions

None.

## Carried constraints

- **C1:** A project may order `agy` but cannot grant its execution authority; no `agy` launch searches `PATH`. Kind: invariant. Destination: ADR 0052.
- **C2:** Validate both named and resolved executable paths against the reviewed workspace roots before any `agy` process starts. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: Antigravity launches the resolved executable outside reviewed workspaces.

## Diagrams

```mermaid
flowchart LR
  Operator[Operator YAML] --> Validate[Validate named and resolved path against review roots]
  Validate -->|invalid| Stop[Stop before probe]
  Project[Project review order] --> Route{agy selected or requested?}
  Validate -->|valid| Route
  Route -->|yes| Approval{Operator executable available?}
  Approval -->|no| Refuse[Skip in select; stop in run]
  Approval -->|yes| Pin[Resolved absolute path]
  Pin --> Version[Version probe]
  Version -->|eligible in select| Models[Model probe]
  Version -->|eligible in run| Review[Reviewer launch]
```

## State & Ownership

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Route order | Project | Checkout | Read for every invocation | Project settings |
| Executable approval | Operator | Local settings file | Read anew for `select` and `run` | `SPECWRIGHT_REVIEW_CONFIG` target |
| Checked executable path | Review runner | One invocation | Resolve against current workspace roots before the first probe | Validated operator path, not the selection JSON |

## Failure & Visibility

| Failure | Outcome | Recovery | Who finds out |
|---|---|---|---|
| No operator approval | Selection skips or direct run reports `agy_executable_required`; both name the setting | Configure the trusted binary, or choose another reviewer | Caller via JSON |
| Invalid path or untrusted location | `bad_settings`, no probe | Correct the operator file | Caller via JSON |
| Approved executable missing | Selection skips or direct run reports `not_installed`; no substitute is tried | Install it or update the path | Caller via JSON |
| Binary vanishes after validation | Existing probe or launch failure; no retry with a different path | Run again after restoring the install | Caller via JSON |

## Resource Bounds

| Input or operation | Bound | When exceeded | At 10x / 100x |
|---|---|---|---|
| Operator YAML | Existing 64 KiB | Settings refusal | Still checked once per invocation |
| Executable validation | One path against code, optional store and optional tip | Invalid locations stop the command | Independent of checkout size |
| Probe and reviewer output | Existing limits and deadlines (`cli/lib/src/review/run.dart:2471-2477,2642-2650,696-714`) | Existing probe and reviewer failure paths | Unchanged |

## Flow & State Gaps

Resolve from current operator settings in both commands, before considering individual routes. If `run` materializes a tip, check both the normalized named path and the pinned target against the extended roots without following the operator's link again. A selection made before an operator setting changes grants no authority to a later `run`. Use the pinned target for version, model and review launches. Pinning the path does not control changes an operator or installer makes to the external file itself.

## Mechanism Ledger

| Mechanism | Built? | Why |
|---|---|---|
| One approval-and-path setting | Yes | A project setting cannot carry execution authority. |
| Shared named and resolved path validation | Yes | The review roots can be reached through aliases. |
| Selection receipt or cache as approval | No | A receipt is not operator authority and can be stale. |
| Binary hashing or new isolation policy | No | The operator owns the external installation; this change does not change `agy`'s review flags, tool policy or dependencies. |

## Risks / Trade-offs

- Existing `agy` users need a one-time operator setting. Document the official install paths and how to find a custom install from outside the reviewed checkout.
- Changes to code or planning roots between separate commands do not carry across validation. Resolve again on each command and check the roots of that command.

## ADRs

- **In force, constraining this change:** 0007, 0035, 0048, 0049.
- **To record during apply:** 0052, amending only the Antigravity opt-in in 0048 and operator route fields in 0049.
