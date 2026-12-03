## ADDED Requirements

### Requirement: Update confines branch files to its validation directory

Before extracting any files from a change's branch, `sw update` SHALL verify that each file resolves inside the change's scratch OpenSpec directory. It SHALL refuse unsafe path components, including names with Windows-specific path syntax or reserved names when running on Windows. The refusal SHALL name the change, branch and rejected path and leave the installed files unchanged.

#### Scenario: Safe branch paths can be validated
- **WHEN** a workflow update validates a branch whose change and specs contain only safe file paths
- **THEN** it reads those files within the scratch OpenSpec directory and validates the change as before

#### Scenario: Windows refuses unsafe branch paths
- **WHEN** a workflow update on Windows encounters a branch file with a backslash, drive or stream colon, reserved device name, or trailing dot or space in a path component
- **THEN** it refuses the change before extracting any branch files and reports the rejected path

#### Scenario: Branch paths cannot leave the scratch directory
- **WHEN** a workflow update encounters a branch file with a parent component or a destination that resolves outside the scratch OpenSpec directory
- **THEN** it refuses the change before extracting any branch files and reports the rejected path
