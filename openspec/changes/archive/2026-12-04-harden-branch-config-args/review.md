I found no in-scope release blocker, so the verdict is **APPROVE**. One moderate gap and five suggestions are recorded below. I wrote no files and ran no commands.

- **C-1 is resolved.** All values from the repository now go through one Bash quoting rule that fits the existing tool grant. Each main name is checked by Git before use. The archive check uses the fetched commit ID instead of the remote ref.
- **The moderate gap (M-1)** is that the new "one command, no shell setup" rule conflicts with the skill's instruction to `cd` into the store in the same call. That affects the paired branch creation and rollback in the store. Security is unaffected, but whoever applies the change has to choose between the two rules, and `sw` uses the current directory to select its project.

# Review

## Metadata

- **Round:** 2
- **Prior round:** Round 1 REVISE. C-1: only the prefix was checked in code. Main names, the fetched ref and other values still relied on the agent, and the Bash-only grant couldn't express the "fixed script" fallback. Moderates covered record consumers outside the gate (M-1) and the missing tests (M-2).
- **Reviewer:** fresh-context subagent (Claude Agent SDK, claude-opus-5-5)
- **Reviewed:** `openspec/changes/harden-branch-config-args/{proposal.md, specs/project-conventions/spec.md, design.md, review.md}`; `docs/adr/0050-workflow-conventions-keep-git-evidence.md`; `skills/specwright-branch/SKILL.md` (full); `cli/lib/src/settings/branch_conventions.dart` (full); `cli/lib/src/vcs/change_branch.dart` (full); `cli/lib/src/settings/rules.dart:150-188,440-512`; `cli/lib/src/vcs/probe.dart:60-87`; `cli/lib/src/vcs/git_backend.dart:420-562`; `cli/lib/src/vcs/jj_backend.dart:711-732,1090-1182`; `cli/lib/src/vcs/gitbutler_backend.dart:415-437,863-884,940-994`; `cli/lib/src/process/launch.dart:125-164`; a search of `cli/lib/src` for uses of the current directory (`cli.dart:92`).

## Findings

### Critical (blocking)

None. C-1 is resolved:

- **Bash quoting fits the tool grant.** D1 replaces the open-ended "fixed script" with one rule. The agent emits one `git`, `openspec` or `sw` command allowed by `SKILL.md:7`, and wraps each dynamic argument in single quotes with each embedded quote written as `'\''` (`design.md:28`). That is a correct Bash literal for any byte string, and it fits the existing allowed-tools patterns.
- **Main names are checked by Git in both roles.** The gate runs `git check-ref-format --branch` on each repo's main and requires the output to match the name exactly (`design.md:29`). This blocks the `@{-N}` substitution, and an invalid main stops the gate before any write. Store step 2 runs step 3 against the store's own main (`SKILL.md:38`), so the check covers both repos.
- **The archive check uses only the fetched commit ID.** All three backends return `commit` from `rev-parse --verify …^{commit}` (`git_backend.dart:552-561`, `jj_backend.dart:727-731,1175`, `gitbutler_backend.dart:879-883,994`). That is always a full object ID, so the 40- or 64-hex check matches every real fetch result. The remote and main names never reach an agent-built command.
- **Branch names in creation and rollback are safe.** After the new prefix check, the selected branch uses only `[A-Za-z0-9._/-]` plus a name matching `isChangeName` (`branch_conventions.dart:15,103-110`). Rollback reuses that resolved name and the checked main of each repo (`design.md:90`).
- **Existing branch evidence still works.** `parseBranchRecord` and `knownPrefix` are unchanged (`branch_conventions.dart:37-44,114-115`). The new check applies only in `fromSettings`, so ADR 0050's Consequences hold and C2 is met.

### Moderate

**M-1. The single-command rule conflicts with the skill's same-call `cd` for the store, and that path includes paired creation and rollback.**

- **The rule:** D1 requires the agent to "emit a single permitted `git`, `openspec` or `sw` command" and use "no other tools, shell setup" (`design.md:28`).
- **The conflict:** the skill says store-role Git, `<sw> as` and `<sw> vcs` commands "run with `<store toplevel>` as the working directory, changed into in the same call" (`SKILL.md:65`). Step 2 repeats this for read-only Git (`SKILL.md:38`). The store's `branch-create`, `state --branch`, `switch` and `delete-branch` calls in store step 3 (`SKILL.md:45`) are exactly those commands.
- **Why the `cd` can't just be dropped:** `sw` selects its project from the current directory (`cli.dart:92`), so leaving it out could change behavior. Keeping it breaks the design's own rule.
- **Impact:** security is unaffected either way, because a literal store path after `cd` is still literal. But apply would have to break one of the two rules, and that choice hasn't been made or tested.
- **Recommendation:** state in D1 which form store commands take. Either allow exactly one `cd '<literal path>' &&` prefix, or move read-only Git to `git -C '<literal>'` and `<sw>` calls to `--project`/`--repo` once the current-directory dependency is checked. Then update `SKILL.md:65` and the paired-rollback check in `design.md:104` to match.

### Suggestions

**S-1. Add coverage for recorded branch names outside the gate.** Tracked in #340. Details outside the reviewed scope are omitted.

**S-2. Put the new check first and stop printing rejected keys.** The existing messages that D1 keeps print the key: `invalid Git branch prefix ${e.key}`, `${e.key} must be a list of keywords` and `${e.key} must contain…` (`branch_conventions.dart:74,77,84`). Run the character check before them and remove the key from all three, so no error prints an unsupported value. The too-long message at `change_branch.dart:31` is safe once the check runs first.

**S-3. Use "selected main" in the spec requirement.** `spec.md:7` says "configured main", but the main may also be detected (`main`, then `master`; `probe.dart:74-86`). The design says "selected main" (`design.md:29`), and so does the scenario at `spec.md:31`. Make the requirement match so a detected main is clearly covered.

**S-4. Spell out the `VERSION` character set.** The `<sw>` executable path includes `VERSION`, which is a file in the repository (`SKILL.md:14`). D1 counts the executable as coming from the "verified installation". That depends on the skill's semver check limiting pre-release and build parts to `[0-9A-Za-z.-]`, which the skill doesn't currently state.

**S-5. Add tests for the main check.** `design.md:104` covers prefixes and records, but not:
- A main that Git rejects, and one that `@{-1}` would expand.
- A main with punctuation that Git accepts, passed literally.
- A fetch result whose `commit` fails the hex check and falls back to local refs.

## Verdict

VERDICT: APPROVE

## Required Changes

CHANGES_APPLIED: n/a

## Rebuttals

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Miwic2NvcGVfcm91bmQiOjIsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkRlZmluZSB0aGUgQmFzaCBsaXRlcmFsIGVuY29kaW5nIGZvciBvbmUgcGVybWl0dGVkIGNvbW1hbmQsIHZhbGlkYXRlIGVhY2ggbWFpbiB3aXRoIEdpdCwgYW5kIHVzZSBvbmx5IGEgY2hlY2tlZCBmZXRjaGVkIGNvbW1pdCBJRCBmb3IgYXJjaGl2ZSBsb29rdXAuIn1dfQ== -->

## Review progress

- Validated round: 2 (scope round 2)
- Repairs before round 2: "Define the Bash literal encoding for one permitted command, validate each main with Git, and use only a checked fetched commit ID for archive lookup."
