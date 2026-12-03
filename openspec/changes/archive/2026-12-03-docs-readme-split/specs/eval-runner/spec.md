## MODIFIED Requirements

### Requirement: The instructions say which suites to run when
`AGENTS.md` (which `CLAUDE.md` imports) and `CONTRIBUTING.md` SHALL tell contributors to rely on the CI workflow for every suite during a change, to run locally only the test module being written and the `evals/runner` map test after adding files, and at a milestone close to rely on a green manual run of the workflow on `main`. Neither they nor `README.md` nor the Markdown pages directly under `docs/` SHALL tell the reader to run a whole suite locally. A test in `evals/runner` SHALL check this.

#### Scenario: Both files carry the rule
- **WHEN** the runner tests run
- **THEN** both `AGENTS.md` and `CONTRIBUTING.md` name the CI workflow `.github/workflows/evals.yml`, the single-module run, the `evals/runner` map test and the milestone close, `CLAUDE.md` holds the line `@AGENTS.md`, and the test passes

#### Scenario: One file drops the rule
- **WHEN** `CONTRIBUTING.md` no longer names the CI workflow, or `AGENTS.md` no longer names the milestone close, or `CLAUDE.md` no longer imports `AGENTS.md`
- **THEN** the instructions test fails naming that file

#### Scenario: A file brings back a local suite run
- **WHEN** `AGENTS.md`, `CONTRIBUTING.md`, `README.md` or a Markdown page directly under `docs/` holds `python evals/run.py --changed main` or `python -m unittest discover evals/` (for example `python -m unittest discover evals/pr-pair`)
- **THEN** the instructions test fails naming that file and the command
