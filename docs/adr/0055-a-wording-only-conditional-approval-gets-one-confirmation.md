# 0055. A wording-only conditional approval gets one confirmation before the owner checkpoint

- Status: accepted
- Date: 2026-12-20
- Adds to: 0044 (the round limit as an owner checkpoint)

## Context

ADR 0044 makes the FULL change-design round limit an owner checkpoint. An `APPROVE_WITH_CHANGES` result with `CHANGES_APPLIED: no` is unresolved, and only a reviewer run can set `CHANGES_APPLIED: yes`. That run counts as a round, so at the limit the owner had to choose before the confirmation could run. After a scoped pass the next run must be a full review, which may raise new wording points and stop again. Issue #383 reports three rounds, each with an owner decision, spent on a design the reviewer had already approved.

## Decision

- A design review returning `APPROVE_WITH_CHANGES` may carry one `CHANGES_KIND:` line, set by the reviewer: `wording` when every Required Change only rewords the artifacts and no Critical finding is open, `design` otherwise. Validation refuses a second line, another value, or the line with another verdict. A missing line counts as `design`, and Specwright never infers the kind from the finding sections.
- An unresolved result marked `wording` does not stop at the owner checkpoint unless the run that wrote it was itself a confirmation. `sw review design-step` reports `confirmation: true` while that run is due, except right after an owner choice, when the next run stays a full review.
- The confirmation counts as a round. The progress record stores `confirming: true` for it, and it inherits the scoped-pass handoff of the run it confirms. An unresolved confirmation stops at the checkpoint, even when the owner raises the limit only to its scope round.
- Edits beyond the Required Changes still void the verdict and need a full review. That full review still counts as the confirmation of the wording-only result before it.

Rejected:

- Not counting confirmation runs. A confirmation that keeps finding new wording points would run without a limit.
- Deriving the exception from `scope_round == limit` with no stored flag. A limit raised to equal the current round would reopen a failed confirmation, and a confirmation landing on the limit would get a second one.
- A fourth owner choice to allow a confirmation. Each wording fix would still cost an owner decision, which is the cost #383 reports.

## Consequences

A reviewer that writes `CHANGES_KIND: wording` lets the author close a wording-only result with one more reviewer run and no owner decision. Reviews without the line, every review written before this change included, keep the checkpoint of 0044. An older `sw` cannot read a progress record that holds `confirming`, and stops with `bad_design_progress`; the supported deployment is a project whose schema, skills and `sw` come from one version.
