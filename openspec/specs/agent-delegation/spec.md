# agent-delegation Specification

## Purpose
Lets the implementer and reviewer agents that Specwright delegates to load the project skills relevant to their work, the same way the orchestrating agent can.

## Requirements

### Requirement: Delegated agents can load named skills
The Claude Code `specwright-implementer` and `specwright-reviewer` definitions SHALL list the `Skill` tool. Each packet and review request SHALL name the relevant installed skills, each with its resolved `SKILL.md` path. Before working, the agent SHALL load each named skill (Claude: `Skill`; OMP: `read`; Codex: read the given path; Antigravity: `view_file` of the given path). It SHALL load only named skills, never invoke a `specwright-*` workflow skill, and take on no duty the orchestrator owns.

#### Scenario: Claude implementer loads a named skill
- **WHEN** the orchestrator dispatches a task group to `specwright-implementer` in Claude Code with a packet naming the installed skill `flutter-test-architecture`
- **THEN** the agent invokes `Skill` for `flutter-test-architecture` before editing any file, and still does not tick tasks or commit

#### Scenario: OMP reviewer loads a named skill
- **WHEN** a review request to the OMP `specwright-reviewer` names the skill `dart-patterns` with the path `C:/Users/dev/.claude/skills/dart-patterns/SKILL.md`
- **THEN** the reviewer reads `C:/Users/dev/.claude/skills/dart-patterns/SKILL.md` before writing its review, and edits no file other than its review output

#### Scenario: Workflow skills stay with the orchestrator
- **WHEN** an implementer dispatched during apply has `Skill`, and its packet names no `specwright-*` skill
- **THEN** it invokes no `specwright-*` skill and makes no commit

#### Scenario: Named skill is not installed
- **WHEN** a packet names a skill that is not installed or cannot be loaded
- **THEN** the agent's report names that skill as not loaded and does not claim to have followed it

#### Scenario: Packet names no skills
- **WHEN** no project skill applies to a task group
- **THEN** the packet says so, and the agent works without loading a skill

#### Scenario: Antigravity agents load skills from the supplied paths
- **WHEN** a task packet or review request names an installed skill and provides its resolved `SKILL.md` path in Antigravity
- **THEN** the Antigravity agent reads the supplied path with `view_file` before editing or reviewing and reports any named skill it cannot load

#### Scenario: Codex implementer loads a named skill
- **WHEN** a Codex implementer receives a packet naming a project skill and its resolved `SKILL.md` path
- **THEN** it reads that path before editing, reports whether it loaded the skill, and does not tick tasks or commit

### Requirement: Antigravity apply delegates only to native subagents
Apply in Antigravity SHALL delegate only to a `specwright-implementer` or `specwright-implementer-light` that Antigravity can invoke by name. It SHALL work inline if the native full implementer is unavailable, even when the light implementer is available. It SHALL never use another harness's definition or launch another CLI as a substitute. A failed or unconfirmed invocation SHALL stop the group, not trigger inline or another dispatch.

#### Scenario: Antigravity can spawn its implementer
- **WHEN** apply in Antigravity delegates a task group and the appropriate native implementer is available by name
- **THEN** it dispatches that group with Antigravity's subagent tool and retains responsibility for verification, task ticks and commits

#### Scenario: Only the full Antigravity implementer is available
- **WHEN** the cheap tier is on for a LIGHT change, but Antigravity can spawn only the full implementer
- **THEN** apply uses the full Antigravity implementer and says once that the light implementer was unavailable

#### Scenario: Only another harness has agent definitions
- **WHEN** Antigravity cannot spawn `specwright-implementer`, but a Claude Code or OMP definition is present in the checkout
- **THEN** apply implements inline without using another harness's definition or invoking another CLI to delegate the work

#### Scenario: Only the light Antigravity implementer is available
- **WHEN** the cheap tier is on for a LIGHT change and Antigravity can spawn the light implementer but not the full implementer
- **THEN** apply works inline and does not dispatch the light implementer

#### Scenario: A native worker exits after a partial edit
- **WHEN** an Antigravity implementer edits a file but exits without a completion report
- **THEN** apply stops the group without ticking, committing or starting another worker, confirms the original worker has stopped, and inspects the partial edits before any resumption

### Requirement: Updated agent definitions need a new session
The install/update completion report and the contributor setup SHALL say that installed skills and agent definitions take effect only in an agent session started after the install. A session that was running during the update SHALL NOT be used as evidence that the agents have the new tools.

#### Scenario: Update changes agent definitions
- **WHEN** the install prompt updates `.claude/agents/specwright-implementer.md` to a version that lists `Skill`
- **THEN** its final report tells the user to start a new agent session before relying on the updated skills and agents

#### Scenario: Old session after update
- **WHEN** the user checks the delegated agents' tools in a session that was already running before the update
- **THEN** the evals guide (`docs/evals.md`) identifies that check as invalid and asks for a new session

### Requirement: Apply delegates only within the running harness
Apply SHALL use only named Specwright subagents available through the running harness's native delegation tool. A definition on disk, a generic worker, another CLI or an external worker SHALL NOT count. If the full implementer is unavailable before dispatch, apply SHALL report that once and work inline. A failed or unconfirmed Codex invocation SHALL stop the group, not start another implementer or continue inline.

#### Scenario: Codex has a native implementer
- **WHEN** a Codex apply run delegates a group and its native tool advertises the chosen Specwright implementer
- **THEN** it starts a fresh Codex subagent by that role name with the task packet, waits for its report, and retains verification, task ticks and commits

#### Scenario: Codex cannot spawn the full role
- **WHEN** the current Codex session has no available full Specwright implementer and has access to a Claude Code definition, an external worker tool, a native light implementer, or any combination of them
- **THEN** apply reports the missing full implementer once and works inline without using any of those substitutes

#### Scenario: A Codex worker does not finish the group
- **WHEN** the native Codex dispatch fails or the worker exits without a completion report
- **THEN** apply stops before ticking or committing, starts no other worker, and confirms any started worker has stopped and inspects partial edits before resuming

### Requirement: Review subagent fallback is native
When review selection returns `subagent`, the caller SHALL use a fresh `specwright-reviewer` available by name in the running harness. It SHALL stop if no native reviewer is available rather than reuse the authoring context, another harness's definition or an external worker. This requirement does not change the reviewer CLI route.

#### Scenario: A native fallback is available
- **WHEN** review selects `subagent` and the running harness can invoke its named `specwright-reviewer`
- **THEN** it starts that subagent with review inputs in a fresh context and validates the result with `sw review record`

#### Scenario: Codex has no native fallback
- **WHEN** review selects `subagent` in Codex and only another harness's reviewer file is present
- **THEN** the caller does not dispatch, asks the user to configure cross-model review with an available CLI route, and records no verdict or pass
