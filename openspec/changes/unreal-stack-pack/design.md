# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | Add an instruction package consumed by the existing pack installer (`cli/lib/src/update/packs.dart:1034-1044`). |
| T2 State | No | The installer continues to own the same record; this change adds catalogue and pack entries, not a new record or writer (`cli/lib/src/update/packs.dart:655-660`). |
| T3 Concurrency | No | No installer scheduling changes; the skill describes bounded project runs without adding a Specwright process runner. |
| T4 Boundaries | Yes | The manifest and artifact rules are consumed through the shipped-pack interface (`cli/lib/src/update/packs.dart:547-556`, `docs/adr/0023-packs-are-additive-bundles-in-the-release.md:15-23`). The engine skill reads an external project descriptor. |
| T5 Volume | No | Two manifest rules, two signals and a fixed set of skill files; the catalogue already enumerates directories (`cli/lib/src/update/packs.dart:554-560`). |
| T6 Risk | No | No credential, money or irreversible write surface is added. Detect without changing association; use engine tools for asset edits. |

TIER: FULL

## Context

The existing stack-pack manifest uses one skill, design and tasks rules, and root and nested signals (`packs/godot/pack.json:1-20`). `sw update pack-check` and plan use the same checks (`cli/lib/src/update/packs.dart:547-551`); the installer derives the skill source from the pack and skill names (`cli/lib/src/update/packs.dart:1034-1044`). `gamedev-design` already routes architecture questions and defers implementation to a stack skill (`packs/gamedev/skills/gamedev-design/SKILL.md:30`, `packs/gamedev/skills/gamedev-design/SKILL.md:149-158`).

The shipped-pack eval enumerates its own inventory (`evals/packs/test_shipped_packs.py:21-28`), and the installer eval provides a two-reading matcher that splits paths into segments (`evals/update/test_shipped_packs.py:147-157`). Reuse that matcher: `*` only sees one segment, so the nested test cannot pass with just the root signal. A pack that is suggested need not be enabled; ADR 0023 records that separation (`docs/adr/0023-packs-are-additive-bundles-in-the-release.md:17,23`). The existing `gamedev` discovery glob (`packs/gamedev/pack.json:65-71`) is metadata; its missing nested counterpart is tracked separately in #362.

## Decisions

### D1: Read the associated build before choosing commands

- **Choice:** Read `EngineAssociation` and confirm the corresponding installed build. Use a GUID as a registration key, never as a version. If the mapping cannot be established, ask rather than switch engines. Select Epic's documentation for the confirmed major/minor and check examples against that release. If no page exists or the page serves a different release, report the detected version and any version actually shown. Stop before relying on those examples; verify the needed behavior against the associated engine or ask.
- **Rejected:** Assume the newest installed editor or support one fixed minor. Either can apply incompatible APIs or open content in the wrong engine.
- **Reversal cost:** medium
- **Important:** yes (engine selection changes what a user runs)
- **Chosen by:** user

### D2: Separate checks by the evidence they can produce

- **Choice:** Give the stack skill distinct unattended build, headless Automation and rendering capture routes. Start from the project's build/test targets and scripts. Capture fresh exit, log and result evidence; leave missing or incomplete work unverified. Keep multiplayer design questions in the `gamedev-design` reference and engine actions in the stack skill. The stack skill can complete its own checks without `gamedev` or an MCP server.
- **Rejected:** Ship a wrapper that discovers an engine and runs all modes. Project targets and render requirements differ; engine guidance does not need another executable interface.
- **Reversal cost:** medium
- **Important:** yes (user-facing evidence and pack boundaries)
- **Chosen by:** user

### D3: Perform a public-docs-only clean-room pass inline

- **Choice:** For #193, the owner approved an inline author who has not read third-party engine implementations. Derive the brief below only from versioned Epic documentation; do not open third-party implementation, plugin, skill or tool repositories or the private project. Write original instructions. Compare distinctive wording and examples against the cited public pages only, inspect the new guidance for real project and machine names and local paths, and run the existing licence and credit-marker eval with the extended pack inventory. Record sources, method and results in `evidence/pack-source-check.md`. Claude checks the shipped skill independently at pre-ship.
- **Rejected:** Dispatch a separate source-blind implementer as in the original game-pack D8 (`openspec/changes/archive/2026-11-04-gamedev-pack/design.md:163-174`). Here the sole implementer is already blind to third-party implementations. This changes who authors the skill, not what sources the author can see.
- **Reversal cost:** low
- **Important:** yes (source and originality constraint)
- **Chosen by:** user

### D4: Test interfaces; walk through human-readable judgment

- **Choice:** Use synthetic descriptors and existing harnesses for install, catalogue and OpenSpec rule delivery. Check the delivered design rule for Data Assets or Data Tables, and the tasks rule for `[evidence]` and `evidence/`. The owner replaced the shell-like examples parsed with `shlex` after the PR security review: parse exactly one JSON array of strings for each of `json unreal-build`, `json unreal-automation` and `json unreal-render`. Let argv[0] be the launcher and keep the build's declared Editor target at argv[1], with `-Project={project.uproject}` as one element. Use `{name}` placeholders and preserve the flags and order already specified. Automation uses `-ExecCmds=Automation RunTest {filter};Quit`, `-Unattended`, `-NullRHI` and `-ReportExportPath=`. Render uses `-game` without a null renderer. Reject non-string members, duplicate templates and any named route fence whose language is not exactly `json`, even when a valid JSON fence for that route is present. Check every linked or bare URL whose host is `dev.epicgames.com` and whose path starts `/documentation/`. Require at least one such URL and `application_version={major.minor}` on each. Test that a missing route or build target, a null renderer on the render route and a literal docs version are refused.
  - Substitute into decoded elements. Use a tool that accepts process arguments, never a shell command string assembled from those elements. On Windows, the OS gives the target one command line. Before launch, confirm how the matched engine or build tool parses each argument, including a value with spaces in `-Project=`, `-ExecCmds=`, `-ReportExportPath=` or `-AbsLog=`. Use the matched release's docs or a recorded check on that build, not a generic Windows encoder as proof. If a batch launch is required, prefer a project-owned wrapper that bypasses the batch parser. A wrapper that calls the batch file does not bypass it. Where a shell is unavoidable, use verified host-specific handling that preserves each literal value through every parser, including any nested command line. If any boundary is unverified, stop and ask. Select one known Automation filter without engine command separators or line breaks.
  - Both Automation and rendering take `{project.uproject}` or a path ending in `.uproject` as argv[1]. Automation uses one `-ReportExportPath=` argument with a nonempty value. Compare flag names case-insensitively. Reject a missing project argument on either route, a valueless report path, and a render command with `-nullrhi`.
  - Record the walkthrough in `evidence/pack-source-check.md`: the version and GUID signal fixtures, unavailable version, unresolved GUID, registered non-GUID ID, empty in-tree association with and without a confirmed engine, how the matched docs version is chosen, and missing or mismatched docs. Also walk through the task rule with and without configured MCP, the launch boundary with and without a verified route, the file and system boundaries for content edits, incomplete evidence, scripted input and development-only dumps, and the multiplayer/rollback/offline-replay topic split. These are instruction checks, not live engine runs.
  - Put those instruction checks in the test map as `n/a` rows, including a "Launch boundary" row. Each row says why only the walkthrough applies.
- **Rejected:** Introduce a fake engine resolver or mirror the skill as data solely for testing. Either can pass while the shipped instructions are wrong.
- **Rejected:** Retain shell-form examples with double-quoted placeholders. A shell may still interpret interpolated path text, and quoting for one host does not protect another parser.
- **Reversal cost:** low
- **Important:** yes (verification boundary for the user-facing guidance)
- **Chosen by:** user

### D5: Give multiplayer design one home

- **Choice:** Move the multiplayer questions out of `game-architecture.md` and route that topic only to `references/networking-and-multiplayer.md`. Multiplayer owns rollback as a networking choice; the architecture reference retains offline replay and deterministic simulation. Refer to `gamedev-playtest` for human playtest procedure (`packs/gamedev/skills/gamedev-playtest/references/playtest-kinds.md:32`). The Unreal replication section names `gamedev-design` and `networking-and-multiplayer.md`; it does not point to a local `references/` path. Check that the routing table names the reference once and the file exists; walk the topic split without asserting trigger prose.
- Check Unreal-specific identifiers (the whole word `Unreal`, `UnrealEditor`, `UE4`/`UE5`, `EngineAssociation`, `.uproject`, `.uasset`, `.umap`, `-NullRHI`, `RepNotify`, `MetaSounds`) in other packs' manifest guidance, skill and document trees, not pack registry metadata or contributor docs. Reject drive-letter, UNC and leading-`/` paths in new stack guidance and the shared reference. Exclude URLs, variable roots, `{…}` placeholders and engine package roots `/Game/`, `/Engine/` and `/Script/`, which are not disk paths. Plant synthetic path leaks, including `/opt/` and `/home/` paths, and an engine-identifier leak in scratch copies to prove detection.
- **Rejected:** Leave a second multiplayer routing row and repeat the questions in two files. Before this change `game-architecture.md` also held the multiplayer questions; it now keeps offline replay in its deterministic simulation section (`packs/gamedev/skills/gamedev-design/references/game-architecture.md:35-43`). Two owners would let their answers diverge.
- **Reversal cost:** low
- **Important:** yes (shared guidance ownership and routing)
- **Chosen by:** user

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Pack scope | Standalone stack; shared multiplayer design | Require the domain pack or change the workflow | medium | yes | user |
| D1 | Engine resolution | Confirm the associated build and pin docs | Latest or fixed minor | medium | yes | user |
| D2 | Evidence routes | Build, Automation and rendering checks; no new runner | One wrapper for all projects | medium | yes | user |
| D3 | Clean-room authoring | Inline from versioned public docs, with scan and Claude review | A separate author for this dispatch | low | yes | user |
| D4 | Verification boundary | Exercise shipped interfaces; walk through judgment | Fake resolver or test-only schema | low | yes | user |
| D5 | Multiplayer ownership | One game-design reference and one routing row | Overlapping guidance and routing | low | yes | user |

## Assumptions

None.

## Carried constraints

- **C1:** The stack pack adds just its own skill and rules without pulling in another pack or seeding project documents or prompts. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: The unreal pack installs and supplies rules independently.
- **C2:** Build resolution never changes the association or opens an unconfirmed editor. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: The stack skill checks the associated engine without changing it.
- **C3:** Headless results cannot stand in for rendered evidence, and a zero-test exit cannot pass. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: In-engine checks distinguish logs from screenshots.
- **C4:** Shared multiplayer design remains engine-neutral and optional for the engine skill. One routing row and reference own multiplayer design, including network rollback; offline replay stays in architecture. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: Multiplayer design stays engine-neutral.
- **C5:** Unreal identifiers stay out of shared guidance; existing discovery metadata is separate. Shipped guidance contains no real project or host names or local absolute paths. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: Engine guidance and installation paths stay isolated.
- **C6:** Write original stack guidance from versioned public documentation, without copying third-party implementations. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: Pack skills carry no third-party notice.
- **C7:** The engine instructions stay the product; a second resolver or a test-only mirror must not stand in for them. Kind: rejected alternative. Destination: spec: specs/domain-packs/spec.md → Requirement: The stack skill checks the associated engine without changing it.
- **C8:** Command examples remain literal argument templates. Never join substituted values into shell source. Verify literal argument handling at every shell or command-line parser, or stop and ask. Kind: invariant. Destination: spec: specs/domain-packs/spec.md → Requirement: In-engine checks distinguish logs from screenshots.

## Diagrams (FULL)

### T1: Delivery and optional guidance

```mermaid
flowchart LR
  P[Stack manifest] --> U[Existing pack installer]
  U --> S[Engine skill]
  U --> O[Design and tasks rules]
  G[Game design skill] --> R[Multiplayer reference]
  S -. if installed .-> G
```

### T4: Project and engine boundary

```mermaid
flowchart LR
  D[Project descriptor] --> A{Association}
  A -->|version| I[Matching installation]
  A -->|GUID or custom ID| B[Registered engine root]
  A -->|empty| N[Known enclosing engine]
  I --> V[Confirm build version]
  B --> V
  N --> V
  V -->|confirmed| X[Versioned docs and project checks]
  V -->|unresolved| Q[Ask; do not launch]
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Pack catalogue and installed copies | Existing installer | Until update or removal | Existing install/update lifecycle | Shipped manifest and skills; ownership is the existing pack record (ADR 0023) |
| Project association and build selection | Project owner and engine registration | Until the project deliberately changes engines | Re-read descriptor and resolve again; no writes for detection | Descriptor for association, registered installation for build identity |
| Verification outputs | Invoked build, test or capture process | One run | Use a fresh output location or set aside stale output before launching | Current exit status, log, test report or captured image |

## Failure & Visibility (FULL)

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Pack validation | Missing skill, invalid rule or gate-relaxing line | Fix the manifest or file and rerun `pack-check` | Read-only check | CI and installer user |
| Engine lookup | Missing, ambiguous or mismatched installation | Ask which verified build to use; do not launch | Detection is read-only | Project user |
| Documentation lookup | No page for the detected release, or a page for another release | Report what version the page served, if any; stop the docs-driven route until verified against the associated engine or clarified by the user | Read-only | Project user |
| Command launch | Literal argument handling is unverified at a shell or command-line parser | Ask before launch; do not interpolate values into a shell command | No command started | Project user |
| Build and Automation | Timeout, failed process, incomplete tests or log error | Report the failure, retain the current log, fix the cause before rerun | Wait for the process tree to exit, then use fresh outputs | Project user via evidence report |
| Screenshot | No renderer or expected state not reached | Report not assessed or failed; do not substitute a log for a screenshot | Repeat in a rendering session with fresh output | Project user via evidence report |

## Resource Bounds (FULL)

| Input or work | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Manifest rules | Two lines under the existing pack caps | Existing pack-check refusal | N/A | This pack does not add lines per project, asset or test |
| Suggested build, test and capture | One selected target, test filter or state per command; supervise the process tree | Stop the run, preserve the current log and report timeout, not success | Project or CI deadline; if none exists, set a finite per-run limit before launch or ask if a suitable limit is unknown | Use a narrower project target/filter where it still proves the scenario. Do not silently drop requested coverage |

## Flow & State Gaps (FULL)

A previous report or screenshot is not evidence for the current run. Check completion and contents after the current process or capture finishes. If test selection produces no results, check the filter and runtime context before rerunning. The pack does not change installer transactions, schedule retries or migrate project assets.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Engine or build discovery executable | No | Read-only instructions suffice; another runner would need to track platforms and engine releases | Multiple packs need the same measured, repeatable contract |
| Engine evidence routes and result checks | Yes, in skill instructions | A successful process without matching test or capture output can give a false pass | None for this change |
| Pack and fixture checks | Extend existing evals | Add the stack to the shipped pack and skill inventories; verify an explicit `--pack unreal`, catalogue suggestions with no pack enabled, OpenSpec rule delivery, JSON argv templates, URL syntax and routing | No new test of prose wording or simulated engine implementation |

## Risks / Trade-offs

- Epic documents flags and behavior, but the project chooses the target, host toolchain, test context and map. Verify these against the matched release and project commands; don't claim an engine run in this repository.
- Automated checks read only self-contained fixtures and shipped product files. Use `evals/update/test_shipped_packs.py` for real install and catalogue output, `evals/packs/test_shipped_packs.py` for pack-check, delivery and shipped skill contracts. The evidence record covers what those checks cannot execute: walkthrough and source comparison.

## ADRs

- **In force, constraining this change:** 0023 (pack ownership and additive rules), 0024 (evidence and human playtest boundaries).
- **To record during apply:** none. No reusable format or workflow changes.

## Public source brief

The `application_version=5.6` pages below verify the examples. The skill starts from the project's selected engine and uses that release, not 5.6 as a default.

- [Installed builds](https://dev.epicgames.com/documentation/unreal-engine/installed-build-reference-guide-for-unreal-engine?application_version=5.6) and [versioning](https://dev.epicgames.com/documentation/unreal-engine/versioning-of-assets-and-packages-in-unreal-engine?application_version=5.6): a launcher version, registered custom ID and an in-tree project are different lookups; build metadata identifies the actual release. Avoid writing packages with an unmatched engine.
- [Compiling projects](https://dev.epicgames.com/documentation/unreal-engine/compiling-game-projects-in-unreal-engine-using-cplusplus?application_version=5.6) and [build operations](https://dev.epicgames.com/documentation/unreal-engine/build-operations-cooking-packaging-deploying-and-running-projects-in-unreal-engine?application_version=5.6): distinguish compiling Editor modules from building and cooking a target; reuse the project's target and host-specific launcher.
- [Automation](https://dev.epicgames.com/documentation/unreal-engine/run-automation-tests-in-unreal-engine?application_version=5.6), [flags](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-command-line-arguments-reference?application_version=5.6) and [screenshots](https://dev.epicgames.com/documentation/unreal-engine/taking-screenshots-in-unreal-engine?application_version=5.6): select tests with the editor/client command line, export a fresh result, and render for screenshots. Use observable state rather than a fixed startup delay for capture.
- [Blueprint and C++](https://dev.epicgames.com/documentation/unreal-engine/coding-in-unreal-engine-blueprint-vs-cplusplus?application_version=5.6), [Data Assets](https://dev.epicgames.com/documentation/unreal-engine/data-assets-in-unreal-engine?application_version=5.6) and [SaveGame](https://dev.epicgames.com/documentation/unreal-engine/saving-and-loading-your-game-in-unreal-engine?application_version=5.6): expose native systems to authored behavior, keep tunables separate from saves and edit packages through the editor.
- [Enhanced Input](https://dev.epicgames.com/documentation/unreal-engine/enhanced-input-in-unreal-engine?application_version=5.6), [UI](https://dev.epicgames.com/documentation/unreal-engine/creating-widgets-in-unreal-engine?application_version=5.6), [audio](https://dev.epicgames.com/documentation/unreal-engine/audio-in-unreal-engine-5?application_version=5.6) and [networking](https://dev.epicgames.com/documentation/unreal-engine/networking-overview-for-unreal-engine?application_version=5.6): locate input mappings, local presentation and server authority before editing; verify from an independent client as well as a host.
