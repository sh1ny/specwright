# Spec delta

## ADDED Requirements

### Requirement: Custom archive evidence does not relax the gate

A commit with a custom archive subject SHALL qualify for prior-head review carryover only with the exact `Specwright-Archive` trailer and the existing archive-only range and path checks. A marker SHALL NOT permit any unrelated file change. The existing subject form still qualifies under the same checks.

#### Scenario: Custom subject on an archive-only commit
- **WHEN** the sole commit after the reviewed head has `Specwright-Archive: fix-export` and changes only the paths allowed for that archive
- **THEN** the gate finds the reviewed head's pass and the archive-only check reports true

#### Scenario: Code change in the archive commit
- **WHEN** that commit also changes a source file
- **THEN** the archive-only check reports false and the previously recorded pass does not carry over

#### Scenario: Trailer names a different change
- **WHEN** the commit carries `Specwright-Archive: fix-import` and the gate is checking `fix-export`
- **THEN** the archive-only check reports false even if the subject matches the old archive format for `fix-export`
