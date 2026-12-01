## MODIFIED Requirements

### Requirement: The review input is built by Specwright, within a bound
For pre-ship, `sw` SHALL put the code and optional store patches into the CLI reviewer prompt. It SHALL disable Git external diff drivers and text conversion when reading patches and changed paths for preflight and review. If the combined patch exceeds `review.max_diff_kb` (default 1024), preflight and run SHALL stop before any reviewer starts. `sw` SHALL NOT send a truncated patch. Native reviewers retain their own input instructions.

#### Scenario: Route without a shell
- **WHEN** a store-backed pre-ship review runs on `claude`, whose tools include no shell
- **THEN** the prompt it receives contains the changed lines of both the code range and the store range

#### Scenario: Diff over the bound
- **WHEN** the combined diff of a change is 1.5 MB and `review.max_diff_kb` is unset
- **THEN** the run exits with `diff_too_large` and the size, no reviewer process starts, and no record is written

#### Scenario: External diff configured for an ordinary review
- **WHEN** the code and planning store configure an external diff driver, Git reads succeed, and the combined patch fits the limit with the driver disabled
- **THEN** preflight reports the exact combined patch size, and the CLI review gets the patches and changed paths from both repositories without using the driver

#### Scenario: External diff configured for a combined diff over the bound
- **WHEN** an external diff driver is configured and the code and store patches each fit the limit on their own but exceed it together with the driver disabled
- **THEN** preflight and run report `diff_too_large` with the exact combined `size_bytes`, no reviewer executable is probed or run, and no findings or review record are written

#### Scenario: Text conversion configured for text and binary files
- **WHEN** the code and planning store configure Git text converters for changed text and binary files, and the combined patch fits the limit with conversion disabled
- **THEN** preflight and review run no converters, and preflight reports the exact combined byte size of the unconverted Git patches
- **AND** the CLI reviewer gets the changed paths and those patches, with Git's binary diff summaries instead of converted text
