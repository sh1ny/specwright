# domain-packs Specification

## Purpose
Defines what each first-party domain pack shipped in the Specwright download adds to a project's workflow: its skills, artifact rules, operation guidance, documents, init questions, signals and required packs.

## Requirements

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

### Requirement: Files a pack skill names exist in that skill
Every path under `references/`, `assets/` or `templates/` that a shipped pack skill's `SKILL.md` names SHALL exist in that skill's own directory, so a skill installed on its own never points at a file it does not carry.

#### Scenario: References resolve
- **WHEN** `gamedev-design/SKILL.md` names `references/systems-and-balance.md` and `ui-prototyping-html/SKILL.md` names `assets/prototype-template.html`
- **THEN** both files exist in the named skill's directory in the download

#### Scenario: A reference left behind by the split
- **WHEN** `gamedev-ux/SKILL.md` names `assets/prototype-template.html` but the file lives only in `ui-prototyping-html`
- **THEN** the shipped-pack eval fails, naming `gamedev-ux` and the missing path

### Requirement: Pack skills carry no third-party notice
No shipped pack skill SHALL carry a file whose name starts with `LICENSE`, `LICENCE`, `NOTICE` or `COPYING`, or a credit line containing `Adapted from` or `Ported from`. `unreal-engine` SHALL use original prose and examples derived from versioned Epic documentation, without copying third-party implementations.

#### Scenario: Clean skill trees
- **WHEN** the shipped-pack eval reads files under the four packs' `skills/` and `documents/`
- **THEN** no file name starts with `LICENSE`, `LICENCE`, `NOTICE` or `COPYING`, and no file contains `Adapted from` or `Ported from`

#### Scenario: A leftover credit
- **WHEN** a pack skill's `SKILL.md` ends with an `Adapted from` line
- **THEN** the shipped-pack eval fails, naming the skill and the file

### Requirement: gamedev creates the GDD and no other document
`gamedev` SHALL declare one document, `gdd`, with default path `docs/game/gdd.md` and a template holding a section heading for each init question. `ui-prototyping` and `godot` SHALL declare no document. The skills SHALL create `brief.md`, `narrative.md`, `ux.md` and `decisions.md` from templates under their own `templates/`, only when a design conversation first needs them.

#### Scenario: GDD created at install
- **WHEN** a project enables `ui-prototyping` and `gamedev`, has no `docs/game/gdd.md`, and the install finishes
- **THEN** `docs/game/gdd.md` exists with the pack template's content, and no `brief.md`, `narrative.md`, `ux.md` or `decisions.md` is created

#### Scenario: An existing GDD
- **WHEN** the project already has `docs/game/gdd.md`, or sets `packs.gamedev.documents.gdd` to `design/gdd.md` and that file exists
- **THEN** the file is unchanged and the report lists it as kept

#### Scenario: Templates shipped with their skills
- **WHEN** the shipped-pack eval reads the gamedev skills
- **THEN** `brief.md`, `decisions.md`, `narrative.md` and `ux.md` templates each exist under the `templates/` of the skill that names them

### Requirement: Only gamedev asks init questions
`gamedev` SHALL declare six init questions, one each on genre and reference games, core fantasy and pillars, what the first playable must prove, platforms and primary input, narrative weight, and the accessibility floor. `ui-prototyping` and `godot` SHALL declare none, because they have no document to hold the answers.

#### Scenario: Questions with a home
- **WHEN** the shipped-pack eval reads `gamedev`'s `init.questions`
- **THEN** there are six, and the GDD template has a section heading that each question names

#### Scenario: A question with no document
- **WHEN** `godot` or `ui-prototyping` declares an init question
- **THEN** the shipped-pack eval fails, naming the pack

### Requirement: gamedev proposal lines
With `gamedev` enabled, the proposal instructions SHALL carry lines that:
- class a gameplay, story or UI request as tuning (data only), tweak (edit the GDD section it cites) or new behaviour (designed in the GDD first);
- make a new resource, currency or reward cite the GDD lines naming its sources and sinks;
- carry the cited section's feel words into a scenario or the playtest question.

#### Scenario: Proposal lines delivered
- **WHEN** a fixture project enables `ui-prototyping` and `gamedev`, and `openspec instructions proposal` runs
- **THEN** its rules hold each `[pack:gamedev]` proposal line exactly once, including one naming tuning, tweak and new behaviour and one naming sources and sinks

#### Scenario: No pack enabled
- **WHEN** the same fixture project has no `packs:` key
- **THEN** no output of `openspec instructions` for any artifact, `apply` or `archive` contains `[pack:`

### Requirement: gamedev specs lines
With `gamedev` enabled, the specs instructions SHALL carry lines that:
- give a change to saved data a scenario that loads the previous version's save;
- leave timing and feel to the playtest, and let evidence or a test prove layout;
- give a changed fail state an automated check that doing nothing does not win.

#### Scenario: gamedev specs lines delivered
- **WHEN** a fixture project enables `ui-prototyping` and `gamedev`, and `openspec instructions specs` runs
- **THEN** its rules hold one `[pack:gamedev]` line each naming a previous version's save, the playtest for feel, and doing nothing, and no gamedev design line

### Requirement: gamedev design lines
With `gamedev` enabled, the design instructions SHALL carry lines that:
- keep tuning values as hypotheses in data the game loads;
- give a per-frame or hot-path change a measurable frame-time or memory budget, and say how it is measured.

#### Scenario: gamedev design lines delivered
- **WHEN** a fixture project enables `ui-prototyping` and `gamedev`, and `openspec instructions design` runs
- **THEN** its rules hold one `[pack:gamedev]` line each naming data the game loads and a frame budget, and no gamedev specs line

### Requirement: gamedev tasks and apply lines
With `gamedev` enabled, the tasks instructions SHALL carry lines that:
- end player-visible work with a `[user]` playtest task, which says whether the designer or a fresh player plays when it judges difficulty or learnability;
- give input changes evidence for each declared input device.

The apply instructions SHALL carry a line that checks game code against `gamedev-design`'s game code checks. The lines, and every file of the `gamedev` and `ui-prototyping` skills, SHALL name no engine.

#### Scenario: Tasks and apply lines delivered
- **WHEN** a fixture project enables `ui-prototyping` and `gamedev`, and `openspec instructions` runs for `tasks` and `apply`
- **THEN** the tasks rules hold the `[pack:gamedev]` lines exactly once, one naming the `[user]` marker and a fresh player, and the apply guidance holds one `[pack:gamedev]` line naming `gamedev-design`

#### Scenario: Engine-neutral wording
- **WHEN** the shipped-pack eval reads every `gamedev` and `ui-prototyping` line and every file under their `skills/` and `documents/`, references and templates included
- **THEN** none contains `Godot` (in any case), `.tres` or `MCP`

### Requirement: ui-prototyping settles undecided layout with a prototype
With `ui-prototyping` enabled, the proposal instructions SHALL carry a line saying that a UI change whose layout or flow is undecided is settled with a clickable prototype (`ui-prototyping-html`) before it is specified.

#### Scenario: Prototype line delivered
- **WHEN** a project enables `ui-prototyping` and `openspec instructions proposal` runs
- **THEN** the rules hold one `[pack:ui-prototyping]` line naming `ui-prototyping-html`

#### Scenario: The line's pack is removed
- **WHEN** `ui-prototyping` and `gamedev` are removed from `packs:` and the install reruns
- **THEN** no `[pack:ui-prototyping]` or `[pack:gamedev]` line remains in `config.yaml`, and `docs/game/gdd.md` is kept

### Requirement: ui-prototyping defaults are neutral
`ui-prototyping-html`'s prototype template SHALL default to a system font stack and a stage that follows the window, with no fixed pixel size. The calling skill supplies the stage, font, input model and save folder. `gamedev-ux` SHALL pass the game values and `docs/game/prototypes/` as the save folder.

#### Scenario: Neutral template
- **WHEN** the shipped-pack eval reads `ui-prototyping-html/assets/prototype-template.html`
- **THEN** it names `system-ui` in a font stack and sets no fixed stage width or height in pixels

#### Scenario: Game settings passed
- **WHEN** the shipped-pack eval reads `gamedev-ux/SKILL.md` and `ui-prototyping-html/SKILL.md`
- **THEN** `gamedev-ux` names `ui-prototyping-html` and gives a value for each of the settings `stage`, `scaling`, `font`, `input model` and `save folder`, the save folder being `docs/game/prototypes/`, and `ui-prototyping-html` lists the same five setting names with a neutral default each

#### Scenario: A missing game setting
- **WHEN** `gamedev-ux/SKILL.md` gives no value for `font`, or names a setting that `ui-prototyping-html` does not list
- **THEN** the shipped-pack eval fails, naming `gamedev-ux` and the setting

### Requirement: godot asks for an in-engine evidence task
With `godot` enabled, the tasks instructions SHALL carry a line asking that player-visible work in the Godot project gets an `[evidence]` task, placed before any playtest task. The task names the screen or state it captures and how the run reaches it, and saves under `evidence/`:
- a log from a headless run;
- or a screenshot from a windowed or editor run, or Movie Maker (`--write-movie`).

It uses a configured Godot MCP server when there is one.

#### Scenario: godot with gamedev
- **WHEN** a project enables `ui-prototyping`, `gamedev` and `godot`, and `openspec instructions tasks` runs
- **THEN** the rules hold the `[pack:gamedev]` playtest line and a `[pack:godot]` line naming `[evidence]` and `evidence/`, each exactly once

#### Scenario: Not tied to one tool
- **WHEN** the shipped-pack eval reads the `godot` tasks line
- **THEN** the line names a headless run for a log and `--write-movie` or a windowed run for a screenshot, and names no paid product

### Requirement: godot keeps tunables in resources
With `godot` enabled, the design instructions SHALL carry a line keeping tunables in `.tres` resources that the game loads.

#### Scenario: Design line delivered
- **WHEN** a project enables `godot` and `openspec instructions design` runs
- **THEN** the rules hold one `[pack:godot]` line naming `.tres`

### Requirement: Signals suggest the packs for game projects
`gamedev` SHALL list signals for common engine project files: `project.godot` at the root or nested, `*.uproject`, `ProjectSettings/ProjectVersion.txt` and `game.project`, plus `docs/game/gdd.md`. `godot` SHALL list `project.godot` at the root or nested. `ui-prototyping` SHALL list no signal: it is offered as a pack that `gamedev` requires.

#### Scenario: A nested Godot project
- **WHEN** roadmap init runs in a repo whose only engine file is `Source/Game/project.godot`
- **THEN** the catalogue's signals match it for `gamedev` and `godot`, and the `gamedev` offer names `ui-prototyping` as required

#### Scenario: No engine file
- **WHEN** roadmap init runs in a repo with no file matching any signal
- **THEN** no pack is offered

### Requirement: Signals match under either reading of a nested glob
Each shipped signal that uses `**/` SHALL have a root form beside it, so it matches the same files whether `**/` is read as zero or more leading directories or as at least one.

#### Scenario: Root file under the strict reading
- **WHEN** the repo's only engine file is `project.godot` at the root, and `**/` is read as at least one directory
- **THEN** `project.godot` still matches through its root-form signal, for both `gamedev` and `godot`

#### Scenario: A nested signal without its root form
- **WHEN** a shipped pack lists `**/game.project` but not `game.project`
- **THEN** the shipped-pack eval fails, naming the pack and the signal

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

### Requirement: Unreal verification requires a trusted associated engine
`unreal-engine` SHALL execute checks only with a matching engine independently installed or approved by the operator. An engine located in, supplied by, or reached through a redirect from the selected checkout, including an in-tree engine for an empty association, is not independently installed. Checkout-provided registration, layout and version metadata describe the association, not the engine's provenance. An unconfirmed association still stops execution.

#### Scenario: An independently installed engine matches
- **WHEN** an independently installed engine matches the selected checkout's association
- **THEN** the engine prerequisite is met, without granting permission to run the checkout

#### Scenario: Matching metadata does not establish engine provenance
- **WHEN** the associated engine matches the version or build layout but neither independent installation nor operator approval of the resolved engine can be confirmed
- **THEN** the skill does not execute the check and asks the operator to identify or approve the engine

#### Scenario: A checkout-supplied engine needs operator approval
- **WHEN** the matching engine is in-tree or otherwise supplied by the selected checkout
- **THEN** the engine prerequisite remains unmet until the operator approves that installation

### Requirement: Unreal verification requires an authorized run
`unreal-engine` SHALL require explicit operator permission to run the selected checkout locally, or use an isolated runner without access to the user's files, credentials or sessions. The engine and execution gates apply to all routes that build, load or run the checkout, including project commands, editor and MCP operations. If either gate is unmet, only static inspection proceeds and the runtime check is reported as not run. Missing or incomplete results are not a pass.

#### Scenario: An authorized local run can proceed
- **WHEN** the engine prerequisite is met and the operator explicitly permits local execution of the selected checkout
- **THEN** the skill allows the requested runtime check, subject to the existing check-specific requirements

#### Scenario: A general verification request is not permission to run the checkout
- **WHEN** the engine is trusted but the operator has not explicitly permitted local execution and no qualifying isolated runner is confirmed
- **THEN** the skill limits work to static inspection, reports the runtime check as not run and asks before executing locally

#### Scenario: A credential-free runner can verify without local execution
- **WHEN** the engine is trusted and the requested check can run on a confirmed isolated runner that cannot access the user's files, credentials or sessions
- **THEN** the skill allows the check there without treating that run as permission to execute locally

#### Scenario: A configured engine tool is not permission to run the checkout
- **WHEN** an engine MCP server or editor automation tool is configured but there is no explicit local permission or qualifying isolated runner
- **THEN** the skill does not use it to load or run the checkout, continues with static inspection and reports the affected check as not run

#### Scenario: An isolated run fails
- **WHEN** the isolated runner stops without a complete result
- **THEN** the skill reports the failed run without marking the check as passed or falling back to unauthorized local execution
