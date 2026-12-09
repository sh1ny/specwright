# Review

## Metadata

- **Round:** 1 confirmation
- **Reviewer:** Claude
- **Change:** harden-unreal-verification
- **Scope:** Checks that each of the nine existing Required Changes now appears in the amended `design.md` and `specs/domain-packs/spec.md`. This is not a new design review.

## Findings

All nine edits are in place. The wording sometimes differs from the request, but the meaning is the same in each case.

1. **Engine supplied by the checkout (spec).** Confirmed at `specs/domain-packs/spec.md:4`.
   - The requirement says an engine is not independently installed if it is located in the checkout, supplied by it, or reached through a redirect from it. This includes an in-tree engine used for an empty association.
   - The first sentence requires operator approval for any engine that is not independently installed.
   - The requirement says the checkout's registration, layout and version metadata only describe the association. They do not show where the engine came from.
2. **Isolated runner wording (spec).** Confirmed at `spec.md:19` and `spec.md:30`. Both places now say the runner has no access to the user's files, credentials or sessions.
3. **Scenario for a configured engine tool.** Confirmed at `spec.md:33-35`. Having an engine MCP server or editor automation tool configured does not give permission to run the checkout. Without permission, the skill inspects the code statically and reports the check as not run.
4. **Scenario for an engine supplied by the checkout.** Confirmed at `spec.md:14-16`. The engine prerequisite stays unmet until the operator approves that installation. Because the requirement allows execution only once that prerequisite is met, nothing runs before approval.
5. **Runtime routes and one gate (design Context).** Confirmed at `design.md:18`.
   - All five requested `SKILL.md` citations are listed (lines 19, 23-55, 57-67, 75-80 and 86).
   - The gates are stated once, before "Run the smallest check that proves the change".
   - They apply to every route that builds, loads or runs the checkout, including the replication, save, input and audio checks.
6. **Failure & Visibility rows.** Confirmed at `design.md:79-80`.
   - When the operator declines, no runtime work starts. Static inspection continues, the affected checks are reported as not run, and a retry waits for a new operator instruction.
   - When the isolated runner is unavailable or fails, that run stops and the result is reported. There is no fallback to local execution without explicit permission, and a retry waits until the runner is confirmed again.
7. **Carried constraints.** Confirmed at `design.md:52-54`. The constraint is now split so that each item has a single destination, and each destination is a requirement in this change's spec:
   - Keeping association resolution and stopping when it is unconfirmed goes to the trusted associated engine requirement.
   - "A missing or incomplete result is not a pass" goes to the authorized run requirement, and `spec.md:19` states it.
8. **Verification in Risks / Trade-offs.** Confirmed at `design.md:99`. It lists `sw update pack-check` (including `relaxes_gate`) and the three named checks in `evals/packs/test_shipped_packs.py`. It adds no assertion on the wording of the skill or guide.
9. **Update to `docs/packs.md`.** Confirmed at `design.md:18`. The `unreal` row at `docs/packs.md:19` will be updated to summarize the gates and the fallback to static inspection.

**Optional cleanup (does not block approval):** `design.md:32` (D2) still says "without user credentials or access to the user's files, credentials or sessions". The first part repeats the second. Shortening it to "without access to the user's files, credentials or sessions" would match the spec.

## Verdict

VERDICT: APPROVE_WITH_CHANGES

## Required Changes

1. `spec.md`: The requirement now says an engine supplied by the checkout is not independently installed and needs operator approval. Checkout metadata only describes the association.
2. `spec.md`: The isolated runner wording now says the runner has no access to the user's files, credentials or sessions, both in the requirement and in its scenario.
3. `spec.md`: A scenario now says a configured engine MCP server or editor automation tool is not permission to load or run the checkout.
4. `spec.md`: A scenario now says an in-tree engine, or any engine the checkout supplies, needs operator approval before anything runs.
5. `design.md` Context: It now cites every runtime route and states the gate once, before the "Run the smallest check that proves the change" section.
6. `design.md` Failure & Visibility: It now has rows for when the operator declines and for when the isolated runner is unavailable or fails.
7. `design.md` Carried constraints: The constraints on association resolution and on "not a pass" each have a single destination in the spec.
8. `design.md` Risks / Trade-offs: It now names `sw update pack-check` and the three existing Unreal pack checks, and adds no assertion on wording.
9. `design.md` Context: It now plans the update to the `unreal` row in `docs/packs.md:19`.

CHANGES_APPLIED: yes

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Miwic2NvcGVfcm91bmQiOjIsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkNsYXJpZmllZCBwcmVyZXF1aXNpdGVzIGFuZCBjb3ZlcmVkIHJvdXRlczsgYWRkZWQgcmVmdXNhbCBhbmQgcnVubmVyIHNjZW5hcmlvczsgcmVjb3JkZWQgY29uc3RyYWludHMgYW5kIHNjb3BlZCBjaGVja3MuIn1dfQ== -->

## Review progress

- Validated round: 2 (scope round 2)
- Repairs before round 2: "Clarified prerequisites and covered routes; added refusal and runner scenarios; recorded constraints and scoped checks."
