# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | `.github/workflows/release.yml:23-54` calls the shared workflow and runs the attachment script. |
| T2 State | Yes | `cli/tool/attach_release.py:72-110` separates partial uploads from sealed releases. `cli/lib/src/release/publish.dart:417-461` distinguishes an absent release, a create, and an existing release. |
| T3 Concurrency | Yes | `.github/workflows/sw-build.yml:19-40` and `.github/workflows/sw-build.yml:94-116` define separate matrix jobs. `cli/lib/src/release/publish.dart:441-461` handles interrupted creates and create conflicts. |
| T4 Boundaries | Yes | `.github/workflows/release.yml:24-29` passes the reusable workflow a ref; `cli/lib/src/release/git.dart:894-907` reads GitHub through `gh`; `cli/tool/attach_release.py:106-110` writes a public manifest. |
| T5 Volume | Yes | `cli/tool/attach_release.py:36-37` hashes whole files; `cli/tool/attach_release.py:95-105` reads back files whose size is not fixed. |
| T6 Risk | Yes | `.github/workflows/release.yml:35-54` runs external actions in the job that writes the public release. |

TIER: FULL

## Context

See `proposal.md`. Batch publish already holds the approved notes (`cli/lib/src/release/publish.dart:61-63`, `cli/lib/src/release/publish.dart:187-192`), but the first lookup, create conflict and interrupted-create read-back accept existence alone (`cli/lib/src/release/publish.dart:417-421`, `cli/lib/src/release/publish.dart:441-461`, `cli/lib/src/release/publish.dart:475-501`; `cli/lib/src/release/git.dart:894-907`). The sealed path checks the remote asset names without reading the manifest; the initial upload path hashes the remote bytes before writing the manifest (`cli/tool/attach_release.py:72-79`, `cli/tool/attach_release.py:93-110`). The installer rejects malformed, unknown and duplicate checksum lines (`cli/lib/src/update/sw_install.dart:469-492`). Release jobs check out the tag independently (`.github/workflows/release.yml:23-42`; `.github/workflows/sw-build.yml:46-48`, `.github/workflows/sw-build.yml:124-126`); the PR caller already supplies a commit SHA (`.github/workflows/cli.yml:21-27`).

**Threat model:** A trusted publisher can select, edit or restart the wrong release. Upstream actions and mismatched builds can affect what users download. Attacks that already require write access to the repository are out of scope. Leave the pre-ship diff guard alone. Record reviewer requests beyond these four findings as follow-ups.

**Branch gate:** Owner-approved workaround for #258. Before scaffolding, `sw vcs state` reported `feat/harden-release-publication`, `clean: true`, and HEAD `39830644f3974aa3b8d59f4d9fccef184e176be1`, equal to the fetched `origin/main`. Neither the local change list nor `origin/main` contained a matching change or archive.

## Decisions

### D1: Use upstream commit pins

- **Choice:** Pin every external action in the release and shared build workflows, with the existing upstream version in a trailing comment. Keep the same-repository reusable workflow call; [GitHub binds it to the caller's workflow commit](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_iduses).
- **Rejected:** Keep mutable version refs or pin only the upload job. A changed action in a read-only build can still change a shipped binary.
- **Reversal cost:** low
- **Important:** yes; determines what code contributes to shipped artifacts.
- **Chosen by:** user

### D2: Use one resolved source commit per release run

- **Choice:** Check out the requested tag in a read-only job and expose its peeled commit SHA. For a published event, require that commit to match the release event's commit (`GITHUB_SHA`); a new manual dispatch has no release-event commit. Use the resolved SHA in the build and verify checkouts and in their artifact names. Download only the artifacts named for that SHA and read `VERSION` from its checkout in the attachment job. Run the attachment helper from a separate checkout of `github.workflow_sha`, so a manual run cannot fall back to an older helper. Before invoking it, fetch the live tag and compare its peeled commit with the resolved SHA. A missing tag, failed lookup or changed commit stops attachment.
- **Rejected:** Resolve the tag separately and rely on version or sidecar checks, or give artifacts source-independent names. Two commits can have the same version and each build can have a valid checksum. Running the helper from the tag would bypass seal verification on older tags (`.github/workflows/release.yml:40-54`).
- **Retry rule:** Keep each SHA/target artifact immutable within the workflow run. An attachment-only retry reuses the already verified instances; a partial retry reuses artifacts from successful builds and verifies each artifact it needs before attachment. A full rerun builds and verifies again if it can create the names. An existing name for the same SHA makes a new upload fail rather than replace previously verified bytes; start a fresh manual dispatch if a full rebuild is needed. GitHub's pinned upload action documents [`overwrite: false`](https://github.com/actions/upload-artifact/blob/cf430e030ddbb5b0abf93d22962f4752f3646cd9/action.yml#L25-L31) as failure on a name collision.
- **Reversal cost:** low
- **Important:** yes; determines which source can be published.
- **Chosen by:** user

### D3: Validate the existing release on each batch recovery path

- **Choice:** For batch publication only, read and type-check `isDraft` (boolean) and `body` (string) from `gh release view --json`. Apply the non-draft and exact-body checks outside the read-failure handler on the initial lookup, create conflict, and cut-off create read-back. A failed or malformed read after a cut-off create leaves the outcome unknown; absence preserves the original cutoff; a draft or a body mismatch is a specific refusal.
- **Rejected:** Publish drafts or replace notes automatically. That would change the existing release instead of verifying what is already on GitHub.
- **Reversal cost:** low
- **Important:** yes; determines which batch recovery runs succeed.
- **Chosen by:** user

### D4: Verify a sealed release against the bytes users download

- **Choice:** Read back the published manifest and the required assets. Use the existing version rule for the notice. Check that every required asset appears exactly once, no other name appears, and every listed digest matches the published bytes. On failure, report the bad seal without uploading anything.
- **Rejected:** Trust the remote name list, or require hashes from a new build. The name list misses a bad manifest. The existing sealed-rerun scenario permits a no-write success (`openspec/specs/native-cli/spec.md:275-277`); judging that success independently of rebuild bytes is part of this change.
- **Reversal cost:** low
- **Important:** yes; determines when attachment can report an existing release complete.
- **Chosen by:** user

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Four findings | Broader security work | low | yes | user |
| D1 | Actions | Upstream commit pins | Mutable refs or partial pinning | low | yes | user |
| D2 | Source | One SHA for source and artifact selection; helper from workflow SHA | Independent tag checkouts or tag's helper | low | yes | user |
| D3 | Batch resume | Verify publication and exact body | Automatically repair existing release | low | yes | user |
| D4 | Existing seal | Verify against published bytes | Trust names or compare against a rebuild | low | yes | user |

## Assumptions

None.

## Carried constraints

- **C1:** External actions that can affect distribution use verified upstream commit pins. Kind: invariant. Destination: spec: specs/native-cli/spec.md → Requirement: Release workflow actions are pinned to commits.
- **C2:** Build, verification and attachment inputs use the same resolved source commit. Attachment consumes exactly the immutable instances verified for that run, including on retry. Published events must match their event commit; attachment rechecks the tag and runs the helper at the workflow revision. Kind: invariant. Destination: spec: specs/native-cli/spec.md → Requirement: Each published release carries checked binaries.
- **C3:** A sealed release remains read-only. Judge its manifest against the published bytes, never a rebuild. Kind: invariant. Destination: spec: specs/native-cli/spec.md → Requirement: SHA256SUMS is uploaded last and seals the release.
- **C4:** No batch recovery path can accept or automatically publish a draft, or accept or overwrite a mismatched body. Kind: invariant. Destination: spec: specs/releases/spec.md → Requirement: Batch publish verifies an existing GitHub release.

## Diagrams (FULL)

T1 — release workflow jobs:

```mermaid
flowchart LR
  Resolve[Resolve tag] -->|commit SHA| Matrix[Build and verify matrix]
  Resolve -->|SHA for VERSION and artifact selection| Attach[Attachment job]
  Matrix -->|artifacts named by SHA and target| Attach
  Revision[Workflow revision] -->|attachment helper| Attach
  Attach -->|recheck tag; then read or upload assets| GitHub[GitHub release]
```

T2 — asset states:

```mermaid
stateDiagram-v2
  Unsealed --> Unsealed: failed upload or read-back
  Unsealed --> Sealed: upload SHA256SUMS after asset read-back
  Sealed --> Sealed: verify manifest and hashes; never write
```

T3 — create conflict or cutoff:

```mermaid
sequenceDiagram
  participant P as Batch publish
  participant G as GitHub
  P->>G: Look up release
  G-->>P: Absent
  P->>G: Create from approved notes
  G--xP: Conflict or interrupted reply
  P->>G: Read back once
  G-->>P: Draft flag and body, or absent/error
  Note over P: Accept only published with the approved body
```

T4 — evidence used on sealed re-run:

```mermaid
flowchart LR
  Release[GitHub release] -->|manifest bytes| Compare[Compare names and hashes]
  Release -->|required asset bytes| Hash[SHA-256]
  Hash --> Compare
  Compare -->|exact match| Complete[Already complete]
  Compare -->|otherwise| Stop[Fail without writes]
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authority |
|---|---|---|---|---|
| Resolved commit SHA | Resolve job | One resolution attempt | Attachment-only retry retains it; full rerun resolves again subject to the event commit | Resolve job's output |
| Binaries and sidecars | One build job per target | Artifact retention | Failed jobs retry against the retained immutable name; a full rerun that collides stops. New dispatch can rebuild and verify without reusing old names in that run | Verified artifact instances for the resolved SHA and targets |
| Attachment helper | Commit that defines the workflow | Workflow run and reruns | Unchanged by the selected release tag | `github.workflow_sha` |
| Approved notes | Reviewed batch version commit | Lifetime of the release | Working-tree edits do not change them | Notes at the release commit |
| Release page | Publisher | Lifetime of the release | Read back after interruption; only the owner can reconcile a mismatch | GitHub release metadata |
| Release assets and seal | Attachment job for the tag | Lifetime of the release | Retry before seal; read-only after seal | GitHub asset bytes |

## Failure & Visibility (FULL)

| Module | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Resolve and recheck | Missing tag, changed commit or Git error | Inspect the tag; start a new run only once correct | Yes; failure before upload | Workflow log |
| Build or verify | Build results or checks fail | Fix the cause and rebuild | Yes; no upload after failed checks | Matrix job log |
| Batch publish | Draft, wrong body, or create interrupted | Report cause; owner reconciles the release, or rerun after unknown state | Yes; no edits to an existing release | Publisher |
| Attachment | Download fails (including timeout or scratch-space error), seal is bad, or digest differs | Name the asset on a download error; a bad seal needs the owner | Yes; no writes after seal | Workflow log |

## Resource Bounds (FULL)

| Work | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Build and verify | Five targets per job type and one resolved commit | A failed target blocks attachment | Existing workflow job timeouts | Work per release stays fixed |
| Batch release lookup | Existing bounded `gh` call (`cli/lib/src/release/git.dart:645-671`); committed notes limited to 1 MiB (`cli/lib/src/release/batch_notes.dart:79-82`) | Read failure stops; unverifiable cut-off create stays unknown | Existing release network deadline | Large responses fail at the existing bound |
| Sealed asset verification | Five binaries, the notice when required, and one manifest. Read at most the longest valid manifest plus one byte into the parser, after the download. Hash and remove each downloaded binary before fetching the next | Parsing rejects excess bytes; the transfer can still fill scratch. Aside from the build files and manifest, temporary disk use peaks at the largest binary read back | Existing attachment job timeout and per-call `TIMEOUT` (`cli/tool/attach_release.py:26-29`, `cli/tool/attach_release.py:47-54`) | Transfer and scratch disk grow with binary size; hashing memory stays fixed |

## Flow & State Gaps (FULL)

- Build and verify jobs can start at different times without resolving the tag again. Retrying only attachment retains the earlier SHA; a tag move is refused. A full manual rerun can resolve a corrected tag, but prior artifacts for another SHA do not match its download requests. A published-event rerun still requires the event's original commit. The live tag check and GitHub upload are not one transaction; do not try to lock out a repository writer.
- Creation can lose a race or return no reply. A single read-back applies the same evidence check as a normal resume. A draft or mismatched body is not a network failure.
- An interruption before the seal leaves replaceable assets. An interruption after the seal leaves assets a rerun can verify without using a rebuild's hashes. No release asset is changed after the seal.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| SHA pins | Yes | Mutable versions can change code in build or upload | — |
| Commit output, SHA-scoped artifacts, and live tag check | Yes | Same version and valid digests do not identify the commit; a retry can retain artifacts | — |
| Existing release evidence | Yes | An incorrect existing release currently counts as success | — |
| Seal verification | Yes | The current name check accepts a bad manifest | — |
| Helper from workflow revision | Yes | A manual run for an older tag must not execute that tag's weaker seal check | — |
| Tag lock, provenance service, automatic repair | No | They change the threat model or release history and are not needed for the four findings | Separate owner-approved scope |

## Risks / Trade-offs

- Update action pins when upgrading their versions; pinned majors no longer advance on their own.
- A sealed rerun downloads the artifacts for verification. It never compares them with a fresh build.

## ADRs

- **In force, constraining this change:** 0010 (immutable release tags), 0032 (third-party notice and seal), 0047 (approved batch notes).
- **To record during apply:** None.

## Verification

Use the release eval to assert this order: first look up; skip creation if a release already exists; otherwise attempt at most one create and read back only on conflict or cutoff. A matching published body succeeds. A draft or different body produces its specific refusal. After cut-off create, absence preserves the cutoff and malformed or unreadable evidence leaves the outcome unknown. Assert no edit on any path. Extend the attachment eval with valid sealed bytes that differ from the rebuild, both notice formats, wrong digest, missing/duplicate/extra/malformed/overlong manifest, and failed downloads; assert zero uploads on every sealed path. Inject cutoffs only after recording the relevant operation, assert outcome and order, and use wall time only as a generous hang guard. Extend workflow evals for unpinned actions, a publication event whose tag differs, a changed or missing tag at upload, SHA-scoped retries, a same-SHA retry with retained verified bytes and a different rebuild that cannot replace them, and an old tag with a bad seal rejected by the workflow's helper. CI checks the five target builds.

Upstream pin evidence: `git ls-remote` returned the following tag targets from the action repositories. GitHub's Git commit endpoint confirmed each is a commit in its own repository.

| Action | Tag | Commit |
|---|---|---|
| `actions/checkout` | `v7` | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `actions/setup-python` | `v7` | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
| `actions/download-artifact` | `v8` | `9000827ccba6bdab643e8b6fd33ac0654aef8333` |
| `actions/setup-node` | `v7` | `949feb2413d6458794dcd2491c4babbbce0c15c1` |
| `actions/upload-artifact` | `v7` | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
| `jdx/mise-action` | `v5.2.6` | `f5be966e4a917d54244728e6a5fdcd1d93a35e6c` |

## Follow-ups

- If distribution binaries grow materially, measure build-side memory during sidecar hashing. The current build reads each whole binary into memory for its sidecar (`.github/workflows/sw-build.yml:67-73`). This change verifies existing seals; it does not change packaging.
