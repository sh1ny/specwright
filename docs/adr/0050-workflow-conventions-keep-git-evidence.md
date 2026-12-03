# 0050. Workflow conventions keep Git evidence

- Status: accepted
- Date: 2026-12-03
- Amends: 0003 and 0016 for custom conventions

## Context

Projects can use their own branch prefixes and commit subjects. The workflow still needs to recognize an older commit or branch after a project changes these settings. Parsing a configurable subject or guessing a branch from its last segment does not establish that it belongs to the change.

## Decision

- Keep the existing branch map and commit evidence when the settings are unset. When a change uses a different branch, its first planning commit records the complete short branch name in `specwright-branch.txt`. Retain the record in the archive. Compare the complete name when checking a merge from a pull request, in addition to the repository, base and applicable history range.
- Read Git trailers as evidence for custom commit subjects. `Specwright-Change` scopes the commit; `Specwright-Task` names an exact task and `Specwright-Group` records the group. `Specwright-Archive` and `Specwright-Merge` name the change for archive and local merge evidence. A custom subject is never interpreted as legacy evidence. Readers keep accepting legacy evidence when a custom marker is absent.
- Keep the existing archive-only range and path checks, merge topology checks, and user-task and review gates. No setting or marker grants authority to skip them.

## Consequences

Changing a format does not rewrite existing commits, rename branches, or change which GitHub reviewer or merge settings apply. The branch record moves with the rest of the change; the displayed subject may change on later commits without changing the trailer format.
