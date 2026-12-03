All three Required Changes from round 1 were applied to the spec, and the design now covers the materialized-tip check as well. I didn't write any files. One correction to my own round-1 review: Suggestion 2 gave the wrong error code. The project reader stops with `bad_route_setting` (`cli/lib/src/review/routes.dart:453-454`), not `bad_settings`, and the updated spec correctly uses `bad_route_setting`. I've noted this under that suggestion below and left the original text in place.

```markdown
# Review

## Metadata

- **Round:** 1
- **Prior round:** none
- **Reviewer:** fresh-context subagent (Claude Agent SDK, claude-opus-5-5)
- **Reviewed:**
  - Change files: `openspec/changes/gate-agy-route-selection/{proposal.md,design.md,specs/review-routes/spec.md}` and the FULL checklist in `schemas/specwright/schema.yaml`.
  - ADRs: 0007, 0035, 0048 and 0049.
  - Source:
    - `cli/lib/src/review/run.dart`: lines 35–399, 540–733, 1808–1937, 2355–2379, 2455–2660 and 2671–2693
    - `cli/lib/src/review/operator_config.dart`: the whole file
    - `cli/lib/src/review/routes.dart`: lines 30–79, 227–278 and 453–454
    - `cli/lib/src/review/settings.dart`: lines 1–60
    - `cli/lib/src/settings/rules.dart`: lines 720–749
    - `cli/lib/src/process/resolve.dart`: the whole file
- **Confirmation pass:** re-read the updated `specs/review-routes/spec.md` and `design.md` to check that the Required Changes were applied. This is not a second design round.

## Findings

Claims check: each range cited in design.md supports its claim. The design says direct `run` forwards one looked-up path to both the probe and the reviewer. That holds: `run.dart:582,662,710` → `runReviewer` puts `executable` at argv[0] (`run.dart:1819-1837`), and `_runNative` re-resolves an absolute name only as an `isFile` check, not a `PATH` walk (`run.dart:2365`, `resolve.dart:62-65`).

Pinning holds within each command. `select` passes the path from `--version` (`probe.executable`, `run.dart:2519`) on to `agy models` (`run.dart:380-383`). So when the probe is given the pinned path, every `agy` launch in that command uses it.

### Critical (blocking)

None.

### Moderate

1. **The spec gives two different outcomes when the host is Antigravity and the operator hasn't approved `agy`.**
   - The new scenario "The project orders agy without operator approval" says selection skips `agy` "with a reason naming `review.routes.agy.executable`".
   - The modified scenario "No reviewer CLI is available to Antigravity" (`select --runtime agy`, `agy` in `review.order`, no operator setting needed) says the reason is `current runtime`.
   - Both WHEN clauses match `sw review select --runtime agy` when there is no operator file. Today the code checks for the current runtime first (`run.dart:341-344`), but the spec doesn't say which check wins.
   - The spec also doesn't say when an invalid `review.routes.agy.executable` stops a command:
     - The added scenario says only "selecting or directly running `agy`" stops.
     - The modified "Invalid or untrusted registration" scenario says `select` and `run` stop whenever the operator file has a relative executable, and the existing operator reader validates every registered path when it loads (`operator_config.dart:184,188-205`).
     - So with a bad `agy` path, `run --route codex` or `select --runtime agy` might stop or might go ahead, depending on which requirement the implementer follows.
   - Consequence: tests and implementation can each follow a different requirement and both claim to meet the spec.
   - **Confirmed resolved (Required Changes 1 and 2).** The requirement now says the `current runtime` skip comes before the approval check. It also says an invalid `review.routes.agy.executable` stops `select` and `run` with `bad_settings` whenever the operator file is read, whatever route is requested or selected. The unapproved-`agy` scenario now applies only when `--runtime` is not `agy`. That makes the current-runtime skip and the invalid-operator-setting stop separate outcomes, and it agrees with "Invalid or untrusted registration".

2. **No scenario tests the PATH decoy or that one resolved path is used from the first probe to the launch.**
   - "Approved agy runs without PATH lookup" sets up the case where "`PATH` does not provide `agy`". An implementation that still looked up `PATH` first, or fell back to it, would pass that scenario.
   - The actual threat is the opposite case: the checkout puts an `agy` on `PATH` (for example through a relative `PATH` entry, `resolve.dart:69-87`) while the operator's executable exists elsewhere.
   - "Within one invocation, version and model probes and the review SHALL use the same validated, resolved path" has no scenario at all, even though C2 and the D1 rejection depend on it.
   - Consequence: the security property this change exists for has no scenario that would fail if it broke.
   - **Confirmed resolved (Required Change 3).** In the replacement scenario, the operator's executable is reached through a link, and `PATH` (including a relative entry) provides a different `agy`. The scenario requires all of these to start the link's resolved target: selection's version probe, selection's `agy models` probe, a direct run's version probe, and the review launch. It also requires that the `agy` found on `PATH` never starts.

### Suggestions

1. **Re-check after the pre-ship tip.** Flow & State Gaps says "include a materialized tip in the roots before validating" and also "do not resolve the operator's link again within that command". The existing pre-ship path does resolve again: it validates at operator read (`run.dart:249-258`) and then calls `local.checkPaths(trustedPaths)` once the tip exists (`run.dart:635-638`), which resolves the named path again (`operator_config.dart:65`). Suggest stating that the post-tip check tests the named path by name and the already pinned resolved path, without calling `resolveSymbolicLinksSync` again. That keeps the checked path and the launched path the same.
   - **Adopted.** Flow & State Gaps now says: "If `run` materializes a tip, check both the normalized named path and the pinned target against the extended roots without following the operator's link again." The materialized tip is therefore checked against the pinned path, and the operator's link is not resolved again. During apply, the existing `local.checkPaths` call after the tip (`run.dart:635-638`) needs a variant that takes the pinned target instead of resolving the link again (`operator_config.dart:65`).
2. **Make the "Project settings cannot approve agy" result assertable.** The THEN says only "refuse". Today the project reader already stops with `bad_settings` and the message `review.routes.agy.executable is not accepted; accepted keys: args` (`routes.dart:266-270`). Suggest writing "stop with `bad_settings` naming `review.routes.agy.executable`" so a test can assert the exact result.
   - **Adopted, with a corrected error code.** The code given in this suggestion was wrong. The project reader stops through `_badRouteSetting`, which throws `ReviewStop('bad_route_setting', ...)` (`routes.dart:266-270,453-454`). `bad_settings` is the code for invalid operator YAML. The updated scenario correctly says "`select` and `run` stop with `bad_route_setting`, naming `review.routes.agy.executable`". This keeps the project-file refusal separate from the operator-file stop.

## Verdict

VERDICT: APPROVE_WITH_CHANGES

## Required Changes

1. **[Applied]** In `specs/review-routes/spec.md`, in the ADDED requirement "Operators approve the Antigravity reviewer executable", add this sentence after the first sentence:
   > "When `agy` equals `--runtime`, selection SHALL skip it with reason `current runtime` before checking approval. An invalid `review.routes.agy.executable` SHALL stop `select` and `run` with `bad_settings` whenever the operator file is read, regardless of the requested or selected route."
   - Confirmed: these sentences appear word for word, right after the first sentence of the requirement.
2. **[Applied]** In the same requirement, make these scenario edits:
   - In "The project orders agy without operator approval", change the WHEN to:
     > "a project orders `agy`, `--runtime` is not `agy`, and the operator has not set `review.routes.agy.executable`"
   - In "The approved path is invalid or inside a reviewed workspace", change the THEN to:
     > "`select` and `run` stop with `bad_settings`, naming `review.routes.agy.executable`, before any `agy` process starts"
   - Confirmed: the WHEN matches word for word. The THEN reads "`select` and `run` stop with `bad_settings`, naming `review.routes.agy.executable` before any `agy` process starts". It only lacks the trailing comma and means the same thing.
3. **[Applied]** In the same requirement, replace the scenario "Approved agy runs without PATH lookup" with:
   > #### Scenario: Approved agy runs without PATH lookup
   > - **WHEN** the operator sets an existing trusted executable outside the reviewed workspaces, reached through a link, and `PATH` (including a relative entry) provides a different `agy`
   > - **THEN** selection's version and `agy models` probes, and a direct run's version probe and review launch, all start the link's resolved target, and the `agy` found on `PATH` never starts
   - Confirmed: the old scenario was replaced word for word.

CHANGES_APPLIED: yes

## Rebuttals

None.
```

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Miwic2NvcGVfcm91bmQiOjIsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkNsYXJpZmllZCBjdXJyZW50LXJ1bnRpbWUgcHJlY2VkZW5jZSBhbmQgZWFnZXIgaW52YWxpZC1zZXR0aW5nIHJlZnVzYWw7IHNwZWNpZmllZCBhIGNvbXBldGluZyBQQVRIIGV4ZWN1dGFibGUgYW5kIHVzZSBvZiB0aGUgcGlubmVkIHRhcmdldC4ifV19 -->

## Review progress

- Validated round: 2 (scope round 2)
- Repairs before round 2: "Clarified current-runtime precedence and eager invalid-setting refusal; specified a competing PATH executable and use of the pinned target."
