# Antigravity runtime design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | The new Antigravity agent definitions connect the install prompt, `sw update`, apply and review (`README.md:114-122`, `cli/lib/src/update/plan.dart:175-196`, `schemas/specwright/schema.yaml:759-772`, `skills/specwright-review/SKILL.md:50-54`). |
| T2 State | No | Agent definitions remain installed files in the existing update groups; no new state format (`cli/lib/src/update/plan.dart:188-196`). |
| T3 Concurrency | Yes | Native task dispatch must preserve the existing orchestration and verification order (`schemas/specwright/schema.yaml:759-772`). |
| T4 Boundaries | Yes | The runtime option is a public input (`cli/lib/src/review/run.dart:231-242`). Antigravity also reads the installed Markdown definitions and their tool and model fields under its [subagent contract](https://antigravity.google/docs/subagents#sr-tab-2). |
| T5 Volume | No | Three new agent files. The selector still iterates the bounded existing route set (`cli/lib/src/review/run.dart:31-32`, `cli/lib/src/review/run.dart:74-85`, `cli/lib/src/review/run.dart:255-285`). |
| T6 Risk | Yes | A delegated reviewer gets an output writer and a command tool for named read-only operations, as the existing OMP fallback does (`agents/omp/specwright-reviewer.md:5-6`, `agents/omp/specwright-reviewer.md:13-16`). It must not be presented as CLI-route isolation. |

TIER: FULL

## Context

- The README passes `--skills` for each selected directory and documents `--agents` for Claude Code and OMP (`README.md:296-306`). The planner resolves `--agents KIND=DIR` against the download's `agents/<kind>` directory and includes its Markdown files (`cli/lib/src/update/plan.dart:175-196`). Staging copies an installed `model:` override into the new agent file (`cli/lib/src/update/stage.dart:36-45`, `cli/lib/src/update/stage.dart:300-308`). The existing install prompt invokes recovery before planning an interrupted update (`README.md:317-325`). User-level skills targets are refused when packs are enabled (`cli/lib/src/update/packs.dart:828-829`, `cli/lib/src/update/packs.dart:841-852`).
- `sw review select` validates `--runtime` before reading review settings (`cli/lib/src/review/run.dart:231-243`). It rejects a route not in `_acceptedRoutes` (`cli/lib/src/review/run.dart:65-85`), returns `subagent` without probes when cross-model review is off (`cli/lib/src/review/run.dart:244-252`), and otherwise skips the current runtime and routes that fail their probes (`cli/lib/src/review/run.dart:255-285`). Add `agy` to `_runtimes` only. Update the existing caller contract in `specwright-review` (`skills/specwright-review/SKILL.md:50-54`) so Antigravity passes `--runtime agy` and invokes the named native reviewer only for `subagent`.
- Apply enters the existing delegation block when the full implementer is available, hands it a task packet, and verifies before ticking tasks and committing (`schemas/specwright/schema.yaml:759-772`). The cheap-tier choice sits inside that block (`schemas/specwright/schema.yaml:773-783`). Apply in Antigravity checks that full implementer by name first, including in LIGHT changes. It may switch from light to full only when the light implementer is known unavailable before work starts.
- The existing OMP reviewer uses read-only Git for the requested branch and writes the named output (`agents/omp/specwright-reviewer.md:13-16`, `agents/omp/specwright-reviewer.md:25`). Keep design scratch and pre-ship preflight plus `record` (`skills/specwright-review/SKILL.md:81-83`, `skills/specwright-review/SKILL.md:95-99`). Preflight reads the code and optional store heads, bounds their combined diffs and resolves the artifact paths (`cli/lib/src/review/run.dart:343-373`). `record` validates before writing (`cli/lib/src/review/run.dart:706-735`, `cli/lib/src/review/run.dart:748-768`).
- Document the Antigravity 1.5.19 support floor without adding an installer or selector probe. The [Antigravity docs](https://antigravity.google/docs/subagents#sr-tab-2) describe native discovery and named `invoke_subagent` dispatch. The shipped definitions use YAML `name`, `description`, `tools` and `model`.

## Decisions

### D1: Install into Antigravity's native directories

- **Choice:** Offer `.agents/skills/` and `.agents/agents/`, or `~/.gemini/config/skills/` and `~/.gemini/config/agents/`. Pass a shared project skills directory only once when both Codex and Antigravity are selected. Document project-over-user precedence and OpenSpec's own Antigravity setup.
- **Rejected:** Document Codex as a substitute. Its project skills directory is usable by Antigravity, but it supplies no native agents or Antigravity user-level paths.
- **Reversal cost:** low
- **Important:** yes; sets public paths and install behavior.
- **Chosen by:** user, through #264 and the M9 exit criterion.

### D2: Pin the full implementer to Pro

- **Choice:** Set `model: pro` on the full implementer and `model: flash` on the light twin. Load named skills with `view_file` from the supplied `SKILL.md` paths.
- **Rejected:** Inherit the host model for the full implementer. It could already run on Flash, leaving the two tiers indistinct.
- **Reversal cost:** low
- **Important:** yes; affects the model used during apply.
- **Chosen by:** user, item 132 (event `e4210`) for Pro; the light definition follows the approved twin requirement and ADR 0013.

### D3: Pin the fallback reviewer to Pro

- **Choice:** Ship `model: pro` on the native reviewer. Use it by name when selection returns `subagent` in Antigravity. Install and update preserve user model overrides.
- **Rejected:** Inherit the orchestrator's model. A host started on Flash would then also review on Flash.
- **Reversal cost:** low
- **Important:** yes; affects the fallback review model.
- **Chosen by:** user, item 132 (event `e4210`).

### D4: Reuse the in-harness fallback review contract

- **Choice:** Give the native reviewer read tools, `write_to_file` for its single named report, and `run_command` for read-only Git and OpenSpec commands. File and command restrictions are instructions; the reviewer inherits Antigravity's permissions. It is not the isolated CLI route in #265.
- **Rejected:** Remove the command tool and make the orchestrator gather named-branch Git and OpenSpec data. That adds a new fallback data path and changes the existing request contract.
- **Reversal cost:** medium
- **Important:** yes; sets the reviewer tool and permission boundary.
- **Chosen by:** user, item 132 (event `e4210`).

### D5: Use normal Git diff conversion

- **Choice:** Keep Git's normal diff conversion for preflight and review. The operator trusts the machine and its Git configuration; configured converters are not part of the reviewer isolation boundary. Diff contents still count as untrusted input.
- **Rejected:** Force raw diffs in every review route and disable configured conversion.
- **Reversal cost:** low
- **Important:** yes; determines which content the reviewer sees and preflight counts.
- **Chosen by:** user, item 132 (event `e4280`).

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Antigravity harness now, reviewer CLI in #265 | Ship both together | medium | yes | user |
| S2 | Apply scope | Antigravity-only native delegation now | Wait for or bring in all of #208 | low | yes | user |
| D1 | Targets | Native project and user paths | Use Codex as a substitute | low | yes | user |
| D2 | Full implementer | Pro; Flash for light | Inherit full model | low | yes | user |
| D3 | Fallback reviewer model | Pro | Inherit host model | low | yes | user |
| D4 | Fallback reviewer contract | Native tools; one report; read-only Git and OpenSpec by instruction | New orchestrator-owned data path | medium | yes | user |
| D5 | Review diff | Normal Git conversion on a trusted checkout | Force raw diffs | low | yes | user |

## Assumptions

- **A1:** Antigravity 1.5.19 accepts the chosen frontmatter tools and uses the declared Pro and Flash tiers when invoking these definitions. The published format does not verify this on the pinned CLI. Depends on it: agent definitions and model defaults. Before authoring definitions, check native tool IDs and the model/tier on host-reported invocations with untouched disposable definitions; then verify discovery and use of the shipped files. Wrong or unreported tiers, unrecognised tools or a missing definition stop dependent work for design drift.
- **A2:** Antigravity 1.5.19 discovers agents and skills in the documented project and user locations, and picks the project skill over the standard user copy in a fresh session. Current upstream documentation establishes the intended order, not the pinned version's behavior. Depends on it: install guidance. Verify using distinct project and user fixtures in a disposable home and a fresh session. Missing discovery or different precedence stops the install guidance for design drift.
- **A3:** OpenSpec at the repository pin installs its Antigravity skills and `/opsx:*` workflows. It is an upstream command, not implemented here. Depends on it: OpenSpec setup guidance. Run `openspec init --tools antigravity` in a disposable checkout at the pin and inspect both sets of files. Missing skills or workflows stop that guidance for design drift.
- **A4:** The pinned Antigravity session exposes pre-dispatch name availability and a worker status or cancellation signal that distinguishes a worker that never started from one that finished, failed or has not been confirmed stopped. Public lifecycle docs do not prove what the installed version surfaces. Depends on it: apply and fallback dispatch instructions. Verify with available and missing calls, plus a stalled implementer and a stalled reviewer in disposable fixtures. For each stall, observe how the caller or user regains control, requests cancellation and confirms termination before inspecting output and changes. Missing status, cancellation or termination evidence stops dependent work for design drift.

## Carried constraints

- **C1:** `agy` is a runtime, not an accepted reviewer CLI in this change. Kind: deliberate gap. Destination: spec: specs/review-routes/spec.md → Requirement: Antigravity can select a reviewer as the host.
- **C2:** Antigravity apply delegates by native agent name only; a foreign definition never makes an implementer available. Kind: invariant. Destination: spec: specs/agent-delegation/spec.md → Requirement: Antigravity apply delegates only to native subagents.
- **C3:** The fallback reviewer is limited by instructions and the host's permissions, not CLI-route isolation. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: The native Antigravity reviewer follows the fallback output contract.
- **C4:** Keep one stable project skill copy for both Antigravity and Codex; Antigravity prefers it to a user copy of the same name. Kind: invariant. Destination: spec: specs/install-update/spec.md → Requirement: Antigravity users can install skills and agents in either scope.
- **C5:** Antigravity's two implementers differ only in `name`, `description` and `model`. Kind: invariant. Destination: spec: specs/cost-tiers/spec.md → Requirement: The light implementer is a pinned copy of the implementer.
- **C6:** The shipped Antigravity full implementer declares `model: pro`; update preserves a local override. Kind: invariant. Destination: spec: specs/cost-tiers/spec.md → Requirement: The light implementer is a pinned copy of the implementer.
- **C7:** The shipped Antigravity reviewer declares `model: pro`; update preserves a local override. Kind: invariant. Destination: spec: specs/review-routes/spec.md → Requirement: Antigravity can select a reviewer as the host.
- **C8:** Antigravity CLI 1.5.19 is the minimum supported host. Kind: invariant. Destination: spec: specs/install-update/spec.md → Requirement: Antigravity users can install skills and agents in either scope.
- **C9:** Accept the caller-supplied runtime without detecting or probing Antigravity. Kind: rejected alternative. Destination: doc comment: cli/lib/src/review/run.dart `_runtimes`
- **C10:** Use the existing kind-qualified installer without an Antigravity-specific probe. Kind: rejected alternative. Destination: spec: specs/install-update/spec.md → Requirement: Antigravity users can install skills and agents in either scope.

## Diagrams

### Components and interfaces (T1, T4)

```mermaid
flowchart LR
  I[README install prompt] -->|skills path and agy agent target| U[sw update]
  U -->|three Markdown agent definitions and skills| A[Antigravity]
  A -->|sw review select --runtime agy| R[Existing reviewer selection]
  R -->|selected existing route| C[Existing reviewer CLI]
  R -->|subagent result| A
  A -->|named native invocation| D[Specwright agent definitions]
```

### Delegation order (T3)

```mermaid
sequenceDiagram
  participant A as Antigravity orchestrator
  participant I as Antigravity implementer
  alt Native full implementer available
    A->>I: Invoke eligible native implementer by name
    I-->>A: Return completion evidence or report failure
    opt No confirmed completion
      A->>A: Stop without ticks or commits
    end
  else No native full implementer
    A->>A: Implement inline
  end
  opt Group completed
    A->>A: Verify, tick tasks, commit
  end
```

## State and ownership

| State | Sole writer | Lifetime | Invalidation or rebuild | Authoritative copy |
|---|---|---|---|---|
| Installed agent files | Existing `sw update` swap writes the installed files; users may edit their installed model between runs | Until update or removal | Update from the download, preserving installed `model:` | Shipped instructions; installed model if overridden |
| Task-group changes and task evidence | Implementer edits the group's files when delegated; the orchestrator owns verification, task ticks and commits | Group then repository history | Re-run the group's named checks before committing | Verified change branch |
| Fallback report | Native reviewer writes one named output; `sw review record` validates and publishes it | One review | Failed validation leaves the existing record untouched; start a new review only through the review workflow | Validated record |

## Failure and visibility

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Install | A missing source kind or failed swap stops the existing update | Correct the target or rerun the existing update/recovery workflow | Through the existing journal, not a parallel installer | Install prompt reports the error |
| Apply | Native full implementer missing; light unavailable; or invocation fails or has no confirmed result | Full missing: work inline. Light missing before work starts: report once and use native full. Failed or unconfirmed: stop the group without another writer, ticks or commits. Confirm termination through Antigravity and inspect partial edits before resuming. | No automatic retry | Orchestrator reports the fallback or failure |
| Review | Native reviewer missing, invocation failed, or result missing or invalid | Stop and report the failure. Keep the published record untouched and do not select a different route. | New review only through the existing workflow | Review caller reports the failure |

## Resource bounds

| Work | Bound and consequence | At 10x / 100x |
|---|---|---|
| Added shipped files | Three agent definitions; both project harnesses can use a single `--skills` target | Fixed per release; each additional selected directory uses the existing staging and swap behavior |
| Reviewer selection | No new route or probe; existing preflight bounds the combined diffs (`cli/lib/src/review/run.dart:343-365`) | The route set and input bound do not grow |
| Native dispatch | Use the caller's existing in-flight group order. Antigravity owns native status and cancellation; this change sets no wall-clock deadline for a native subagent. If a worker stalls, request cancellation through the host, stop the workflow and report its status. Do not resume while termination is unconfirmed. | No new queue, timer or retry; the caller never falls back while a worker may still be writing |

## Flow and state gaps

- The installer leaves unselected targets alone. In a fresh Antigravity session, a project skill wins over the standard `~/.gemini/config/skills/` copy. This comparison does not cover Antigravity's other discovery locations.
- Apply uses native discoverability for both names. A foreign agent file is not a discovery result; an interrupted invocation is not evidence of unavailability.
- The fallback reviewer reads the named change branch, not the current checkout, for pre-ship review. Only validated output reaches the existing gate.

## Mechanism ledger

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Separate Antigravity installer | No | The kind-qualified installer copies native definitions and preserves model overrides already | The existing update interface cannot accept a required native target |
| Runtime detection or binary version probe | No | The caller supplies the harness name; there is no Antigravity CLI process to validate in reviewer selection | A new feature launches `agy` itself (#265) |
| Additional fallback sandbox | No | The owner approved the existing in-harness contract; the new isolated route has its own scope in #265 | A separate review design with a supported permission boundary |

## Verification

- Extend the `sw` selection E2E tests with runtime acceptance, fallback, cross-model opt-out without probing, and rejection of `agy` in `review.order` before probes. Re-run the existing malformed subagent output checks and cover an absent result without publishing anything.
- Stage and swap the shipped Antigravity files into project and external user targets using the resolved `--skills` and `--agents agy=...` arguments. In the combined case use one project skills argument. In separate fixtures, prove that the project copy stays unchanged, installed model overrides survive, and a user-level skills target with enabled packs changes nothing.
- Extend the instruction tests for the install prompt, native-only delegation, unsuccessful invocations, named skills, reviewer limits and the light twin. These check the agent-facing contract, not model obedience.
- Exercise the shipped definitions in a fresh disposable Antigravity project with a named-skill task packet and a review fixture. Use host-reported invocation evidence for the model tiers. Check the report, attribution of native calls, and checkout state rather than elapsed time. Live model calls stay out of CI; the three-OS workflows exercise the deterministic checks.

## Risks and trade-offs

- A user can choose a different model in an installed file; update preserves that choice. The shipped defaults and twin checks apply to the download, not user overrides.
- Antigravity permissions can deny a named read, Git command or report write. Report the failure and let the existing validation gate stop; do not retry with weaker permissions.

## ADRs

- **In force:** 0001 (installed extensions), 0007 (retained orchestrator, implementer and reviewer role split and review selection), 0013 (pinned and re-verified light tier), 0021 and 0039 (install locations and native update), 0035 (CLI isolation stays unchanged), 0044 (design review gate).
- **To record during apply:** none. This adds an instance of the existing install, delegation and review-selection contracts.
