# Packs

A pack is an optional bundle of skills, config lines and documents that ships in the Specwright release and adds to the core workflow without relaxing a gate. Its skills add domain knowledge; its lines reach the agent through `openspec instructions` for the artifacts, apply and archive; its documents are created once and then belong to the project.

To enable packs, list them under `packs:` in `openspec/specwright.yaml`, keyed by pack name, with optional document path overrides, then rerun the install prompt:

```yaml
packs:
  ui-prototyping: {}
```

A pack that requires another needs both listed; the install never enables one on its own. Removing a pack from `packs:` and rerunning the install removes its skills and lines and keeps its documents. In v1 packs are refused on a planning store and for skills directories outside the project (user-level). See [packs/README.md](../packs/README.md).

| Pack | Requires | What it adds |
|---|---|---|
| `ui-prototyping` | none | `ui-prototyping-html`: clickable single-file HTML prototypes that settle an undecided layout or flow before it is specified, and visual identity as design tokens. Creates no document. |
| `gamedev` | `ui-prototyping` | Engine-neutral game development: `gamedev-design` (ideation, the brief, the GDD, genres, systems and balance, levels and encounters, multiplayer design, game code checks), `gamedev-narrative`, `gamedev-ux` and `gamedev-playtest`. Creates `docs/game/gdd.md`, asks six init questions, and adds lines that make gameplay changes cite the GDD, state their frame budgets and end with a `[user]` playtest task. |
| `godot` | none | `godot-engine`: in-engine evidence (a log from a headless run, a screenshot from a windowed run or `--write-movie`), Resources as data, hand-editing `.tscn`/`.tres`, Theme and focus, pixel-art scaling, localization, test runners and the Godot 4 changes. Adds a design line for `.tres` tunables and an `[evidence]` task before any playtest. Usable with or without `gamedev`. |
| `unreal` | none | `unreal-engine`: find the associated engine, compile the project, run Automation tests and collect logs or screenshots. Builds and runs require a trusted engine and either explicit local permission or an isolated runner without access to your files, credentials or sessions. Without both, the skill inspects files only. Adds a design rule for Data Asset or Data Table tunables and an `[evidence]` task before playtest. Root and nested `.uproject` files suggest the pack. |
