## RENAMED Requirements

- FROM: `### Requirement: The download ships the ui-prototyping, gamedev and godot packs`
- TO: `### Requirement: The download ships the first-party packs`

## MODIFIED Requirements

### Requirement: The download ships the first-party packs
The Specwright download SHALL contain the `ui-prototyping`, `gamedev`, `godot` and `unreal` packs, all accepted by `sw update pack-check`. `gamedev` SHALL require `ui-prototyping`. The other three packs SHALL have no prerequisites.

#### Scenario: The shipped packs pass pack-check
- **WHEN** `sw update pack-check --download <repo>` runs over the repository's own `packs/`
- **THEN** it exits 0 and reports `ui-prototyping`, `gamedev`, `godot` and `unreal`, each with `"ok": true`

#### Scenario: gamedev without its shared pack
- **WHEN** a project's `packs:` enables `gamedev` but not `ui-prototyping`
- **THEN** the install stops before any write with refusal `pack_requires` naming `gamedev` and `ui-prototyping`

#### Scenario: godot on its own
- **WHEN** a project's `packs:` enables only `godot`
- **THEN** plan reports no `pack_requires` refusal and installs only `godot-engine`

### Requirement: Each pack ships its listed skills
`ui-prototyping` SHALL ship `ui-prototyping-html`. `gamedev` SHALL ship `gamedev-design`, `gamedev-narrative`, `gamedev-ux` and `gamedev-playtest`. `godot` SHALL ship `godot-engine` and `unreal` SHALL ship `unreal-engine`. Each skill's `SKILL.md` name SHALL equal its directory and its description SHALL be at most 600 characters, because descriptions load into every session that enables the pack.

#### Scenario: Skills installed with their packs
- **WHEN** a project enables all four shipped packs and the install finishes
- **THEN** each chosen skills directory holds exactly those seven pack skills, and `packs.json` records each under its pack

#### Scenario: A description too long
- **WHEN** a shipped pack skill's `description` is 601 characters long
- **THEN** the shipped-pack eval fails, naming the skill and its length

### Requirement: Pack skills carry no third-party notice
No shipped pack skill SHALL carry a file whose name starts with `LICENSE`, `LICENCE`, `NOTICE` or `COPYING`, or a credit line containing `Adapted from` or `Ported from`. `unreal-engine` SHALL use original prose and examples derived from versioned Epic documentation, without copying third-party implementations.

#### Scenario: Clean skill trees
- **WHEN** the shipped-pack eval reads files under the four packs' `skills/` and `documents/`
- **THEN** no file name starts with `LICENSE`, `LICENCE`, `NOTICE` or `COPYING`, and no file contains `Adapted from` or `Ported from`

#### Scenario: A leftover credit
- **WHEN** a pack skill's `SKILL.md` ends with an `Adapted from` line
- **THEN** the shipped-pack eval fails, naming the skill and the file

## ADDED Requirements

### Requirement: The unreal pack installs and supplies rules independently
The `unreal` pack SHALL ship one skill, `unreal-engine`, and declare no prerequisite, project document or init question. Its design rule SHALL put tunables in Data Assets or Data Tables rather than code. Its tasks rule SHALL place an `[evidence]` task before any playtest of player-visible work. The task names the state and how to reach it, and saves a log or screenshot under `evidence/`. It does not depend on a particular tool and uses an engine MCP server when configured.

#### Scenario: Standalone installation
- **WHEN** a fixture project installs Specwright with `--pack unreal` only
- **THEN** every selected skills directory receives only `unreal-engine` in addition to the core skills
- **AND** no extra pack, project document or init question is installed

#### Scenario: Rules reach their artifacts
- **WHEN** a fixture project enables only `unreal` and requests `design` and `tasks` instructions
- **THEN** each artifact gets its manifest rule exactly once with the `[pack:unreal]` prefix and does not receive the other artifact's rule
- **AND** the design rule names Data Assets or Data Tables

#### Scenario: Evidence rule retains its task marker and destination
- **WHEN** a fixture project receives the `unreal` tasks rule
- **THEN** it includes the `[evidence]` marker and the `evidence/` destination

#### Scenario: An evidence task does not depend on a particular tool
- **WHEN** the rule is followed for player-visible work with and without a configured engine MCP server
- **THEN** the evidence task names a screen or state, how to reach it, and which log or screenshot to save before playtest in both cases
- **AND** only the configured case uses the server

### Requirement: The unreal signal matches a root or nested project
The installed pack catalogue SHALL suggest `unreal` for root and nested `.uproject` files under both the zero-or-more and at-least-one-directory readings of `**/`. A signal SHALL NOT enable the pack.

#### Scenario: Both project locations and glob readings
- **WHEN** each fixture has one `.uproject`, at the root or nested, and the installed signals are matched using either reading of `**/`
- **THEN** the `unreal` signal matches in all four cases, without enabling `unreal` in the install record

#### Scenario: Similar filename is not a project
- **WHEN** a fixture project contains a `.uproject.bak` file but no actual `.uproject`
- **THEN** the `unreal` signal does not match under either reading

### Requirement: The stack skill checks the associated engine without changing it
`unreal-engine` SHALL read the project descriptor first and resolve a version, registered build ID or empty in-tree association. Use versioned Epic docs for the confirmed build; ask before launch or writes if unconfirmed. Keep this in shipped instructions, not a second resolver or a test-only mirror. The skill SHALL guide C++ and Blueprint ownership, tuning, saves, input, UI, audio and replication without hand-editing binary assets.

#### Scenario: Version and build associations
- **WHEN** the project-reading instructions are followed with numeric, GUID, other registered ID and empty associations
- **THEN** the numeric branch selects the matching version, the ID branch resolves the registered build and reads its version, and the empty branch confirms the enclosing engine and project layout
- **AND** an unavailable version, missing registration or unconfirmed enclosing build stops before launch or writes
- **AND** if Epic has no page for the detected version or serves another version, the instructions report what version was shown, if any, and stop before using it as matching guidance

#### Scenario: Documentation version comes from the build
- **WHEN** the shipped skill is checked for any linked or bare URL on `dev.epicgames.com` under `/documentation/`
- **THEN** at least one is present and each uses `application_version={major.minor}`, replaced with the detected engine's major/minor before use

#### Scenario: A project change crosses an engine boundary
- **WHEN** the skill is followed for a tuning, save, input, UI, audio or replication change
- **THEN** it locates the relevant systems and distinguishes C++ rules from Blueprint or content authoring, without hand-editing binary assets

### Requirement: In-engine checks distinguish logs from screenshots
`unreal-engine` SHALL give unattended build and Automation routes with timeouts, captured exit status and log inspection. Automation must run the intended tests; a clean exit with no tests run is not a pass. A screenshot requires a rendering run. The skill SHALL describe bounded scripted input and a debug-only state dump as project-owned ways to reach and observe a state, without requiring an extra tool.

#### Scenario: Command examples select the appropriate execution path
- **WHEN** the three named build, Automation and render fences in the skill are parsed as JSON arrays of strings
- **THEN** the Editor build starts with a target ending in `Editor` after the launcher and has a `-Project=` descriptor argument
- **AND** Automation and rendering start with the project descriptor after the launcher
- **AND** Automation includes `-Unattended`, `-NullRHI`, a nonempty `Automation RunTest` filter in `-ExecCmds`, and `-ReportExportPath=` with a value
- **AND** rendering passes `-game` without a null renderer; flag names are compared without regard to case

#### Scenario: Broken examples are refused by the pack eval
- **WHEN** a rendering example adds `-NullRHI` in any case; a named template is missing, duplicated, not a JSON array of strings or left in a non-`json` fence; the Editor target, a required descriptor or a valued export path is missing; or an Epic documentation URL hardcodes a version
- **THEN** the shipped-pack eval reports the bad or missing example

#### Scenario: Command arguments cross a parser boundary
- **WHEN** a check is launched with a substituted path or other value
- **THEN** the instructions pass the argument elements directly rather than joining them into a shell command
- **AND** if the host requires a shell or the target parses a single command line, launch only with verified literal argument handling through each parser; otherwise stop and ask

#### Scenario: Results are incomplete or missing
- **WHEN** the verification instructions are followed with a timeout, a nonzero exit, a logged failure, a missing or empty test result, or a missing image on its requested route
- **THEN** none is recorded as passing evidence

#### Scenario: A reproducible run reaches a requested state
- **WHEN** a check needs scripted input or a state dump
- **THEN** the instructions bound the input sequence and wait for an observable result; state dumps require an explicit opt-in in a development-only build and are not enabled in shipping builds

### Requirement: Multiplayer design stays engine-neutral
`gamedev-design` SHALL route multiplayer work only to `references/networking-and-multiplayer.md`. The reference covers authority, synchronisation, latency, joining, disconnects and verification. `unreal-engine` SHALL name `gamedev-design` and the reference basename as optional reading in its replication guidance, not as a local path or dependency.

#### Scenario: The shared reference is reachable and engine-neutral
- **WHEN** the shipped pack checks inspect the `gamedev-design` reference table and both pack trees
- **THEN** exactly one routing row names `references/networking-and-multiplayer.md`, that file exists, and the stack skill names the companion skill and reference without making it an install dependency

#### Scenario: Related topics keep separate owners
- **WHEN** routing a multiplayer, rollback networking or offline replay design question
- **THEN** multiplayer and rollback networking go to the multiplayer reference, and offline replay goes to the architecture reference without a second set of multiplayer questions

### Requirement: Engine guidance and installation paths stay isolated
Unreal-specific API names, file extensions, tools and terminology SHALL stay inside `unreal` among the shipped packs' rules, context, guidance, questions, skills and documents. Discovery metadata and the general pack catalogue and guide may name supported packs. The stack skill and shared reference SHALL ship without real project or machine names or local absolute paths.

#### Scenario: Engine identifiers in other packs are refused
- **WHEN** the engine's bare name or Unreal-specific identifiers appear in another pack's guidance, including the multiplayer reference
- **THEN** the shipped-pack eval reports the offending file or rule, while engine discovery glob metadata remains valid

#### Scenario: Bundled guidance uses portable paths
- **WHEN** the stack pack and shared reference are checked for literal absolute filesystem paths
- **THEN** none is present, and URLs, variable roots, placeholders, relative evidence paths and virtual `/Game/`, `/Engine/` and `/Script/` package paths are not counted as filesystem paths

#### Scenario: A local absolute path is rejected
- **WHEN** a Windows drive path, UNC path or absolute POSIX path appears in the shipped stack guidance or multiplayer reference
- **THEN** the shipped-pack eval names the offending file
