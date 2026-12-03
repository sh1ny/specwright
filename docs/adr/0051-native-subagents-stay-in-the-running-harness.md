# 0051. Native subagents stay in the running harness

- Status: accepted
- Date: 2026-12-03
- Amends: 0007 (subagent review fallback only)

## Context

Apply could find a `specwright-implementer` definition for a different harness and send the task to an external worker. That can use another subscription and skip the runtime-specific model and instructions in the agent definition.

## Decision

Apply delegates only to a named Specwright subagent offered by the running harness's native delegation tool. A definition on disk, a generic worker, another CLI or an external worker is not a substitute. When the full implementer is unavailable before dispatch, apply reports that and works inline. The orchestrator still verifies each group and owns task ticks and commits.

When `sw review select` returns `subagent`, use only a fresh native `specwright-reviewer` offered by the running harness. If it is unavailable, stop without recording a review. Configured reviewer CLI routes stay separate: they are explicit cross-model review routes, not delegation fallbacks.

## Consequences

Projects can install their harness's agents or run apply inline. A task packet does not silently cross subscription or harness boundaries. A configuration that cannot spawn a native reviewer needs an available reviewer CLI for review.

Rejected: treat a file on disk plus an external worker tool as enough to delegate. A file does not enforce the settings of the harness that loads it. Reversal cost: medium; an external worker policy would need its own allowance and lifecycle contract.
