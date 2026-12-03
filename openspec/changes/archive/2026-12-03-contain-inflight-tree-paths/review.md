# Confirmation of Required Changes: contain-inflight-tree-paths

I checked this against `openspec/changes/contain-inflight-tree-paths/design.md`, D1 (line 26) and its summary row (line 37). I made no changes to the checkout.

## Required Change 1: the containment comparison (M1): **Present**

- **Old text removed:** The sentence "Resolve the candidate against the scratch OpenSpec root… using the existing path helpers (`text.dart:38-73`). Do not follow links within that root." is no longer in D1.
- **Both sides resolved the same way:** D1 now says "Resolve the scratch OpenSpec root once with `resolvePosix` before the listing loop, and resolve each candidate the same way (`cli/lib/src/update/text.dart:38-58`)." This removes the macOS `/var` and Windows 8.3 short-name mismatch.
- **Strict descendant check named:** D1 says "Require `p.isWithin(resolvedRoot, resolvedCandidate)`; equality is refused." That is the same meaning as the requested wording.
- **Links (wording differs, intent met):** The review asked for "the candidate's tail is folded as text and no link inside the root is followed." D1 instead says "existing links below the root are rejected, including dangling links." It also keeps the statement that no branch path exists below the root before preflight finishes. Rejecting links meets the requirement that no link is followed, and it is at least as strict as the requested text.
- **Summary row:** "Preflight every destination against the resolved root…" matches.

## Required Change 2: Windows reserved names and forbidden characters (M2): **Present**

- **Full device set:** D1 lists `CON`, `PRN`, `AUX`, `NUL`, `CONIN$`, `CONOUT$`, `COM0`–`COM9`, `COM¹`–`COM³`, `LPT0`–`LPT9` and `LPT¹`–`LPT³`, matched case-insensitively.
- **How the stem is found:** Matching uses "the stem before the first period, with trailing spaces removed," so space-padded forms such as `NUL .md` are caught. D1 doesn't say that a name with no period uses the whole name as the stem, but that is the natural reading.
- **Fixed forbidden-character set:** `<`, `>`, `"`, `|`, `?`, `*` and U+0000–U+001F, alongside the existing rules for backslashes, colons, and trailing periods or spaces.
- **Where it was placed:** The rules were worked into the D1 Choice sentence rather than added as a separate sentence after "…and other forbidden characters." The open-ended phrase "other forbidden characters" is gone, which was the goal.
- **Summary row:** "…and reject Windows device aliases" matches.

## Result

Both Required Changes are in D1, and the summary row agrees with them. Change 1 handles links slightly differently from the requested wording, but the outcome is the same and no further edit is needed.

VERDICT: APPROVE_WITH_CHANGES
CHANGES_APPLIED: yes

<!-- specwright-design-progress -->
<!-- eyJ2ZXJzaW9uIjoxLCJyb3VuZCI6Miwic2NvcGVfcm91bmQiOjIsImV4dGVuZGVkIjpmYWxzZSwibG9nIjpbeyJyb3VuZCI6MiwicmVwYWlycyI6IkQxIHJlc29sdmVzIHRoZSByb290IGFuZCBjYW5kaWRhdGUsIHJlcXVpcmVzIHN0cmljdCBjb250YWlubWVudCwgcmVqZWN0cyBleGlzdGluZyBsaW5rcyBhbmQgc3BlbGxzIG91dCBXaW5kb3dzIHJlc2VydmVkLW5hbWUgbWF0Y2hpbmcuIn1dfQ== -->

## Review progress

- Validated round: 2 (scope round 2)
- Repairs before round 2: "D1 resolves the root and candidate, requires strict containment, rejects existing links and spells out Windows reserved-name matching."
