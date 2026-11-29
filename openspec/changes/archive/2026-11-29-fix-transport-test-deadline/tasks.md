# Tasks

## Test map

No spec deltas. These tests continue to cover the native workflow integration requirement in `pr-script-runtime`.

## Design gate

Round 5 returned `APPROVE_WITH_CHANGES` without critical findings. The owner directed: “build them in, no more design rounds.” Apply is authorized on that basis; `review.md` retains the reviewer’s unconfirmed verdict. Pre-ship review is still required.

## 1. Transport deadlines

- [x] 1.1 Record the existing red Windows eval: job `141384436141` exited 3 with `deadline_exceeded: gh auth` before the intended Git read. Do not rerun the time-based failure.
- [x] 1.2 Drive the two Git deadlines after readiness and verify ordered credential evidence, the structured result, and peer closure. Require both Git and jj local calls to reach their own readiness point with no active deadline and return success. Carry C1–C6 into the test support, including guard-zone separation, queued-peer rejection, and teardown without POSIX markers. Run the affected transport cases and the suite map.

## Workflow follow-up

- Complete pre-ship review, open the PR, and watch CI and both requested reviewers.
- Archive on the PR branch, verify CI on the archive head, and leave merge to the owner.
