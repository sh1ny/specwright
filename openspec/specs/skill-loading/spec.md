# skill-loading Specification

## Purpose
Let an agent follow a workflow without loading procedures for modes it is not using, while keeping shared safety rules available from the entry.

## Requirements

### Requirement: Workflow modes load their routed references

The branch, finish, PR, release, review and roadmap skills SHALL keep their front matter, versions, purpose, settings and mode-independent hard rules in `SKILL.md`. Each mode SHALL have a route to its own installed reference. Each shipped reference SHALL be reachable from an entry's routing table. The PR interface pin SHALL remain in `SKILL.md`.

#### Scenario: An agent starts a single workflow mode
- **WHEN** an agent activates one of these skills for a specific mode
- **THEN** its entry directs it to read the selected procedure and only the other references whose conditions apply

#### Scenario: An entry names a missing target
- **WHEN** a shipped routing table names a file that is missing or cannot be resolved inside the allowed skill paths
- **THEN** the routing eval fails and identifies the entry, selector and target

#### Scenario: A reference is not reachable
- **WHEN** a shipped reference file has no route from any entry
- **THEN** the routing eval fails and identifies the unrouted file

### Requirement: Planning store guidance is conditional

The branch, commit, finish, PR and roadmap skills SHALL resolve the planning root through OpenSpec before writing and SHALL route separate planning repositories to one shared installed reference. Ordinary repo-local runs SHALL NOT load that reference. A same-repository root in another worktree SHALL NOT be treated as repo-local for writes.

#### Scenario: A declared or selected store resolves to a separate repository
- **WHEN** a skill resolves an OpenSpec root in a different Git repository
- **THEN** the skill loads the shared planning-repo reference before any branch, file or PR write

#### Scenario: A nested planning root is inside the code worktree
- **WHEN** the OpenSpec root is nested within the same Git worktree as the code
- **THEN** the skill uses its Git-relative planning prefix without loading shared store guidance

#### Scenario: Planning resolves to another worktree of the same repository
- **WHEN** the code checkout and resolved root have the same Git common directory but different worktree roots
- **THEN** the skill stops before any write and identifies both worktrees

### Requirement: Ordinary task commits stay inline

The commit skill SHALL keep per-task apply and both-mode user-tick rules in `SKILL.md` and route group commits and reconciliation separately.

#### Scenario: The project uses repo-local per-task commits without a pending group
- **WHEN** the apply run uses default per-task commits and planning resolves in the code worktree
- **THEN** it follows the inline steps without loading group mode or reconciliation
- **AND** if a user tick is committed, it keeps the `Specwright-User-Task` trailer

#### Scenario: Group mode can leave uncovered ticks
- **WHEN** the apply run uses group mode, including when resuming an interrupted group
- **THEN** it loads both group mode and reconciliation before the first task commit

#### Scenario: Task mode uses a separate planning repository
- **WHEN** an apply run uses per-task commits with store-backed planning
- **THEN** it loads reconciliation before the planning commit, before each tick and before each task commit, without loading group mode

#### Scenario: Store-backed apply switches to task mode with a pending group
- **WHEN** reconciliation finds uncovered agent ticks after a store-backed run switches from group to task mode
- **THEN** the skill follows the task-mode split rules instead of starting another group commit

#### Scenario: Plain apply would load a conditional commit procedure
- **WHEN** the commit routing table selects group or reconciliation instructions for plain repo-local `apply` without their conditions
- **THEN** the routing eval fails and identifies the entry and offending row

### Requirement: Entry hard rules fit their own limit

Every routed skill entry SHALL keep its Hard rules block within 4,096 UTF-8 bytes, measured with LF line endings.

#### Scenario: Hard rules exactly fit
- **WHEN** a shipped Hard rules block is 4,096 bytes
- **THEN** the routing eval accepts its size

#### Scenario: Hard rules grow past the limit
- **WHEN** a shipped Hard rules block is larger than 4,096 bytes
- **THEN** the routing eval fails and names the oversized entry

### Requirement: Common activations have bounded instruction size

Repo-local loading SHALL stay within 42 KB per PR ship or watch, 24 KB per fresh, resumed or limit PR feedback, 7 KB for roadmap status, 14 KB for roadmap next and 18 KB for fresh finish (1 KB is 1,000 UTF-8 bytes with LF). A named handoff to another mode starts a new activation even if it later returns. Each current mode counts all applicable helpers in its routing table; store and GitButler variants do not count for ordinary repo-local runs.

#### Scenario: A brief roadmap or PR mode starts
- **WHEN** an agent starts one of the bounded modes with repo-local planning
- **THEN** the entry and the references loaded by that mode together fit its byte budget

#### Scenario: A second file is added to a bounded route
- **WHEN** a mode's route adds another reference that applies to that activation
- **THEN** that file counts toward the same budget rather than starting a new activation

#### Scenario: An activation exceeds its byte budget
- **WHEN** the entry and applicable same-mode files exceed the activation's byte budget
- **THEN** the eval fails and identifies the entry, mode, per-file byte counts and limit
