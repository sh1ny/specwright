# 0052. The operator approves the Antigravity executable

- Status: accepted
- Date: 2026-12-03
- Amends: 0048 (Antigravity reviewer opt-in), 0049 (operator route settings)

## Context

A repository can set `review.order`, but that setting does not establish who approved a reviewer executable. `agy` is optional and its isolation still has the limits in ADR 0048.

## Decision

- The operator approves `agy` by setting an absolute local `review.routes.agy.executable` in the YAML file named by `SPECWRIGHT_REVIEW_CONFIG`. The project can order the route but cannot approve an executable. A direct run needs the same approval.
- Refuse a path inside a reviewed workspace by name or after resolving links. Include the planning checkout and any materialized pre-ship tip. Refuse Windows batch files. Pin the resolved path before probing and use it for the rest of the invocation. Never look up `agy` on `PATH`.

**Rejected:** an operator boolean paired with a search for the CLI. The search would still decide which executable the operator had approved.

## Consequences

Existing `agy` reviewers need a one-time operator setting. Other routes, the default review order, and Antigravity's role as a host are unchanged. Reversal cost: medium, because this is an operator setting and an execution boundary.
