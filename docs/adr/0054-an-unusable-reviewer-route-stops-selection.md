# 0054. An unusable reviewer route stops selection

- Status: accepted
- Date: 2026-12-19
- Amends: 0007 (the probe-failure clause of its "Routes in order" point only), 0042 (its interface number only)

## Context

Under ADR 0007, `sw review select` treats a route whose probe fails like a route that is not installed: it moves on, and with no route left it hands the review to the `specwright-reviewer` subagent. A configured reviewer that is installed but broken (a probe past its deadline, a version below the floor, a model it cannot find) therefore turned into a review by the builder's own harness without a word. That is the outcome cross-model review exists to avoid, and the skip reason gave no cause to act on: a model probe stopped at its deadline read `exited 127`.

## Decision

- **Absent and unusable routes differ.** Selection records each skipped route as absent (current runtime, not installed, not approved) or unusable (installed, but a probe failed, timed out, flooded its output, reported a version below the floor or a malformed answer, the configured model is not found, a probe line is too long to start, or the workspace configuration is unsafe). Only a length refusal of a probe line makes a route unusable; any other refusal keeps its own error and stops selection.
- **The subagent reviews only when every ordered route is absent.** When no route is left and at least one was unusable, `select` exits 1 with `error: reviewer_unavailable`, a message naming each unusable route and its reason, and the skipped list (C2). The workflow stops and tells the user. With `review.cross_model: false`, or every route absent, the subagent reviews as before.
- **A later ordered route may still review, with a warning.** When selection passes over an unusable route to a later route in `review.order`, the result carries a `warning` naming each route passed over and its reason, in order, ahead of any other selection warning. The skill shows it to the user and in its report; `run` never copies it into its receipt.
- **Interface 4.** `sw review select` exiting 1 where it returned `subagent` is an incompatible result change, so `sw version --json` reports interface 4 and every skill that runs `sw` requires it. A project whose binary reports interface 3, 2 or 1 stops with "update this project". The mechanism of 0042 is unchanged; only the number moves. The separate `sw update` interface stays 3.

**Rejected: keep falling back to the subagent and only warn.** A warning in a long agent transcript is easy to miss, and the review would still come from the builder's model family.

**Rejected: report the stop as exit 0 with `route: null`.** Every caller of `select` would have to learn a new null route, and an old skill would read it as an unknown route rather than stop.

**Reversal cost: medium.** The stop code, the warning field and interface 4 are a contract between `sw` and the skills.

## Consequences

- A project whose order lists a broken but installed CLI now stops where it used to get a subagent review. The message names the route, its reason and both fixes: repair the CLI, or remove it from `review.order`.
- Model probes, which may refresh a CLI's model catalog, get a 60-second deadline; the `--version` probe keeps 10 seconds.
- Older projects stop under the new skills until they update.
