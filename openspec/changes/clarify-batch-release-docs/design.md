# Design

## Triage

| Trigger | Applies? | Evidence |
|---|---|---|
| T1 Components | No | The same README and release skill describe existing commands. |
| T2 State | No | No state or ref model changes. |
| T3 Concurrency | No | No new background work or retries. |
| T4 Boundaries | No | No new command, option, or format. |
| T5 Volume | No | No change to history traversal. |
| T6 Risk | No | The docs describe which existing credential path to use; code and policy stay unchanged. |

TIER: LIGHT

## Context

The owner approved checking the branch gate manually because `main` belongs to another worktree. The Git worktree was clean, the OpenSpec root was repo-local, and neither the branch nor the change name existed on the checked refs. The new branch was created directly at fetched `origin/main` (`86537f82df0f4ad80b03542769b1b19fb39a0e6f`). The checkout's ignored install was refreshed from its tree with a verified CI binary built from the same tree; the gaming check ruled out a local build.

- `cli/lib/src/vcs/git_backend.dart:531-557` writes and resolves the selected remote's tracking ref on Git. `cli/lib/src/vcs/jj_backend.dart:684-704,1146-1148` fetches the branch into `FETCH_HEAD` on jj and returns a commit SHA, not a refreshed tracking ref. `cli/lib/src/release/changes.dart:375-429` prefers the selected tracking ref and accepts only the selected main or tracking ref for a batch. A colocated jj store can use Git's explicit source and destination refspec to update the same tracking ref; for a fenced GitHub remote, start `sw --project <code toplevel> as <store login>` inside the store and pass Git as the command (`cli/lib/src/fence/fence.dart:357-392,479-515`).
- `cli/lib/src/vcs/git_backend.dart:405-408,531-547` gives explicit `--login` precedence. Document passing `planning_store.login` if set, otherwise the bound run login. For ambient mode, omit the login and use Git's own credentials (`cli/lib/src/vcs/git_common.dart:205-229`).
- `cli/lib/src/release/prepare.dart:441-493` selects the highest semantic version in main's first-parent version history with a matching tag name on the selected remote, or from local tags if there is no remote. A selected tag pointing at another commit stops preparation. The range starts after the main commit recorded in that release's batch notes, or after the selected version commit without batch notes. No matching tag means no lower bound (`cli/lib/src/release/prepare.dart:480-493,515-526`).
- `cli/lib/src/release/history.dart:353-375` accepts at least two parents or a subject ending in `(#<n>)` with a numeric PR number. This does not verify how the commit was made. `cli/lib/src/release/settings.dart:131-137` separately refuses `pr.merge_method: rebase` for per-change bump and publish (`cli/lib/src/release/commands.dart:322`; `cli/lib/src/release/publish.dart:21`).

## Decisions

### D1: Refresh only the tracking ref prepare will read

- **Choice:** Keep the native Git store command. For a colocated jj store, document an explicit Git fetch refspec, with the same selected remote and credential path. Pass settings as arguments, not shell source. Check the ref before preparation.
- **Rejected:** Pass the jj `FETCH_HEAD` SHA to prepare; batch mode rejects that SHA.
- **Reversal cost:** low
- **Important:** no, because this describes existing tooling without changing its interface.
- **Chosen by:** agent

### Decision summary

| # | Decision | Choice | Rejected | Reversal cost | Important | Chosen by |
|---|---|---|---|---|---|---|
| S1 | Scope | Correct four release doc gaps only | Behavior changes and unrelated doc fixes | low | yes | user |
| D1 | jj refresh | Fetch the selected branch into its tracking ref using Git | Pass a `FETCH_HEAD` SHA to prepare | low | no | agent |

## Assumptions

None.

## Carried constraints

None.

## Review scope

For the design and pre-ship reviews, judge only whether the changed release passages match the cited code: Git and jj tracking refs, the store login, the previous release and first-batch boundary, and the per-change commit shape versus the rebase setting. Report a doc statement in the diff that is wrong. Other findings belong in follow-up issues; this change adds no behavior.
