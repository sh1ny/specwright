<p align="center">
  <a href="https://github.com/sh1ny/specwright">
    <img src="docs/assets/banner.jpg" alt="Specwright: spec-driven development for AI coding agents" width="100%">
  </a>
</p>

<p align="center">
  <img alt="version" src="https://img.shields.io/badge/version-0.45.0-blue">
  <img alt="OpenSpec" src="https://img.shields.io/badge/OpenSpec-1.16.0-8A2BE2">
  <img alt="agents" src="https://img.shields.io/badge/agents-Claude%20Code%20%7C%20Codex%20%7C%20OMP%20%7C%20Antigravity-555">
  <a href="./LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green"></a>
</p>

A lightweight spec-driven development bundle for AI coding agents, built on [OpenSpec](https://github.com/Fission-AI/OpenSpec). It keeps OpenSpec's small artifact set and adds what OpenSpec leaves out — **architecture reasoning scaled to the change**, test discipline, a git and GitHub PR workflow, and project-level planning — as one custom schema plus a handful of auto-activating skills. No OpenSpec core changes.

## What it adds

- **Architecture reasoning, scaled to the change.** Every design starts with a six-trigger triage. No trigger → a few lines. Any trigger → state ownership, failure visibility, resource bounds, flow gaps and a mechanism ledger, then a fresh-context, ideally cross-model review that gates the tasks.
- **Pre-ship review.** Before the first PR or a local merge, Specwright selects an isolated reviewer CLI (Codex, Claude Code, OMP or opt-in Antigravity), or uses the current harness's native reviewer as a fallback. Fix blocking findings or waive them before shipping.
- **Test discipline.** Every requirement needs a failure scenario; every scenario maps to a named test that goes red → green during apply.
- **Durable decisions.** Immutable, supersedable ADRs, indexed in the project's architecture file.
- **Git workflow.** A branch per change, one commit per task (or per task group with `commit_granularity: group`), and a finish step that merges locally or goes through a GitHub PR.
- **PR tooling.** Ship a PR with a useful description, resolve review feedback, watch CI and reviews in the background — with a few `sw` commands instead of dozens of tool calls.
- **Cheap delegation.** The main agent plans and verifies; a cheaper implementer model does the tasks from a focused packet.
- **Project planning.** A big idea becomes a one-page strategy, an architecture baseline and a milestone roadmap; each milestone is a handful of OpenSpec changes.

## How it fits together

```mermaid
flowchart LR
    R["specwright-roadmap<br/>init · next · close"] -.-> P
    B["specwright-branch"] --> P[proposal] --> S[specs] --> D["design<br/>LIGHT | FULL"] --> V[review] --> T[tasks]
    T --> A["apply<br/>specwright-commit"] --> Q["pre-ship review<br/>specwright-review"] --> F["archive<br/>specwright-finish"]
    Q -. "finish: pr" .-> PR["specwright-pr<br/>ship · feedback · watch"]
    PR -.-> F
    F -.-> R
```

Each phase has one owning skill; the [workflow guide](docs/workflow.md) lists them and the rules they follow.

## Install

You need the OpenSpec CLI at the pinned version and an OpenSpec root for your project (`openspec init` for a repo-local one, or a registered store), `git`, `curl` and a SHA-256 tool. The PR skills also need `gh` 2.48 or later. The [install guide](docs/install.md) lists the prerequisites in full.

Copy the prompt from the [install guide](docs/install.md) and paste it into your coding agent. The same prompt installs and updates, and you can rerun it to repair an interrupted install. Start a new agent session afterwards: installed skills and agents load only in a session started after the install.

The prompt asks where to put the skills and agents: in the repository or at user level. A user-level install is shared by every project on the machine, and in Claude Code a user-level `specwright-*` skill overrides an in-repo skill of the same name. Once installed, keeping the skills consistent across branches, worktrees and a shared GitButler work tree is your job; Specwright does not check it. [Where the skills live](docs/install.md#where-the-skills-live) has the details.

## Quickstart

1. Start a change with `/opsx:propose <idea>` (in Antigravity, the syntax its OpenSpec setup prints, such as `/opsx-propose`). `specwright-branch` checks for a clean `main` and creates the change branch first.
2. Review the proposal, specs and design. A FULL-tier design gets a fresh-context review before tasks can be written.
3. Apply with `/opsx:apply`. Each task or task group is verified and committed, and a pre-ship review runs before the PR.
4. With `finish: pr`, `specwright-pr` opens the PR and offers watch; accept it, or run watch later, to follow reviews and CI.
5. Archive with `/opsx:archive`. `specwright-finish` merges locally or pushes the archive commit to the PR.

For a project too big for one change, give the idea to `specwright-roadmap` **init**, then use **next** and **close**. The [workflow guide](docs/workflow.md#first-steps-after-install) has the full first steps.

## Where to go next

- [Install and update](docs/install.md): prerequisites, the install prompt, where the skills live.
- [Workflow](docs/workflow.md): phases, design triage, review verdicts, branch and commit rules, PR modes, user-only tasks.
- [Settings](docs/settings.md): `openspec/specwright.yaml`, Jujutsu and GitButler, reviewers, agent merge, releases, the GitHub connection.
- [Reference](docs/reference.md): the schema, skills, reviewer routes, agents and `sw` commands.
- [Packs](docs/packs.md) and [Stores](docs/stores.md): optional skill bundles and planning kept in a separate repository.
- [Evals](docs/evals.md): the scripted evals and how to check that delegated agents load skills.
- [Uninstall](docs/uninstall.md): remove Specwright from a project.
- [Architecture decisions](docs/adr/).

## Contributing

Specwright is developed with Specwright. See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, the source vs. installed layout, conventions and releases.

## Credits

- Schema forked from OpenSpec's `spec-driven` ([MIT](schemas/specwright/LICENSE-OpenSpec)).
- Planning and PR workflow ideas from [Compound Engineering](https://github.com/EveryInc/compound-engineering-plugin).
- Review gate and test plan from the [anvil](https://github.com/jikkujoyce/openspec-schemas) schema; ADRs from [intent-driven](https://github.com/intent-driven-dev/openspec-schemas).
- Pre-ship reviewer brief and findings format from compound-engineering's [`ce-code-review`](https://github.com/EveryInc/compound-engineering-plugin) and oh-my-pi's [`reviewer.md`](https://github.com/can1357/oh-my-pi).
- Git workflow from [openspec-git-flow](https://github.com/sh1ny/openspec-git-flow), which Specwright replaces.
