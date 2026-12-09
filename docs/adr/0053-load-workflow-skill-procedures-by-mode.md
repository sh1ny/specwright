# 0053. Load workflow skill procedures by mode

- Status: accepted
- Date: 2026-12-09
- Adds to: 0001, 0006

## Context

A workflow skill can cover several operations. Loading its entire procedure set for a single operation makes short tasks such as roadmap status carry instructions they never use.

## Decision

Keep purpose, settings, front matter, version, interface pins and mode-independent hard rules in `SKILL.md`. Limit each Hard rules block to 4,096 UTF-8 bytes with LF line endings. Give each new mode a `Mode | Reference | When` routing row and a procedure under the skill's flat `references/` directory. Add rows for helpers and their read conditions. Measure the entry and every applicable helper once per mode activation; a named mode handoff starts another activation.

Resolve OpenSpec's planning root and Git worktree before writes. Load the shared `specwright-branch/references/planning-repo.md` only for a separate planning repository. Resolve routes relative to the installed entry within one skills target. The shared planning file is the only allowed cross-skill route target; another needs a new decision. Do not follow informal links for loading, look in another install or add a runtime loader or install target.

Keep the review brief and findings schema at their existing paths and unchanged in this split: the binary embeds them. The compact Fit messages copies in finish's archive steps (`archive`, `merge`) and PR feedback updates (`other`) mirror the commit skill. A change to flags, kinds, refusals or stops updates all copies together. Keep the roadmap change-selection rule in the reference shared by status and next, so status reports the action next would take.

## Consequences

The existing installer copies every routed file with its skill. The routing eval checks shipped links, coverage and byte limits, while the entry tests continue to check universal rules without reading references. New modes can add procedures without raising the cost of unrelated activations.
