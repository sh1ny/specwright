# install-update

## ADDED Requirements

### Requirement: Swap preserves dangling symlinks for rollback
When an update replaces an installed item whose path is a dangling symlink, `sw update plan` SHALL report that item as installed. The swap SHALL move the link itself before installing the staged copy. Moving or restoring the link SHALL NOT write to its destination. A rollback before the update is stamped SHALL restore the symlink with its original link text.

#### Scenario: Swap replaces a dangling symlink
- **WHEN** an update plans, stages and swaps a new copy of an item whose installed path is a dangling symlink to a path outside the update's targets
- **THEN** the plan reports the item as installed, the installed path contains the new copy instead of the link, and the link's destination remains absent

#### Scenario: Rollback restores a dangling symlink
- **WHEN** `sw update recover --rollback` runs after the swap replaced a dangling symlink to a path outside the update's targets, before the update is stamped
- **THEN** the installed path is again a symlink with its original link text, and the link's destination remains absent

#### Scenario: Rollback restores a dangling symlink before the replacement arrives
- **WHEN** a swap moves a dangling symlink to its backup location but stops before installing the staged copy, and its missing destination is outside the update's targets
- **THEN** `sw update recover --rollback` restores the symlink at the installed path with its original link text, and the link's destination remains absent
