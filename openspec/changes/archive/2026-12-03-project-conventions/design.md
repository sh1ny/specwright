# Project conventions design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | Branch selection, update and release currently read separate branch-prefix tables (`skills/specwright-branch/SKILL.md:23-25`, `cli/lib/src/update/repo.dart:6-13`, `cli/lib/src/release/changes.dart:265-279`). |
| T2 State | Yes | The archive-only gate reads a persisted commit subject before it checks paths (`cli/lib/src/review/run.dart:1669-1678`). Add durable evidence for custom subjects and branches. |
| T3 Concurrency | No | The change adds no concurrent writer, timer or retry. |
| T4 Boundaries | Yes | Settings and Git evidence are shared formats (`openspec/architecture.md:145-151`). |
| T5 Volume | Yes | Release notes already scan candidate PRs and their merge reachability (`cli/lib/src/release/changes.dart:471-505`). The new branch evidence must not add per-PR network calls. |
| T6 Risk | Yes | The archive-only gate may carry a pass to an unreviewed head (`cli/lib/src/review/run.dart:1591-1602`). It must keep its range and path checks. |

TIER: FULL

## Context

- The branch skill classifies the first token. Release recognizes an exact branch from its copy of the map, while update permits any built-in prefix when the final segment matches a change directory (`skills/specwright-branch/SKILL.md:23-25`, `cli/lib/src/release/changes.dart:495-498`, `cli/lib/src/update/repo.dart:135-145`, `cli/lib/src/update/inflight.dart:91-99`).
- Task coverage already reads native Git trailers and legacy headers in one log scan. It uses the legacy subject's group to check trailers (`cli/lib/src/commit/task_cover.dart:237-283`). `fit-subject` requires the legacy prefix and rewrites only the first line at a word boundary (`cli/lib/src/commit/fit_subject.dart:40-80`, `92-105`).
- Finish and roadmap distinguish completed local merges by their subject, including when a still-present branch is not on main (`skills/specwright-finish/SKILL.md:38-41`, `skills/specwright-roadmap/SKILL.md:27-28`). The archive-only check has a separate single-commit, one-parent test and an allowed-path check (`cli/lib/src/review/run.dart:1647-1668`, `1722-1738`).
- Release ordering uses a numeric triple for bumps and tagged history. The primary file's capture gives the raw version; release version and installed binary version are independent (`cli/lib/src/release/versions.dart:290-302`, `334-340`, `cli/lib/src/release/history.dart:241-265`, `openspec/architecture.md:129-133`, `151-152`).

## Decisions

### D1: Resolve branch names once and record only the custom result

- **Choice:** Validate `branch.prefixes` and `branch.default_prefix` with the shared settings reader. An explicit map replaces the defaults; each keyword belongs to one prefix. Keep the existing default map in one native module. Select the full branch once for both repos. At the first planning commit, `specwright-commit` records a nonlegacy branch in the change's `specwright-branch.txt`, containing only the full short branch name and a newline; it stops if an existing record disagrees with that branch. Readers require the exact ref when the record exists, including after archive. Update retains its legacy and current prefix checks and can recognize an earlier custom branch from this file on the branch itself.
- **Rejected:** Rederive old branch names using current settings. A mapping change would drop legitimate release notes or accept an unrelated PR with the same final segment. Reject an unknown `.openspec.yaml` field because OpenSpec owns that file; the record belongs to Specwright.
- **Reversal cost:** high. The setting names and archived metadata are public history.
- **Important:** yes, binds shared settings and evidence.
- **Chosen by:** agent. The owner delegated important choices within this change.

### D2: Separate custom subject display from Git evidence

- **Choice:** Offer a literal template ending in `{summary}`, with `{type}` and `{change}` as optional fields. Use `sw` to render and fit the subject via the message file. Preserve the fixed prefix and fit only the summary at word boundaries. The spec defines the substitutions and generated trailers by commit kind. A limit alone changes fitting, not evidence. Read custom evidence first and reject conflicting markers. Keep the legacy checks when those markers are absent. Do not treat GitHub's PR title or PR-number suffix as a local merge marker. Section-specific checks, including ancestry and archive path validation, remain in their current readers.
- **Rejected:** Invert templates to parse Git history. Templates can render the same text for different work, and later settings need not match older settings.
- **Reversal cost:** high. Existing commits must not need rewriting.
- **Important:** yes, binds the commit format and the gates that use it.
- **Chosen by:** agent. The owner delegated important choices within this change.

### D3: Use named release orderings

- **Choice:** Keep `numeric` as the default. Add `semver` and `calver`, with the syntax and precedence named in the release specification. Use the same parsed ordering for checks, bump, batch prepare and ship, previous tagged releases and older untagged releases. Keep exact strings for version-file equality, refs and notes. Reject invalid explicit scheme values; never autodetect the version scheme from a string.
- **Rejected:** A regex plus lexical sorting. It does not express numeric prerelease precedence, and different callers could order the same pair differently.
- **Reversal cost:** high. Published tag names and batch boundaries are permanent.
- **Important:** yes, binds a setting and affects release selection.
- **Chosen by:** agent. The owner delegated important choices within this change.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Compatibility | Keep defaults and read older evidence | Rewrite history | high | yes | user |
| S2 | Scope | Change workflow conventions only | Add unrelated policy or new transports | medium | yes | agent |
| D1 | Branch proof | Resolve once and retain the full custom ref | Rederive it from current settings | high | yes | agent |
| D2 | Subject proof | Format display and record Git trailers | Parse custom subjects | high | yes | agent |
| D3 | Version order | Named schemes share one ordering per run | Regex and lexical sort | high | yes | agent |

## Assumptions

None.

## Carried constraints

- **C1:** Branch proof must name the full ref. A PR with an unrelated prefix is not proof even if the change name and repository match. Kind: invariant. Destination: `spec: specs/releases/spec.md → Requirement: Store-backed notes use the code-merge proof`.
- **C2:** Archive metadata cannot bypass the existing archive-only range or path checks. Kind: invariant. Destination: `spec: specs/preship-review/spec.md → Requirement: Custom archive evidence does not relax the gate`.
- **C3:** Subject presentation is not an evidence parser. Readers continue to accept existing evidence without consulting the configured template. Kind: invariant. Destination: `ADR 0050`.
- **C4:** Project version schemes never select the installed binary or change store compatibility. Kind: invariant. Destination: `spec: specs/releases/spec.md → Requirement: Project release versions have a configured ordering`.
- **C5:** Release comparisons share the selected scheme and never infer it. A match pattern and lexicographic sort cannot substitute for that ordering. Kind: invariant. Destination: `doc comment: cli/lib/src/release/version_scheme.dart VersionScheme`.
- **C6:** A recorded custom branch or merge trailer cannot weaken roadmap's proof that both repos merged. Kind: invariant. Destination: `spec: specs/planning-stores/spec.md → Requirement: Roadmap status needs proof that the whole change merged`.

## Diagrams (FULL)

T1 and T4, configuration and reader interfaces:

```mermaid
flowchart LR
  Y[Project settings] --> B[Branch resolver]
  Y --> C[Message formatter]
  Y --> V[Release ordering]
  B --> U[Update and branch gate]
  B --> M[Recorded custom branch]
  M --> R[Release notes and roadmap]
  C --> E[Git evidence]
  E --> F[Task coverage, finish and review]
  E --> R
  V --> P[Check, prepare, ship and publish]
```

T2, evidence across workflow steps:

```mermaid
sequenceDiagram
  participant S as Change workflow
  participant G as Git and change artifacts
  participant R as Workflow readers
  S->>G: Record the custom branch and commit evidence
  S->>G: Archive the change on its branch
  R->>G: Read the exact ref, trailers and paths
  G-->>R: Return evidence independent of current settings
```

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Project conventions | Project maintainer | Project lifetime | Read on a new command invocation | Code repo's settings |
| Recorded full branch | `specwright-commit`, in the first planning commit | First planning commit through archive | Never recomputed from later settings | `specwright-branch.txt` in planning Git history |
| Commit evidence | Agent assembling the message and the VCS commit | Permanent | Never rewritten; paired recovery reuses the recorded message | Git commit |
| Parsed version order | Release command | One invocation | Recomputed from the selected settings and input strings | Project release settings and version-file values |

## Failure & Visibility (FULL)

| Module | Failure | Recovery and visibility |
|---|---|---|
| Branch resolver | Duplicate keyword, invalid ref, or fallback outside the explicit map | Report the setting before writing either branch. Correct it and retry. A resumed scaffold uses the already selected branch rather than choosing a new one. |
| Finish | Before archive or ordinary finish, the branch matches neither the branch record nor the legacy derived branch if no record exists | Stop and name the change and branch before moving files or committing. Keep the existing archive-recovery flow, which resolves the original branch separately. |
| Message formatter | Invalid template, invalid limit or no whole word fits | Report the setting or limit and do not write the message or commit the work. Correct the input and retry. |
| Evidence readers | Wrong change, conflicting markers, or a marker outside the applicable range or file paths | Do not accept the marker as evidence. Existing reconciliation, archive or release outcomes expose the missing proof. |
| Release ordering | Unsupported scheme or invalid target | Report the relevant setting or target; do not write a branch, version file, tag or release. Configure version-file patterns to capture the full selected spelling. |

## Resource Bounds (FULL)

| Work | Bound and behavior | At 10x / 100x |
|---|---|---|
| Branch map and template | Work is linear in the settings the shared reader accepted; no new filesystem or network work per setting | Validate once per invocation and use a keyword lookup for each change. |
| Git evidence | Use the existing task-coverage range cap. Read additional evidence in the same log pass. Batch-read branch records for refs outside known prefixes and batch-read archive records with release evidence. | No per-commit external process in a history walk and no new per-PR requests. |
| Version histories | Keep existing history and output bounds. Interpret each relevant version under the selected scheme; the release spec defines when incompatible values are errors. | No new history traversal or network requests. |

## Flow & State Gaps (FULL)

A paired commit can stop after its code half. Reconcile recovers the complete original message and does not render under changed settings. An interrupted finish reads archived data or Git evidence, and still checks whether the existing branch tip is on main. The release PR loader keeps the selected base, repository and merge reachability checks. No change makes a workflow automatically retry a write.

A replacement prefix map does not rename current branches. Existing branch evidence remains the full ref. Before creating either branch, the gate also looks for an existing local branch with this final segment whose tree already holds the change. It stops before writing, even if the current map selects a different prefix. A checkout interrupted before scaffolding resumes the selected branch rather than choosing a new one. Changing the version scheme does not rewrite tags.

## Mechanism Ledger (FULL)

| Mechanism | Build? | Reason |
|---|---|---|
| Strict settings parsing | Yes | Reuse the shared reader. Silent fallback can put a commit or branch in the wrong convention. |
| Recorded branch and Git trailers | Yes | After a settings edit, later readers cannot recover the spelling of an older custom branch or commit from the new settings. |
| Executable or expression templates | No | Literal templates and named versions meet the issue. No settings value becomes a command. |
| Migration tool or secondary database | No | Legacy evidence remains readable. There is no state to synchronize outside Git and the current artifacts. |

## Risks / Trade-offs

- Commit hooks can rewrite the message after fitting. Users keep control of hooks; a missing or conflicting marker becomes a coverage gap, not a passed check.
- Git allows a full branch ref to be reused. Keep the archive-name and PR reuse checks, and compare the complete ref, repository and range before accepting release proof.

## ADRs

- **In force, constraining this change:** 0003 (Git evidence), 0010 and 0047 (release commit and tags), 0016 and 0024 (task and user evidence), 0037 (version regexes), 0038 (settings), 0040 and 0042 (native interface), 0045 (GitHub connection).
- **To record during apply:** 0050, recording branch and commit evidence separately from presentation. It amends 0003 and 0016 and updates the architecture's state ownership and Git evidence contracts.
