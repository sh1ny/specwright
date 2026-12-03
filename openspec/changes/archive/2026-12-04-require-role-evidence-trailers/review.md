# Review

## Metadata

- **Round:** 1 (confirmation of Required Changes)
- **Prior round:** none
- **Reviewer:** fresh-context subagent (Claude Agent SDK, claude-opus-5-5)
- **Reviewed:** `openspec/changes/require-role-evidence-trailers/proposal.md`, `design.md`, `specs/preship-review/spec.md`, `specs/releases/spec.md`; the in-force requirements they modify in `openspec/specs/preship-review/spec.md:207-221` and `openspec/specs/releases/spec.md:153-190`; `cli/lib/src/vcs/workflow_trailers.dart:1-17`; `cli/lib/src/review/run.dart:1080-1093,1575-1763`; `cli/lib/src/release/changes.dart:47-100,439-460`; `cli/lib/src/commit/fit_subject.dart:85-154`; `evals/git-workflow/test_fit_subject.py:69-87` (to check the identity-trailer claim); ADRs 0003, 0007 and 0050; `openspec/schemas/specwright/schema.yaml:520-569`; installed project skills: none. Confirmation pass: `design.md` `## ADRs`, D1 **Rejected**, and `## Failure & Visibility`, checked against `docs/adr/0050-workflow-conventions-keep-git-evidence.md:14-15`, `evals/git-workflow/test_fit_subject.py:65-87`, `cli/lib/src/commit/fit_subject.dart:95-146` and `cli/lib/src/review/run.dart:1080-1093`.

## Findings

### Critical (blocking)

None.

I checked the scope against the code:

- **Marked commits need role evidence.** Today, `run.dart:1684-1696` and `changes.dart:94-99` fall back to the legacy subject whenever the role trailer field is empty. That happens even when a `Specwright-Change` trailer is present and matches. D1, and the requirements in both specs, close that gap. Each spec has a negative scenario: "Marked commit lacks archive evidence" and "Marked commit lacks merge evidence".
- **Identity-only commits keep the legacy behaviour.** A marker is defined only by the three `Specwright-*` keys, so other trailers do not change the result. This matches the existing fixture `test_fit_subject.py:82`, a legacy archive subject with only `Co-authored-by`. Both specs have a positive scenario for this case.
- **The existing checks still apply.** The design changes only the predicate. These checks are unchanged:
  - the one-commit range and one-parent check at `run.dart:1649-1669`
  - the archive and spec path checks at `run.dart:1697-1758`
  - the rule at `changes.dart:95` that a marked local merge needs two or more parents

  The new release requirement keeps "at least two parents" for every marked commit. The "Merge marker on a commit with one parent" scenario pins it.
- **The writers stay compatible.** `fit_subject.dart:106-112,141-146` always writes the role trailer next to `Specwright-Change` for archive and merge, so the stricter readers do not reject commits that Specwright writes itself.
- **No new trust is created.** The design says plainly that it does not authenticate commits (`## Risks / Trade-offs`). Carryover still needs a local review record keyed by head (ADR 0007, `run.dart:1588-1591`). That is consistent with treating history from an untrusted clone as input only.

### Moderate

1. **ADR 0050 governs this change but is not listed in the ADRs section.** `docs/adr/0050-workflow-conventions-keep-git-evidence.md:14-15` defines the rules this change refines:
   - `Specwright-Archive` and `Specwright-Merge` are archive and local-merge evidence.
   - "Readers keep accepting legacy evidence when a custom marker is absent."
   - The archive-only range and path checks and the merge topology checks are kept.

   `## ADRs` lists only 0003 and 0007. The change now fixes "custom marker" to mean any of `Specwright-Change`, `Specwright-Archive` or `Specwright-Merge`, not just the reader's own role trailer. That reading is consistent with 0050, but the design never states it. A later change that reads 0050 narrowly could bring the bypass back. No new ADR is needed, but 0050 must be cited, together with the reading the design adopts.

   **Confirmed fixed.** `design.md:95` now contains Required Change 1 word for word. The quoted phrase "custom marker is absent" and the range, path and merge-topology checks match `0050-workflow-conventions-keep-git-evidence.md:14-15`.

2. **Two claims are not backed by their citations.**
   - D1 Rejected says "Default messages can have identity trailers without any role marker" and cites `cli/lib/src/commit/fit_subject.dart:95-128,141-146`. Those lines show where role trailers are written, and that default-mode messages get none. They do not show any identity trailer. The identity trailers (`Co-authored-by`) come from the commit instructions and are carried through by `fit_subject`. The evidence is `evals/git-workflow/test_fit_subject.py:69-87`. The claim is true, so it is not Critical. But D1's rejected alternative depends on it, and the citation does not show it.
   - `## Failure & Visibility` says "`gate` reports `missing` if no current record exists" with no citation or Assumptions entry. The code supports it (`run.dart:1080-1093`), but the design needs to cite it.

   **Confirmed fixed.**
   - `design.md:27` now contains Required Change 2 word for word. `fit_subject.dart:95-128` adds role trailers only when `templatePrefix` is set, and `fit_subject.dart:141-146` adds `Specwright-Archive` only when an archive subject is shortened. `test_fit_subject.py:69,77,82,87` carries `Co-authored-by: A <a@example.com>` through.
   - `design.md:68` now contains Required Change 3 word for word. `run.dart:1080-1093` returns `'status': 'missing'` when `_findRecord` finds no record.

### Suggestions

1. In both "identity attribution" scenarios, name a concrete trailer, such as `Co-authored-by: A <a@example.com>`, instead of "only identity trailers". The requirement's condition is the absence of the three markers, so this changes no behaviour, but it gives the tests one obvious fixture.
2. The release requirement says "Any `Specwright-Change` trailer SHALL be single and agree", but `specs/releases/spec.md` has no failure scenario for a `Specwright-Change` that disagrees or repeats on an otherwise valid `Specwright-Merge` commit. This behaviour already exists (`changes.dart:99`). A scenario would pin it alongside the new negative cases. Optional.
3. Neither spec says what happens to a trailer for the *other* role, for example an archive commit with `Specwright-Archive: fix-export` and `Specwright-Merge: other`. Under D1 it qualifies, and given the threat model there is no concrete harm. If this is intended, one sentence in D1 would prevent an implementer from adding a check by accident. Optional.
4. The release `-z` record grows from 5 to 6 fields (`changes.dart:59,70,78`). The arity checks have to change at the same time as the format string. This is an implementation detail and needs no design change.
5. The wording of Required Change 2 is slightly loose. Its citation says "default task and archive messages", but the task-side fixture at `test_fit_subject.py:65-78` is a group commit with a custom `subject_format`, not a default task. The claim D1 depends on is still supported: the input at `test_fit_subject.py:82` is a default-format archive message whose only trailer is `Co-authored-by`. This does not block anything. If someone edits this text later, "default archive and custom group messages" would match the fixtures. Optional.

## Verdict

VERDICT: APPROVE_WITH_CHANGES

## Required Changes

1. **Confirmed.** In `design.md` `## ADRs`, replace the "In force, constraining this change" line with:
   `- **In force, constraining this change:** 0003 for Git evidence, 0007 for machine-local review records, and 0050 for trailer evidence. This change reads 0050's "custom marker is absent" as none of \`Specwright-Change\`, \`Specwright-Archive\` or \`Specwright-Merge\` being present, and keeps its range, path and merge-topology checks.`
   This is present at `design.md:95`.
2. **Confirmed.** In `design.md` D1 **Rejected**, replace the citation `` (`cli/lib/src/commit/fit_subject.dart:95-128,141-146`) `` with `` (`cli/lib/src/commit/fit_subject.dart:95-128,141-146` writes no role trailer in default mode; `evals/git-workflow/test_fit_subject.py:69-87` shows `Co-authored-by` kept on default task and archive messages) ``.
   This is present at `design.md:27`.
3. **Confirmed.** In `design.md` `## Failure & Visibility`, in the Pre-ship row's "Who finds out" cell, append the citation `` (`cli/lib/src/review/run.dart:1080-1093`) `` after "`gate` reports `missing` if no current record exists".
   This is present at `design.md:68`.

CHANGES_APPLIED: yes

## Rebuttals

None.

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Miwic2NvcGVfcm91bmQiOjIsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkNpdGVkIEFEUiAwMDUwLCBpZGVudGl0eS10cmFpbGVyIGZpeHR1cmUsIGFuZCBnYXRlIG1pc3NpbmcgcmVzcG9uc2UuIn1dfQ== -->

## Review progress

- Validated round: 2 (scope round 2)
- Repairs before round 2: "Cited ADR 0050, identity-trailer fixture, and gate missing response."
