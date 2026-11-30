# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The resolver and its existing build call are the only jobs involved (`.github/workflows/release.yml:24-53`); no new module. |
| T2 State | No | The resolver already exports the source SHA as a job output (`.github/workflows/release.yml:27-28`, `.github/workflows/release.yml:39-45`); no persistent state changes. |
| T3 Concurrency | No | The build already depends on the resolver (`.github/workflows/release.yml:47-53`); no new scheduling or retry behavior. |
| T4 Boundaries | Yes | Dispatch currently declares only `tag` (`.github/workflows/release.yml:9-14`). |
| T5 Volume | No | The change checks one expected commit per dispatch. |
| T6 Risk | Yes | The resolver's output determines what the release build checks out (`.github/workflows/release.yml:47-53`). |

TIER: FULL

## Context

The resolver checks out the selected tag and peels it to a commit. On a publication event it checks against `GITHUB_SHA`; manual dispatch has no comparable check (`.github/workflows/release.yml:29-45`). The build depends on the resolver and uses its SHA. Attachment checks the live tag again before upload (`.github/workflows/release.yml:47-53`, `.github/workflows/release.yml:87-97`).

**Threat model:** A trusted publisher may choose the wrong tag or start a run after the tag points to an unintended commit. Shipping binaries from that source is a supply-chain risk for users who download them. Attacks that already require repository write access are out of scope. The change concerns only the manual-dispatch commit check. Release-notes text conversion is tracked in #286.

**Branch gate:** Owner-approved manual check (#258): `feat/require-dispatch-commit` was clean at fetched `origin/main`, `c8e859cdbb351d42c30015e246286452831a691f`, with no active or archived change of the same name.

## Decisions

### D1: Validate the publisher's expected commit in the resolver

- **Choice:** Add a required string `expected_commit` to `workflow_dispatch`. Pass it via an environment variable, not as shell source. In the existing resolver, accept exactly 40 hexadecimal digits and compare case-insensitively with the checked-out tag's peeled commit. Reject invalid or mismatched values before writing `sha` to `GITHUB_OUTPUT`. Keep the publication-event check intact.
- **Rejected:** On dispatch, compare against the dispatch branch's `GITHUB_SHA`. The branch and the requested tag can point to different commits, as the existing eval demonstrates (`evals/cli/test_workflows.py:206-220`). Checking only at attachment would still build the wrong source.
- **Reversal cost:** low
- **Important:** yes; changes what the publisher supplies and when a manual build can start.
- **Chosen by:** user

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Manual release source only | Trust the tag alone | low | yes | user |
| D1 | Source check | Full SHA verified before build | Dispatch branch SHA or a late check | low | yes | user |

## Assumptions

None. GitHub documents [dispatch inputs](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#providing-inputs) and [job dependencies](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idneeds).

## Carried constraints

- **C1:** A manual run cannot build unless the resolved tag matches the full SHA supplied by the publisher. Kind: invariant. Destination: spec: specs/native-cli/spec.md → Requirement: Manual release dispatch verifies the expected commit.

## Diagrams (FULL)

```mermaid
flowchart LR
  Dispatch[Manual tag and expected commit] --> Resolve[Existing tag resolver]
  Resolve -->|valid SHA matches tag| Build[Shared build workflow]
  Resolve -->|missing, malformed or different| Stop[Fail before build]
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authority |
|---|---|---|---|---|
| Expected commit | Publisher | One workflow run | New dispatch supplies its own value | Dispatch input, chosen from approved release evidence |
| Resolved SHA | Existing resolver | One workflow run | Failed check exports nothing | Peeled tag commit |

## Failure & Visibility (FULL)

| Module | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Manual dispatch | Expected SHA omitted | Supply the approved commit | Yes; GitHub rejects the request | Publisher sees the dispatch validation error |
| Resolver | Empty, malformed or different expected SHA | Inspect the expected commit and tag before retrying | Yes; no build or upload starts | Publisher sees the resolver log |

## Resource Bounds (FULL)

| Work | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Commit input | One string; accepts exactly 40 hex digits | Reject other input; no new network call | Existing resolver timeout (`.github/workflows/release.yml:24-26`) | No data or work accumulates across runs |

## Flow & State Gaps (FULL)

The check runs before the existing output. A moved or missing tag at attachment is still handled by the existing recheck (`.github/workflows/release.yml:87-97`). Manual runs supply the approved release SHA independently rather than inferring it from the live tag. A full rerun that resolves a different commit than the expected SHA fails before build.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Required SHA input and resolver comparison | Yes | The existing manual path can build an unintended commit already named by the tag | — |
| New lookup, release state or retry behavior | No | The resolver already holds the tag commit and owns the build gate | A separate release finding |

## Risks / Trade-offs

Manual automation must add the new argument. Contributor instructions point to `release_commit` from the publish result (`cli/lib/src/release/publish.dart:187-201`), not a fresh lookup of the tag.

## ADRs

- **In force, constraining this change:** 0010 (published tags are not moved), 0047 (batch release commit).
- **To record during apply:** None.

## Verification

Extend `evals/cli/test_workflows.py` to check the required string input, its mapping to the resolver, and the build's dependency on successful resolution and consumption of its SHA. Run the resolver against an annotated tag in a scratch repo. A different full SHA, a short matching prefix, an explicit empty input, a non-hex value and an overlength hex value must exit nonzero without exporting a build SHA. For a valid mismatch, stderr must name the tag, actual commit and expected commit. A matching SHA in either case must write exactly `sha=<peeled commit>` to `GITHUB_OUTPUT` even when the dispatch branch differs. Keep the published-event cases. No live dispatch or timing-based assertions.
