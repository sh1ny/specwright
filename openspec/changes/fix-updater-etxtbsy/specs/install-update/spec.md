## ADDED Requirements

### Requirement: Linux source-build staging refuses a replaced installer

On Linux, `sw update sw-install --build` SHALL launch its copy child via the running `sw` executable image, not directly by its installed pathname. If the running image's pathname has been replaced and the old image is detected as unlinked when the install prepares or completes the executable copy, the install SHALL return `file_operation_failed`, identify that the running `sw` was replaced, and place neither the binary nor the third-party notice.

#### Scenario: An install replaces the running sw before its copy child starts

- **WHEN** a running `sw update sw-install --build` on Linux reaches executable staging after another install replaces its pathname and unlinks the old image
- **THEN** the installer refuses to dispatch the copy child, reports `file_operation_failed` with a replacement diagnostic, and leaves any existing binary and notice unchanged
