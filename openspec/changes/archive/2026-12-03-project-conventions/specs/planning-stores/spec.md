# Spec delta

## MODIFIED Requirements

### Requirement: Roadmap status needs proof that the whole change merged
`specwright-roadmap` SHALL count a store-backed change as done only when the store's main holds its archive and either the archive marks it planning-only, or the code side merged as a whole. In `local` mode, use a first-parent custom merge trailer on a merge commit or the legacy merge subject. In `pr` mode, use a merged PR from the code repo's own recorded branch to code main. Use the legacy derived branch only if no record exists.

#### Scenario: Both repos merged
- **WHEN** the store's main has `openspec/changes/archive/<archived-name>/` and the change's code PR is MERGED (pr mode) or code main's first-parent history has `merge: <change-name>` (local mode)
- **THEN** roadmap status reports the change as done

#### Scenario: Date-prefixed change merged
- **WHEN** the store's main has `openspec/changes/archive/2026-10-07-add-greeting/` and the code-side proof for `2026-10-07-add-greeting` holds
- **THEN** roadmap status reports the change as done, and `next` accepts it as a completed prerequisite

#### Scenario: Code partly integrated
- **WHEN** the store's main has the archive and one task commit of the change was cherry-picked onto code main, but the code PR is still open
- **THEN** status reports the change as "planning merged, code pending", and `next` does not treat it as a done prerequisite

#### Scenario: Same branch name merged from a fork
- **WHEN** the change's code PR is open, and a PR from a fork's branch with the same name was merged into the code main
- **THEN** status reports the change as "planning merged, code pending", and ship and watch never treat the fork's PR as the change's code PR

#### Scenario: Code PR merged into another branch
- **WHEN** the store's main has the archive and the change's code PR was merged into `integration`, not the code main
- **THEN** status reports the change as "planning merged, code pending"

#### Scenario: Planning-only change squash-merged
- **WHEN** a planning-only change's store PR was squash-merged and its branch deleted
- **THEN** the store's main still has `specwright-change.yaml` with `code_changes: none` in the archived directory, and status reports the change as done

#### Scenario: Store fetch fails
- **WHEN** roadmap status runs in `pr` mode and `git fetch` in the store fails
- **THEN** status reads the store's local main and says that the store status may be stale

#### Scenario: Custom local merge remains proof
- **WHEN** the store's main holds the archive, a first-parent merge commit on code main carries `Specwright-Merge: fix-export`, and the custom subject setting has been removed
- **THEN** roadmap reports `fix-export` done

#### Scenario: Same final segment on another prefix
- **WHEN** the archived change records `teams/core/fix-export`, its code PR is still open, and a PR from `fix/fix-export` merged to code main
- **THEN** status reports `fix-export` as "planning merged, code pending"
