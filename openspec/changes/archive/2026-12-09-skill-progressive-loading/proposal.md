# Progressive loading for workflow skills

## Why

Agents load procedures for modes they are not using, even for brief operations like roadmap status. This is M10 change 2: it advances the routing and activation-size exit criteria before later milestones add planning modes.

## What Changes

- Keep purpose, hard rules, settings and routing in the entry files for PR, roadmap, finish, review, branch and release. Move each mode's procedure to its own reference.
- Share the planning-repo instructions across the five skills that use them. Ordinary repo-local runs resolve planning without loading the shared store instructions.
- Keep per-task commit steps inline. Route group mode and reconcile separately.
- Check the shipped routes and byte budgets. Preserve the existing eval assertions: mode assertions follow the relevant routes, while entry assertions still inspect only `SKILL.md`.

## Capabilities

### New Capabilities

- `skill-loading`: workflow skills load the references their selected mode and planning layout need, without hiding rules that apply across modes.

### Modified Capabilities

None. Workflow commands, settings and gates retain their behavior.

## Impact

The seven skill directories, their eval readers and the skill reference guide change. Front matter, versions and the PR interface pin stay in their entries. There is no installer or CLI interface change.

## Branch gate

The standard check refused creation because this checkout was already on `feat/skill-progressive-loading`. Before creating any artifact, the manual gate confirmed that `sw vcs state` reported a clean Git worktree, `sw vcs change-branch` selected that exact existing branch, HEAD matched both `main` and `origin/main`, and OpenSpec resolved this worktree with no active or archived change of the same name. The pre-created branch was reused as instructed.

## Decision Making

DECISION_MAKING: important

Source: setting

### S1. Split all six skills together and keep per-task commit inline

- Choice: One M10 change for all six entries, commit's opt-in paths, shared planning instructions and the eval changes that verify them.
- Rejected: Split the work over several PRs or expand the change to workflow redesign. A partial rollout would leave the routing criteria incomplete; new planning behavior belongs to later milestones.
- Reversal cost: medium.
- Important: yes — changes how agents load the shipped workflow.
- Chosen by: user.

## Release Notes

Workflow skills now load the procedure for the mode in use. Repo-local runs skip the shared planning-store instructions, and ordinary per-task commits keep their steps in the skill entry.

### Changed

- Split branch, finish, PR, release, review and roadmap procedures by mode. Load group commits, reconciliation and separate planning-repo guidance only when needed.
