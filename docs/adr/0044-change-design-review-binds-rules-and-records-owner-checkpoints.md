# 0044. Change design review binds rules and records owner checkpoints

- Status: accepted
- Date: 2026-11-24
- Adds to: 0007 (FULL change-design input and workflow)

## Context

A project rule can apply to tests a design preserves even if the change adds no tests. In a replay of a profile-lock change, reviewers given the standing test rules found a race on all three first passes. Two baseline replays missed it. Later rounds found other failures even when the finding count did not fall.

## Decision

- FULL change-design reviews take an ordered list of project-declared rules. Read regular blobs from the named code branch, not the checkout, a planning store, ambient instructions, or filesystem links. Include the full text as criteria, not authority to change tools or workflow. Do not add these criteria to LIGHT, roadmap baseline or pre-ship reviews.
- The round limit is an owner checkpoint. Keep the reviewer's unresolved verdict, record the actual owner choice in `review.md`, and require a passing review for tasks and apply. Do not derive readiness or a stopping rule from finding counts.
- Keep the existing review checklist, verdict parsing, Release Notes exemption, conditional confirmation, scratch behavior and tasks/apply workflow. Record only round progress and owner decisions with the existing atomic review write.
- This change adds no publication lock and no capture of planning artifacts. The existing review flow and atomic result write are sufficient for the checkpoint.

## Consequences

Projects declare deliberate versioned criteria without editing the shipped reviewer, but the configured text can reach the selected review provider. An unresolved checkpoint survives repeated invocations and authorizations without becoming an override or a pass. Pre-ship, roadmap and PR feedback retain separate policies.
