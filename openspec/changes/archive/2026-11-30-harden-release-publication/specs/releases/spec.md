## ADDED Requirements

### Requirement: Batch publish verifies an existing GitHub release
On every batch publish lookup, including after a create conflict or cutoff, `sw` SHALL accept an existing GitHub release only if it is published and its body exactly matches the approved notes at the release commit. A draft, mismatch, or unreadable evidence SHALL stop publish. Publish SHALL NOT edit or publish an existing release automatically. Per-change publishing and read-only status SHALL be unchanged.

#### Scenario: Published release matches the approved notes
- **WHEN** the batch tag and a published GitHub release already exist with the approved body
- **THEN** publish reports the release as existing without creating or editing it

#### Scenario: Existing release is a draft
- **WHEN** a GitHub release for the batch tag is a draft, even with the approved body
- **THEN** publish reports that the release is a draft and does not publish, replace or edit it

#### Scenario: Existing published release has different notes
- **WHEN** the published release body differs from the approved body, including a difference only in the final LF
- **THEN** publish reports that the release notes differ and leaves the release unchanged

#### Scenario: Create conflicts or is cut off
- **WHEN** release creation conflicts or is cut off and the read-back finds a draft or a published release with different notes
- **THEN** publish reports the specific refusal, does not count the release as created or existing, and does not attempt another write
