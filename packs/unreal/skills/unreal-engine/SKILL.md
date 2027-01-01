---
name: unreal-engine
description: "Use for Unreal projects with a .uproject: find the associated engine build, compile or run Automation without rendering, capture in-engine logs or screenshots, and work with C++, Blueprints, Data Assets, SaveGame, input, UI, audio or replication."
---

# Unreal Engine practice

## Read the project first

1. Find the tracked or non-ignored `.uproject` at the root or below it. Read it as JSON. If more than one descriptor is relevant and the task does not select one, ask which to use. Note its modules, plugins and `EngineAssociation`. Inspect the project's `Config/` and `Source/` for the default map, game mode, targets and systems the task touches.
2. Resolve the associated engine before running anything:
   - **Version:** For a value such as `5.6`, locate a candidate Launcher or project-pinned installation. Read `Engine/Build/Build.version` and confirm the major/minor, and the patch if the association pins one.
   - **Build GUID or other registered ID:** Look up the exact ID, including any braces. Follow its entry to the engine root and read `Engine/Build/Build.version`. The ID is not a version. A different install with the same version is not the same build.
     - Windows: read the value named by the ID under `SOFTWARE\Epic Games\Unreal Engine\Builds` in `HKEY_CURRENT_USER`.
     - macOS: read the `[Installations]` entry in `Library/Application Support/Epic/UnrealEngine/Install.ini` under the current user's home.
     - Linux: look up the ID in the user's engine registration file, normally `~/.config/Epic/UnrealEngine/Install.ini`.
   - **Empty:** For a project kept inside the engine tree, confirm the enclosing engine and that the project belongs to its `.uprojectdirs` layout. Read that engine's `Engine/Build/Build.version`. Do not substitute an unrelated installation.
3. Read `MajorVersion`, `MinorVersion` and `PatchVersion` from that build. Find the editor and build launcher in the **same** installation. If the descriptor, registration, metadata or matching executable cannot be confirmed, stop and ask. Do not edit the association or open the project in another build to check it.
4. Use the version in the [documentation targets below](#version-matched-documentation), not the site's latest default. Check the version the page actually serves. If it is missing or different, report the detected version and any version shown. Stop before relying on those examples. Check the behavior against available engine headers or source, use a runtime check only after both gates below pass, or ask.

## Before building, loading or running the checkout

Pass both gates before launching an engine tool or using any route that builds, loads or runs the checkout. This includes cook and package steps, Automation, editor and MCP operations, project scripts, and evidence capture.

1. **Confirm the engine's source.** Resolve the engine root and the tools the check will use, following links and junctions. Use an engine independently installed outside the checkout or get the operator's approval for the exact resolved installation. An engine in, supplied by, or reached through a redirect from the checkout is not independently installed, including an enclosing engine supplied with an in-tree project. A matching version, registration or layout does not establish provenance. Ask if you cannot confirm the source; do not launch the candidate to identify it.
2. **Confirm where the checkout may run.** For local execution, require the operator's explicit permission for this checkout and the intended operations. A request to verify and a configured command, editor or MCP server do not grant it. Otherwise use a confirmed isolated runner that cannot access the operator's files, credentials or sessions. Confirm the engine on that runner and ensure every runtime step stays there. If neither run route is available, ask the operator for local permission before launching anything. Recheck if the checkout receives external changes, or the engine, operation or runner changes. If the isolated run fails, report it; do not fall back to local execution without explicit permission.

If either gate is unmet or the operator declines, inspect files as text. Report which runtime checks did not run and which editor-dependent edits were not made. Do not mark the checks as passed.

## Run the smallest check that proves the change

Prefer the project's existing commands, test filters and CI target. The JSON arrays below show process arguments, not shell commands. Decode the array, substitute within each element, and pass the launcher and its arguments to the process tool as separate fields. Never join the elements into shell source or paste substituted values into a shell command.

On Windows, even a direct launcher may encode the list as a single command line. Check the matched release's documentation or a recorded check on that build for how the target receives values with spaces, including `-Project=`, `-ExecCmds=`, `-ReportExportPath=` and `-AbsLog=`. For `.bat` launchers, use a project-owned batch wrapper that bypasses the batch parser, or verified host-specific handling that preserves each literal argument through every parser. A wrapper that calls the batch file does not bypass the parser. If the required shell or target parsing is not verified, stop and ask.

Use a finite project or CI deadline that stops the process tree. If there is no configured deadline, choose a finite limit before starting or ask when the right limit is unclear. Wait for the process to exit before reading the final results or reusing its files.

### Build without opening the editor

For native changes, compile the project's Development Editor target before running editor tests. Use the exact Editor target name declared by `*.Target.cs` (for example, pass `MyGameEditor` unchanged), the host platform and the build launcher from the associated engine. On Windows that is `Build.bat` under `Engine/Build/BatchFiles/`; find the matching platform `Build.sh` on Linux or macOS. A Blueprint-only project may not have a native Editor target; don't invent one.

```json unreal-build
["{build-launcher}", "{editor-target}", "{host-platform}", "Development", "-Project={project.uproject}"]
```

When the check needs cooked content or a packaged build, use the project's Automation Tool `BuildCookRun` command and target platform instead. A cook commandlet (`-run=cook`) checks cooking, not compilation or packaging; do not add `-NullRHI` indiscriminately to a cooker or rendering check. Keep its process output and the build/cook log. Fail on timeout, nonzero exit, or compiler, linker, cook or asset-load errors in the log. Report the first relevant error with the target and configuration.

### Run non-rendering Automation tests

Use the command-line editor from the matched installation. On Windows, use `UE4Editor-Cmd.exe` for UE 4.27 and `UnrealEditor-Cmd.exe` for UE 5.x. On other hosts, use the corresponding editor executable. Select one known test filter in that runtime, without engine command separators or line breaks. Make sure required project test modules and plugins are already enabled. `-Unattended` prevents prompts; `-NullRHI` disables rendering. Do not use this route for viewport, screenshot or rendering tests.

```json unreal-automation
[
  "{editor-cli}",
  "{project.uproject}",
  "-Unattended",
  "-NullRHI",
  "-ExecCmds=Automation RunTest {filter};Quit",
  "-ReportExportPath={report-dir}",
  "-AbsLog={log-file}"
]
```

Choose a new report directory and log file for each run. Resolve `-AbsLog` to the current run's log path at launch. Require a zero process exit, a completed report containing the intended tests with passing results, and a clean log for the check. Scan for test failures or crashes, `Fatal error`, `: Error:` and missing modules, maps or assets. A missing, empty or incomplete report, zero matching tests or a timeout is not a pass. If a filter finds nothing, check its full test name and runtime context before rerunning.

### Collect logs or screenshots

For a player-visible change, put the `[evidence]` task before playtest. Name the screen or state, the map and actions or test that reach it, and one destination under the change's `evidence/`. Save a fresh log with the expected state or passing check, or capture a screenshot in a rendering session. Use the configured engine MCP server when it provides the required capture route. If there is none, use the editor, console or the project's runner; do not install a tool on your own.

```json unreal-render
["{editor}", "{project.uproject}", "{map}", "-game", "-windowed"]
```

Use a render-capable client or Play In Editor. Wait for the named state, then use `Shot` or `HighResShot` and take the newly written image from `Saved/Screenshots/`. For a UI check, use a window capture if the engine screenshot omits the UI. Open the image and verify the intended client, state and UI are visible before saving it as evidence. A null renderer or dedicated server cannot provide this image. If no rendering route works, report the screenshot as not assessed; a log does not replace it. A screenshot does not establish timing or feel; the player judges that in playtest.

For scripted input, use an existing functional test or a project-owned input driver. Start from a known map and state. Bound the action sequence and wait for an observable condition after each action instead of sleeping. Fix seeds or reset save data when they affect the outcome; use a scratch save slot. Use the real input path when the task checks remapping, focus or a device. For a state dump, log one small structured record per checkpoint with the role and relevant values. Compile the hook only into supported development or editor builds, require explicit opt-in, and never enable it in Shipping or dump credentials or player data.

## Locate the system before editing

| Area | Where to work |
|---|---|
| Gameplay | Keep reusable rules, invariants and performance-critical systems in C++ when the project uses native modules. Expose a narrow Blueprint interface for authored behavior, presentation and per-asset defaults. Follow the project's boundary; do not convert the project to C++ for a small Blueprint edit. |
| Tunables | Use Data Assets for related settings consumed as a unit, or Data Tables for data keyed by stable row IDs. Keep units and validation near the schema. Do not use loaded shared assets as mutable per-player state. |
| Saves | Store player progress in versioned `SaveGame` data, not a modified content asset. Use the project's slot and migration policy; exercise old saves with disposable fixtures. |
| Input | Inspect `Config/DefaultInput.ini` and the project's input setup. With Enhanced Input, inspect Input Actions and Input Mapping Contexts, the local player that owns each context and the code or Blueprint that binds actions. Test the device the change affects. |
| UI | Find the project's Widget Blueprints and the local player code that displays them, assigns focus and changes input mode. Keep state changes in the owning gameplay system and make widgets display it. Check focus returns when a menu closes. |
| Audio | Follow the cue or MetaSound triggered by the gameplay event, then its mix, attenuation and the listener. Test audio in a run that enables it. A headless log can prove a trigger, not what the player hears. |

Edit checked-in text such as C++, `*.Build.cs`, `*.Target.cs`, JSON descriptors and `.ini` configuration through the normal source workflow. Use the matched editor or a project-approved editor automation tool for `.uasset` and `.umap` files. Never hand-edit, hex-patch or text-merge those packages. Use editor-supported moves and reference fixups, then reopen or load the edited assets and inspect the log. If the edit requires the editor and it is not available, stop rather than approximate it with a binary write. Treat generated build products and caches as outputs, not the source of a fix. For structural reflected C++ changes, close the editor and rebuild rather than treating a Live Coding session as build evidence.

## Replication

- Identify the server-owned rules and the state each client is allowed to see. Put server-only rules in the owning system (often GameMode); use GameState or PlayerState for required shared match or player data. Display it in local widgets. Do not use a client widget or GameInstance as replicated truth.
- Send requests from the owning client through an actor it owns. The server validates intent and applies the change, then replicates lasting state. Use replicated properties and `RepNotify` where appropriate. Use RPCs for requests and transient events; a past multicast does not reconstruct state for a late joiner. Avoid reliable messages on every tick.
- Check with the server and at least one separate client process. Include a late join, disconnect or correction when the change affects it. Use the project's listen or dedicated server mode, test the remote client rather than only the host, and simulate lag and loss before judging synchronization.
- If installed, read `gamedev-design` and its `networking-and-multiplayer.md` reference for the design questions and verification cases. The engine check does not require that pack.

## Version-matched documentation

Replace `{major.minor}` in these Epic URL templates with the confirmed engine release. Inspect the returned page version before using its flags or API names.

| Need | Epic URL template |
|---|---|
| Build registration | `https://dev.epicgames.com/documentation/unreal-engine/managing-game-code-in-unreal-engine?application_version={major.minor}` |
| Engine and package versions | `https://dev.epicgames.com/documentation/unreal-engine/versioning-of-assets-and-packages-in-unreal-engine?application_version={major.minor}` |
| Build targets and cooking | `https://dev.epicgames.com/documentation/unreal-engine/build-configurations-reference-for-unreal-engine?application_version={major.minor}` and `https://dev.epicgames.com/documentation/unreal-engine/build-operations-cooking-packaging-deploying-and-running-projects-in-unreal-engine?application_version={major.minor}` |
| CLI, Automation and capture | `https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-command-line-arguments-reference?application_version={major.minor}`, `https://dev.epicgames.com/documentation/unreal-engine/run-automation-tests-in-unreal-engine?application_version={major.minor}` and `https://dev.epicgames.com/documentation/unreal-engine/taking-screenshots-in-unreal-engine?application_version={major.minor}` |
| Authoring and saves | `https://dev.epicgames.com/documentation/unreal-engine/coding-in-unreal-engine-blueprint-vs-cplusplus?application_version={major.minor}`, `https://dev.epicgames.com/documentation/unreal-engine/data-driven-gameplay-elements-in-unreal-engine?application_version={major.minor}` and `https://dev.epicgames.com/documentation/unreal-engine/saving-and-loading-your-game-in-unreal-engine?application_version={major.minor}` |
| Input, UI and audio | `https://dev.epicgames.com/documentation/unreal-engine/enhanced-input-in-unreal-engine?application_version={major.minor}`, `https://dev.epicgames.com/documentation/unreal-engine/creating-widgets-in-unreal-engine?application_version={major.minor}` and `https://dev.epicgames.com/documentation/unreal-engine/audio-in-unreal-engine-5?application_version={major.minor}` |
| Replication | `https://dev.epicgames.com/documentation/unreal-engine/networking-overview-for-unreal-engine?application_version={major.minor}` and `https://dev.epicgames.com/documentation/unreal-engine/play-in-editor-multiplayer-options-in-unreal-engine?application_version={major.minor}` |

| Version boundary | What to check |
|---|---|
| 4.27 vs 5.x | The editor executable family changes from `UE4Editor` to `UnrealEditor`. Use launch and cook options for that release. Do not use a version conversion as a verification step. |
| Input and audio across 5.x | Do not assume a migration to Enhanced Input or MetaSounds. Identify the system the project uses and check the API and asset conventions in its release. |
| Replication across 5.x | Check whether the project uses generic replication, Replication Graph or Iris before applying version-specific advice. Do not switch replication systems as part of a feature check. |

Specwright owns task completion, reviews and shipping. This skill supplies engine checks and evidence; it does not mark a playtest as passed.
