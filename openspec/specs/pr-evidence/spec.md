# pr-evidence Specification

## Purpose

Defines what `specwright-pr` may treat as evidence about a pull request: reviewer reports that belong to the current head, replies bound to the item revision they answer, and review bodies read in full before they are judged.

## Requirements

### Requirement: Reviewer reports count only for the current head
A timestamp-based reviewer SHALL count as `reported` on a head only for output at or after that head's push time from the repository activity log. When the push is not in the log, the cutoff SHALL be the earliest GitHub time any snapshot on this machine saw that head, never the commit date. The snapshot SHALL state which cutoff it used.

#### Scenario: Push time known
- **WHEN** head B's push is in the activity log at 11:00, and a reviewer with a `marker` rule edits its marked comment at 11:30
- **THEN** the snapshot reports that reviewer `reported` on B, with cutoff source `push`

#### Scenario: Previous-head report with push activity missing
- **WHEN** head B was committed at 09:00, a reviewer with a `marker` rule and a required reviewer with no `report` rule reported on head A at 10:00 by comments, B was pushed at 11:00, B's push is missing from the activity log, and a snapshot first sees B at 12:00
- **THEN** both reviewers are `waiting` on B, not `reported`, and the cutoff source is `first_seen`

#### Scenario: Report after the head was first seen
- **WHEN** B's push is missing from the activity log, a snapshot first saw B at 12:00, and the reviewer with no `report` rule comments at 12:10
- **THEN** a later snapshot reports that reviewer `reported` on B

#### Scenario: First-seen time survives a new process
- **WHEN** one snapshot process saw head B at 12:00 and exited, and a new snapshot process reads B at 12:40 with its push still missing from the log
- **THEN** the new process uses 12:00 as both the report cutoff and the start of each reviewer's timeout

#### Scenario: First-seen record cannot be written
- **WHEN** the push is missing from the log, and the first-seen record for B can be neither created nor read, or exists but cannot be parsed
- **THEN** the snapshot uses the earliest GitHub time this process saw B as the cutoff and the timeout start, keeps that time across its polls, and reports cutoff source `first_seen_unsaved`

#### Scenario: Waiting with an unwritable state directory
- **WHEN** a `--wait` runs with an unwritable state directory, B's push is missing from the log, the watcher first saw B at 12:00, a reviewer with no `report` rule comments at 12:10, and a silent required reviewer has a 20-minute timeout
- **THEN** the next poll after 12:10 reports the commenting reviewer `reported`, and the first poll at or after 12:20 reports the required reviewer `timed_out`

#### Scenario: Commit-precise reviewers
- **WHEN** B's push is missing from the activity log, and a reviewer with a `sha_pattern` rule posts a result naming B's commit SHA that was created before any snapshot saw B
- **THEN** that reviewer is `reported` on B

### Requirement: A reply is posted only for the revision that was judged
`sw pr reply` SHALL accept the revision of the item being answered. Given one, it SHALL read the item from GitHub before it posts a reply or resolves a thread, and SHALL post nothing and resolve nothing when the item's current revision differs (exit 5, naming both revisions) or cannot be read (exit 3). Without a revision it SHALL behave as in 0.1.10.

#### Scenario: Item unchanged
- **WHEN** feedback answers a thread with the `rev` from its snapshot and nobody has changed the thread since
- **THEN** the reply is posted, the thread is resolved when `--resolve` was given, and the exit status is 0

#### Scenario: Reviewer edited the finding during the fix
- **WHEN** the reviewer edits the thread's comment after the snapshot was taken, and feedback then answers it with the snapshot's `rev`
- **THEN** no reply is posted, the thread stays unresolved, no reaction is added, and the exit status is 5 with the judged and the current revision on stderr

#### Scenario: Item cannot be read
- **WHEN** a revision is given and the item cannot be read from GitHub
- **THEN** nothing is posted or resolved, and the command exits 3

#### Scenario: Reply from an older session
- **WHEN** `sw pr reply` is called without a revision
- **THEN** it posts and resolves as before, with no re-read

### Requirement: Handled markers are bound to a revision
Each reply SHALL carry a handled marker naming the revision it answered. The snapshot SHALL count an item as answered by such a reply only while the item's reviewer content still has that revision; any later reviewer comment or edit SHALL list the item again. Markers without a revision SHALL keep the time-based rule.

#### Scenario: Edit lands between the re-read and the reply
- **WHEN** a reply bound to revision R is posted for a PR comment, and the reviewer's edit to that comment lands a second before the reply
- **THEN** the next snapshot lists the comment as unanswered, with its new `rev`

#### Scenario: Thread edited before a resolving reply
- **WHEN** a reviewer edits a comment in a thread, and then a reply bound to the thread's revision before that edit is posted with `--resolve` and the thread is resolved
- **THEN** the next snapshot lists the thread although it is resolved, with `rebound: true` and `awaiting_reviewer: false`

#### Scenario: Answered item stays answered
- **WHEN** a reply bound to the thread's current reviewer revision exists, and nobody has commented or edited since
- **THEN** the snapshot lists the thread as `awaiting_reviewer` or not at all, as it does for an answered thread today

#### Scenario: Marker from 0.1.10
- **WHEN** an item's only marker carries no revision, and the item was not edited after that reply
- **THEN** the snapshot treats the item as handled

### Requirement: Clipped bodies are marked
The snapshot SHALL set `clipped: true` on every thread comment, PR comment and review whose body it shortened, and `clipped: false` otherwise.

#### Scenario: Long review
- **WHEN** a review body is 5000 characters after its HTML comments are removed
- **THEN** the snapshot lists it with a shortened body and `clipped: true`

#### Scenario: Body at the limit
- **WHEN** a PR comment body is exactly 1200 characters
- **THEN** the snapshot lists the whole body with `clipped: false`

### Requirement: Clipped items are read in full before they are judged
`sw pr snapshot --full <item id>` SHALL print the item's full body and revision as one JSON line. Feedback SHALL read the full body of every clipped item before judging, answering or dropping it, and SHALL hand over to the user when it cannot be read.

#### Scenario: Finding after the cut
- **WHEN** a review's actionable finding sits after its 1200th character
- **THEN** feedback reads the item with `--full` and judges it on the full body, not as a summary to drop

#### Scenario: Full body cannot be read
- **WHEN** `--full` exits non-zero for a clipped item
- **THEN** feedback neither drops nor answers that item, and reports it to the user as needing a manual read

#### Scenario: Unknown item id
- **WHEN** `--full` is given an id that names no comment or review on GitHub
- **THEN** it prints `{"ok": false, "error": "not_found"}` and exits 1

### Requirement: A reply is never posted without its body
`sw pr reply` SHALL check that the body file of a `thread` or `comment` reply exists, is readable and is not empty, and that the reply with its marker was written in full, before any GitHub call. When a check fails, it SHALL exit non-zero, name the body file on stderr, and post, resolve and react to nothing.

#### Scenario: Body file present
- **WHEN** feedback answers a thread with a non-empty, readable body file
- **THEN** the reply holds that body followed by the handled marker, and the exit status is 0

#### Scenario: Body file missing
- **WHEN** `sw pr reply` is called with a body file path that does not exist
- **THEN** the exit status is non-zero, stderr names the path, and no GitHub request is made

#### Scenario: Body file empty
- **WHEN** the body file exists and is empty
- **THEN** the exit status is non-zero, stderr names the path, and no GitHub request is made

#### Scenario: Body file unreadable
- **WHEN** the body file exists but cannot be read
- **THEN** the exit status is non-zero, stderr names the path, and no GitHub request is made

### Requirement: Reviewers are detected by generic rules
A configured reviewer with no `sha_pattern`, `check` or `marker` rule SHALL count as `reported` on the head by the first of: a submitted review it authored on the head commit, or its output at or after the head's cutoff. Check runs SHALL count only through `report.check`. The snapshot SHALL give each reviewer `by`: `review`, `output` or the `report` key that matched, and SHALL name no reviewer login in its rules.

#### Scenario: Review bound to the head
- **WHEN** reviewer `rev-bot` with no `report` rule submits a review on commit B, and B is the head
- **THEN** the snapshot reports `rev-bot` `reported` with `by: review`, whatever the cutoff

#### Scenario: Review bound to an older commit
- **WHEN** `rev-bot` submitted its only review on commit A before the push of head B, and posted nothing after B's cutoff
- **THEN** `rev-bot` is `waiting` on B

#### Scenario: A check of the reviewer's app without a rule
- **WHEN** reviewer `github-actions` with no `report` rule posts nothing on head B, and a CI check run from app `github-actions` on B completes
- **THEN** `github-actions` is `waiting`, not `reported`

#### Scenario: Review announcement without a report rule
- **WHEN** `pr.reviewers` lists `review-bot` with no `report` rule, and it posts a comment at or after the cutoff that says only that a review is in progress
- **THEN** the snapshot reports it `reported` with `by: output`, exactly as for any other login

### Requirement: A report rule decides for its reviewer
The optional `pr.reviewers.<login>.report` SHALL accept `sha_pattern` and `ignore` (regular expressions in the dialect below), `marker` (a literal substring) and `check` (an exact check name, counted only from a check run of the reviewer's own GitHub App, whose slug is its login). With `sha_pattern`, `check` or `marker` set, only those and a review on the head commit SHALL decide `reported`. `ignore` SHALL exclude matching comment and review bodies from every rule.

#### Scenario: Sha pattern names the head
- **WHEN** `report.sha_pattern` is `Reviewed commit: ([0-9a-f]{7,40})` and the reviewer comments `Reviewed commit: 1a2b3c4` with head `1a2b3c4d...`
- **THEN** the reviewer is `reported` with `by: sha_pattern`

#### Scenario: Sha pattern names an older commit
- **WHEN** the same reviewer's only matching comment names the previous head's SHA
- **THEN** the reviewer is `waiting`, even though the comment was posted after the cutoff

#### Scenario: Named check
- **WHEN** `report.check` is `Bot Code Review`, and a check of that name on the head completes
- **THEN** the reviewer is `reported` with `by: check`, and a completed check of another name from the same app does not count

#### Scenario: Named check from another producer
- **WHEN** `report.check` is `Bot Code Review`, and the only check of that name on the head is a commit status or a check run of another app
- **THEN** the reviewer is not `reported` by it, and a pending one counts as CI

#### Scenario: Marker comment in progress
- **WHEN** `report.marker` is `<!-- walkthrough -->`, `report.ignore` is `in progress`, and the marked comment was edited after the cutoff to say `Review in progress`
- **THEN** the reviewer is `waiting`, and becomes `reported` with `by: marker` once the comment is edited again without that text

#### Scenario: Review on the head under a marker rule
- **WHEN** a reviewer with a `marker` rule submits a review on the head commit and has not edited its marked comment
- **THEN** the reviewer is `reported` with `by: review`

#### Scenario: Marker with regex characters
- **WHEN** `report.marker` is `<!-- [bot] -->` and a comment contains `<!-- b -->` but not the marker text
- **THEN** that comment does not match the marker

### Requirement: A bad report rule stops the snapshot
An unknown `report` key, a pattern that does not compile, or a `sha_pattern` with no capture group SHALL stop the snapshot with exit 2 naming the reviewer and the key, before any `gh` call.

#### Scenario: Bad rule
- **WHEN** `report.sha_pattern` is `([0-9a-f`
- **THEN** `sw pr snapshot` exits 2 with a message naming the reviewer and `sha_pattern`, and prints no snapshot

#### Scenario: Unknown key
- **WHEN** `report` sets `checks: Bot Code Review`
- **THEN** `sw pr snapshot` exits 2 with a message naming the reviewer and `checks`

#### Scenario: Python-only syntax is refused
- **WHEN** `report.sha_pattern` is `\Areviewed (?P<sha>[0-9a-f]{7,40})`, or `report.ignore` is `(?i)in progress`
- **THEN** `sw pr snapshot` exits 2 with a message naming the reviewer and the key, before any `gh` call, and no reviewer state is decided with that pattern

#### Scenario: Sha pattern without a capture group
- **WHEN** `report.sha_pattern` is `reviewed [0-9a-f]+`
- **THEN** `sw pr snapshot` exits 2 with a message naming the reviewer and `sha_pattern`

### Requirement: The snapshot shows each reviewer's evidence
Each reviewer entry SHALL carry `evidence`: the reviewer's reviews, comments and named check runs on the current head, at most 10, newest first, each with its kind, time, state or conclusion and a body excerpt of at most 300 characters. The snapshot SHALL carry GitHub's current time as `now`. `reported`, `waiting` and `timed_out` SHALL NOT depend on the excerpt length.

#### Scenario: Announcement and finished review
- **WHEN** a reviewer posted `Review started` after the cutoff and later submitted a review on the head
- **THEN** its `evidence` lists both, the review first

#### Scenario: Nothing on the head
- **WHEN** a reviewer posted only on the previous head
- **THEN** its `evidence` is an empty list and it is `waiting` or `timed_out`

### Requirement: Reviewer settings reach the snapshot as a file
`sw pr snapshot` SHALL read reviewers only from `--reviewer-config <file>`, a JSON file that `sw pr context` and `policy` write from the settings they read and whose path they print. `--reviewer` SHALL exit 2 naming `--reviewer-config`. A config file that is missing, unreadable or not the expected JSON SHALL exit 2. Both SHALL happen before any `gh` call. When the state directory is unwritable, the config file SHALL be written under the system temp directory instead.

#### Scenario: Policy writes main's reviewers
- **WHEN** `policy` reads main's `pr.reviewers` with a `report.check` for one reviewer, and watch starts its wait with the printed `reviewer_config.main.code` path
- **THEN** the snapshot applies that reviewer's `check` rule, and no reviewer from the local checkout's settings appears in it

#### Scenario: Old flag
- **WHEN** a snapshot runs with `--reviewer some-bot:required:1200`
- **THEN** it exits 2 with a message naming `--reviewer-config`, and makes no `gh` call

#### Scenario: Missing file
- **WHEN** `--reviewer-config` names a file that does not exist
- **THEN** the snapshot exits 2 naming the file, and makes no `gh` call

#### Scenario: Unwritable state directory
- **WHEN** the state directory is unwritable
- **THEN** `context` still prints a `reviewer_config` path, and the snapshot reports reviewers

#### Scenario: Regex characters in a rule
- **WHEN** a reviewer's `report.sha_pattern` contains backticks, backslashes, quotes and colons, written single-quoted in the settings
- **THEN** the pattern in the config file is byte-for-byte the value read from the settings, and the snapshot matches with it

### Requirement: Reviewer settings are read strictly everywhere
`context` SHALL read the settings with the reader `policy` uses. A file it refuses SHALL stop `context` with `bad_setting`, exit 2, naming the line, and ship, finish, cleanup and watch stop with it. A problem with a read value SHALL be printed as `settings_problem` (`key: why`) without exiting; watch SHALL stop before its first wait on it, and ship, finish and cleanup SHALL ignore it. Every `report:` example in the settings guide and the settings template SHALL pass that reader.

#### Scenario: Double-quoted escape
- **WHEN** `report.sha_pattern` is written as `"Reviewed commit:\*\*"` in double quotes, an escape YAML does not define
- **THEN** `context` exits 2 with `bad_setting` naming the line, watch starts no wait, and ship pushes nothing

#### Scenario: Single-quoted pattern
- **WHEN** the same pattern is written as `'Reviewed commit:\*\*'`
- **THEN** `context` and `policy` both read it, and the config files they write hold the same pattern

#### Scenario: A value problem keeps ship running
- **WHEN** the settings parse and `pr.settle` holds a value it does not accept
- **THEN** `context` exits 0 with `settings_problem` naming `pr.settle`, watch starts no wait and shows it, and ship still runs

#### Scenario: Settings guide examples pass the reader
- **WHEN** the `report:` examples in `docs/settings.md` and the settings template are read with the strict reader
- **THEN** the guide has at least one example and every example parses with no `bad_setting` and no `settings_problem`

### Requirement: A snapshot names the reviewer rules it used
The snapshot SHALL carry `reviewer_config`: the SHA-256 digest of the config file it ran with. `policy` SHALL count a set's required reviewers as reported only when that digest equals the digest of the config it writes for the set, and SHALL otherwise report `rules_mismatch` for the set. The config SHALL carry `"format": 2`, naming the JavaScript pattern dialect, and the evaluator SHALL refuse any other format, so a snapshot decided under the Python dialect (`"format": 1`) never matches.

#### Scenario: Wait started with the work tree's rules
- **WHEN** main gives required `rev-bot` a `marker` rule, the wait ran with a config from the work tree where `rev-bot` has no `report`, and the snapshot reports `rev-bot` `reported` `by: output`
- **THEN** `policy` reports `rules_mismatch` for main's set and not `ok`, and no merge request is sent

#### Scenario: Same rules
- **WHEN** the work tree's reviewer settings equal main's and the snapshot reports every required reviewer `reported`
- **THEN** the digests are equal, and `policy` reports `ok` for main's set

#### Scenario: Snapshot from before the dialect change
- **WHEN** main sets required `rev-bot` with `report.ignore: '\W'`, the work tree's settings are the same, and the saved snapshot reports `rev-bot` `reported` with the digest of the `"format": 1` config the Python evaluator ran with
- **THEN** `policy` reports `rules_mismatch` for main's set and not `ok`, and no merge request is sent

#### Scenario: Config of the earlier format
- **WHEN** `sw pr reviewers --check-config cfg.json` runs and `cfg.json` holds `"format": 1`
- **THEN** it exits 2 with `reviewers.py: cfg.json: format must be 2` on stderr, and `sw pr snapshot --reviewer-config cfg.json` exits 2 before any `gh` call

### Requirement: Report patterns are JavaScript regular expressions
`report.sha_pattern` and `report.ignore` SHALL be read as JavaScript regular expressions in Unicode mode, as Dart's `RegExp(pattern, unicode: true)` reads them (ADR 0030). They SHALL be searched, so a match anywhere in a body counts, case-sensitive and not multiline.

#### Scenario: The repository's own pattern under the new dialect
- **WHEN** `report.sha_pattern` is ``Reviewed commit:\*\* `([0-9a-f]{7,40})` `` and the reviewer comments ``**Reviewed commit:** `1a2b3c4` `` with head `1a2b3c4d...`
- **THEN** the reviewer is `reported` with `by: sha_pattern`, as before this change
