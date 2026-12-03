# Branch argument hardening design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | Yes | The skill hands repository values to `sw`, which launches VCS tools (`skills/specwright-branch/SKILL.md:19-25,37-46`, `cli/lib/src/vcs/git_backend.dart:438-440`). |
| T2 State | No | Branch records keep the same reader and format (`cli/lib/src/settings/branch_conventions.dart:35-44`). |
| T3 Concurrency | No | Store creation and rollback keep their current order and lock (`skills/specwright-branch/SKILL.md:37-46`). |
| T4 Boundaries | Yes | The configured prefix becomes a CLI result and then a process argument (`cli/lib/src/vcs/change_branch.dart:19-28,107-114`, `skills/specwright-branch/SKILL.md:23-25`). |
| T5 Volume | No | Prefix length and result limits already apply; no new scan or transfer (`cli/lib/src/settings/branch_conventions.dart:71-75`, `cli/lib/src/vcs/change_branch.dart:27-34`). |
| T6 Risk | Yes | A project setting reaches a shell-style command template (`cli/lib/src/settings/branch_conventions.dart:61-75,103-110`, `skills/specwright-branch/SKILL.md:23-25,45`). |

TIER: FULL

## Context

- Threat model: a user clones an untrusted repository and runs Specwright. The resolver reads settings from the code checkout, including for the store role (`cli/lib/src/vcs/change_branch.dart:19-24`); a matched prefix or fallback becomes part of the JSON `branch` result (`cli/lib/src/settings/branch_conventions.dart:103-110`, `cli/lib/src/vcs/change_branch.dart:107-114`).
- Current Git ref checks do not exclude every shell metacharacter (`cli/lib/src/settings/branch_conventions.dart:16-33`). The skill passes the generated branch to repo-local creation, paired creation and paired rollback through command templates without requiring literal arguments (`skills/specwright-branch/SKILL.md:23-25,45`).
- Native branch creation already sends the name as a separate argument in Git, jj and GitButler (`cli/lib/src/vcs/git_backend.dart:438-440`, `cli/lib/src/vcs/jj_backend.dart:1099-1102`, `cli/lib/src/vcs/gitbutler_backend.dart:420-437`). The shared launcher starts native executables without a shell and applies batch argument restrictions on Windows (`cli/lib/src/process/launch.dart:133-155`). Existing branch discovery also sends its repository expressions as input data, not shell text (`cli/lib/src/vcs/change_branch.dart:76-85`).
- Configured main names are used as supplied (`cli/lib/src/settings/rules.dart:460-464,481-485`, `cli/lib/src/vcs/probe.dart:73-87`). The gate puts main into switch and rollback templates and the fetched ref into its archive lookup (`skills/specwright-branch/SKILL.md:20-21,45`). On all three backends, successful `fetch-main` returns a `commit` in addition to `ref` (`cli/lib/src/vcs/git_backend.dart:552-562`, `cli/lib/src/vcs/jj_backend.dart:1173-1175`, `cli/lib/src/vcs/gitbutler_backend.dart:992-994`).

## Decisions

### D1: Validate configuration separately from stored evidence

- **Choice:** In the existing settings factory, reject a map key or explicitly supplied fallback containing characters outside the supported alphabet. Name the setting and allowed characters without echoing the rejected value. Keep the existing ref and size checks, selection logic and branch-record parser. Record readers outside the branch gate are not changed.
- **Literal transport:** Construct an argument list for each gate call. For a tool with structured argv, pass the list directly. For Bash, emit a single permitted `git`, `openspec` or `sw` command, as listed in `skills/specwright-branch/SKILL.md:7`. Serialize every dynamic argument as one Bash literal: enclose it in single quotes and encode each embedded single quote as `'\''` (close, escaped quote, reopen). The syntax, switches and executable come from the skill or verified installation, never the repository values. This uses no other tools, shell setup, substitutions or shell evaluation of the data. Use the same rule for paths, names, logins, and lock tokens without limiting valid path characters.
- **Main and fetch:** In each repo, check the selected main with native `git check-ref-format --branch`, passed as a literal argument. Require success and an exact match to the reported name, so Git's previous-checkout shorthand cannot substitute a name. On failure stop before branch changes. Use the qualified local head for the archive check. For a successful fetch, use only its `commit` after checking that it is a full 40- or 64-digit hexadecimal object ID; never use its configured `ref` as an agent command argument. If the fetch fails or the commit is unusable, keep the existing local-refs-only fallback with its reason. Pass the checked per-repo main literally to switch and rollback. Leave `sw`'s native fetch and launcher paths unchanged.
- **Rejected:** Rely only on agent adherence to the argument rule. The resolver can enforce the restriction before any branch write. Applying the new restriction to stored branch records would also reject previously valid evidence.
- **Reversal cost:** medium. A broader supported alphabet changes the configuration contract.
- **Important:** yes, binds the configuration and process boundary.
- **Chosen by:** user.

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Harden branch argument handling; retain records | Literal arguments alone | medium | yes | user |
| D1 | Enforcement | Validate prefixes, check main with Git, use fetched commit IDs and pass literal arguments | Agent-only prefix enforcement or stricter record parsing | medium | yes | user |

## Assumptions

None.

## Carried constraints

- **C1:** The gate passes repository values as literal arguments and rejects unsupported configured characters before a branch write. Kind: invariant. Destination: `spec: specs/project-conventions/spec.md → Requirement: The project chooses change branch prefixes`.
- **C2:** The new setting restriction does not invalidate previously recorded Git names. Kind: invariant. Destination: `spec: specs/project-conventions/spec.md → Requirement: The project chooses change branch prefixes`.

## Diagrams (FULL)

```mermaid
flowchart LR
  Y[Repository settings] --> V[sw validates and resolves branch]
  V -->|JSON data| G[Branch gate]
  G -->|separate arguments| S[sw VCS]
  S -->|separate arguments| T[VCS backend]
```

This covers the participating components and the two process handoffs (T1, T4).

## State & Ownership (FULL)

| State | Owner | Lifetime | Invalidation / rebuild | Authoritative copy |
|---|---|---|---|---|
| Branch configuration | Project maintainer | Until edited | Re-read on resolution | Code repo `specwright.yaml` |
| Selected branch | `sw vcs change-branch` | One gate invocation | Resolve again if restarting the gate | Successful JSON response |
| Main and fetched commit | VCS backend; gate checks each value before use | One gate invocation | Re-read on a new gate run | Selected repo and successful fetch response |
| Existing branch record | First planning commit | Change and archive lifetime | Unchanged by configuration edits | Record on the change branch |

## Failure & Visibility (FULL)

| Component | Failure | Recovery | Retry safe? | Who finds out |
|---|---|---|---|---|
| Settings resolver | Unsupported character or invalid ref | Correct the named setting | Yes, before any write | User through the gate error |
| Branch gate | Main fails its exact Git branch check | Stop and ask for a valid main | Yes, before any write | User through the named setting |
| Branch gate | Fetch failure or unusable commit ID | Check local refs only and show why | Yes, no fetched value is used | User |
| VCS | Branch creation fails after both repos pass | Existing rollback and unlock | Recheck both repos before retrying | User through the VCS error |

## Resource Bounds (FULL)

| Flow | Bound | At the bound | Timeout | At 10x / 100x |
|---|---|---|---|---|
| Prefix validation | Existing settings input limit, 200 characters per prefix and branch-record byte bound | Existing size stops; no new buffer | No new process or deadline | One character-set scan per configured key; no extra VCS calls |
| Main and fetched commit | One Git branch-name check and one fixed-length object ID check per repo | Reject invalid main; ignore unusable fetched ID | No new network call or retry | Independent of repository size |

## Flow & State Gaps (FULL)

The store gate still compares the two resolution results before either write. If creation partially succeeds, rollback uses the same resolved branch argument; it does not reread or reconstruct the name. No new state or retries are introduced.

## Mechanism Ledger (FULL)

| Mechanism | Built? | Why | Evidence that would change the call |
|---|---|---|---|
| Configured-prefix character check | Yes | Enforces the security rule before values reach the agent | A future branch flow that removes the agent-mediated handoff |
| Native main-name check and fetched commit ID | Yes | Keeps invalid branch names and the configured tracking ref out of switch and archive commands | None for this gate |
| New command transport | No | The Bash encoding yields one simple command under the existing tool grant, or argv is passed directly | A supported harness unable to run either form |

## Risks / Trade-offs

A previously accepted configured prefix may now need changing. The error lists allowed characters, nested prefixes still work, and changing the map neither rewrites branch records nor renames existing branches.

The CLI checks run in scratch repos in `evals/update/test_inflight.py`. Use inert out-of-alphabet characters in matched, fallback and unused keys, check the diagnostic and unchanged branch lists for both roles, and keep the recorded-name test on a prefix that would now be rejected in configuration. Re-run the nested and fallback cases. Check the skill's repo-local and paired rollback argument examples against its literal rule and the existing branch gate evals; update the README branch-prefix section and settings template.

## ADRs

- **In force, constraining this change:** ADR 0050 preserves existing branch evidence.
- **To record during apply:** none. The fix preserves the existing process interface and evidence format.
