## MODIFIED Requirements

### Requirement: Custom archive evidence does not relax the gate

A commit with a `Specwright-Change`, `Specwright-Archive` or `Specwright-Merge` trailer SHALL qualify as archive-only only with one `Specwright-Archive` trailer naming the exact change. Any `Specwright-Change` trailer SHALL be single and agree. With none of those markers, the legacy archive subject SHALL qualify, even with identity trailers. The same range and path checks SHALL apply to both forms.

#### Scenario: Custom subject on an archive-only commit
- **WHEN** the sole commit after the reviewed head has `Specwright-Archive: fix-export` and changes only the paths allowed for that archive
- **THEN** the gate finds the reviewed head's pass and the archive-only check reports true

#### Scenario: Legacy archive with identity attribution
- **WHEN** the sole commit after the reviewed head has the legacy archive subject and only identity trailers, and changes only the paths allowed for that archive
- **THEN** the gate finds the reviewed head's pass and the archive-only check reports true

#### Scenario: Marked commit lacks archive evidence
- **WHEN** the sole commit after the reviewed head has the legacy archive subject and a matching `Specwright-Change` trailer or a `Specwright-Merge` trailer, but no `Specwright-Archive` trailer
- **THEN** the gate does not reuse the previous review and the archive-only check reports false

#### Scenario: Code change in the archive commit
- **WHEN** that commit also changes a source file
- **THEN** the archive-only check reports false and the previously recorded pass does not carry over

#### Scenario: Trailer names a different change
- **WHEN** the commit carries `Specwright-Archive: fix-import` and the gate is checking `fix-export`
- **THEN** the archive-only check reports false even if the subject matches the old archive format for `fix-export`
