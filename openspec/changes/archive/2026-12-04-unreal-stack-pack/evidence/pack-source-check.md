# Pack source check

This is a walkthrough of the shipped instructions, not a build, engine run or dogfood result. No project, plugin, skill or tool implementation was used as source. The author compared the engine skill's instructions and examples with the versioned public Epic pages in the design source brief. The procedure, examples and wording are original; overlap consists of engine terms, path components, documented flags and the `Automation RunTest …;Quit` syntax. Epic's 5.6 [Automation page](https://dev.epicgames.com/documentation/unreal-engine/run-automation-tests-in-unreal-engine?application_version=5.6) uses singular `RunTest` and accepts `-ReportExportPath`. The [flags page](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-command-line-arguments-reference?application_version=5.6) lists `-AbsLog`, `-Unattended` and the null rendering interface. The [screenshot page](https://dev.epicgames.com/documentation/unreal-engine/taking-screenshots-in-unreal-engine?application_version=5.6) describes `Shot` and `HighResShot`. The examples name no actual project or host and contain no local absolute paths.

## Association and docs

Followed **Read the project first** with the two synthetic descriptor values used by the signal eval. Engine registrations and metadata in this table are hypothetical inputs, not machine observations.

Epic's 5.6 [Managing Game Code](https://dev.epicgames.com/documentation/unreal-engine/managing-game-code-in-unreal-engine?application_version=5.6#foreign-projects) lists the Linux registration file and the Windows registry key. Use its spelling `Unreal Engine` for the registry key, not the unspaced name in the Installed Build Reference Guide. macOS and Linux still use `UnrealEngine` for the directory. All three walkthroughs follow the exact registered ID and stop if it does not resolve; none creates a registration or opens the editor.

| Input | Result prescribed by the skill |
|---|---|
| Root descriptor with `5.6`, matching installation metadata `5.6.1` | Use that installation. Pin docs to `5.6`. |
| Nested descriptor with `{00000000-0000-4000-8000-000000000001}`, registered build `5.5.3` | Look up the entire ID, including braces. Read the version from the registered build. Pin docs to `5.5`; do not infer a version from the ID. |
| Version is not installed or GUID is unregistered | Ask before launching the project or changing its association. A different engine with the same minor version does not resolve a GUID. |
| A registered non-GUID ID | Use the same exact registration lookup as a GUID and confirm the build metadata. |
| Empty association | Verify an enclosing engine and its project layout. Look up metadata there; if no enclosing build is confirmed, ask. |
| No page for the detected release, or Epic serves another release | Report the requested version and the served version if available. Stop before relying on mismatched examples. Verify against the associated engine or ask. |

## Launch boundary

The three examples decode to argument arrays. A descriptor path with a space stays in one element, including when it is the value of `-Project=`. No example is a shell command. Automation keeps its filter and quit instruction in one element, and refuses a filter with a command separator.

On a direct argument route, keep those element boundaries. If the target reads a single command line, verify its parsing of valued flags with spaces first. For a required batch launcher, a wrapper that still calls the batch file leaves that parser in the path. Use a confirmed literal-argument route through every parser, or stop and ask. These are source walkthroughs; no shell, launcher or engine was invoked.

## Optional tools

Followed the tasks rule for a visible menu: reach the menu from the chosen map with a named input, then save an image under `evidence/` before playtest. With a configured engine MCP capture tool, use it for the image. Without one, use the rendering editor, console or the project runner. Both paths require fresh evidence of the same state and leave the playtest separate.

## Files and systems

Followed **Locate the system before editing** and **Replication**. A tuning change edits a Data Asset or Data Table through the editor, not a C++ constant or binary file bytes. A persistence change goes through versioned SaveGame data. Follow input from the mapping to the action handler; find UI display and focus under the local player; follow audio from the gameplay event to the cue, mix and listener. Keep native rules in the existing C++ boundary, expose the intended authored hooks to Blueprint, and keep authoritative changes on the server. If the editor is unavailable for a package edit, the instructions stop rather than patch `.uasset` or `.umap` bytes.

## Incomplete evidence

| Condition | Result prescribed by the skill |
|---|---|
| Build times out, exits nonzero or logs a compiler, linker, cook or asset error | Do not pass. Use the process output and the first relevant log error. |
| Automation exits zero with an empty filter result, a missing or incomplete report, failures, or a startup/load error in the log | Do not pass. Confirm the runtime and intended test filter before trying again. |
| Old output is present | Do not use it as evidence. Automation starts with fresh report and log paths. Screenshot evidence must come from the current rendering session. |
| Capture lacks the requested state or UI, or rendering is unavailable | Do not pass. Inspect the new image or report the screenshot as not assessed; a headless log is not a substitute. |

## Scripted input and debug dumps

Follow a known map and initial state, a bounded sequence of input actions, and a state or completion observation after each action. Nothing depends on a fixed sleep. Dump only the values needed at a checkpoint, with an explicit opt-in in a development or editor build. The hook is not compiled into Shipping. Neither an opt-in nor a stale log makes a shipping capture pass.

## Routing walkthrough

Multiplayer authority, reconnect, lockstep and network rollback go to `gamedev-design`'s networking reference. Offline replay and deterministic simulation go to the architecture reference; human network feel goes to `gamedev-playtest`. The engine skill names the shared reference from its replication section, while a standalone install can use the engine checks without it.
