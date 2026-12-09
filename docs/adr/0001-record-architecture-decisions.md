# 0001. Record architecture decisions

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

YourVideoHub is built in public, step by step. Future contributors, and our future selves, need to know *why* the system looks the way it does, not only *what* it is.

## Decision

We will record architecturally significant decisions as ADRs in `docs/adr/`, following the format in [`0000-template.md`](0000-template.md). A decision is significant when it is expensive to reverse, or when it affects structure, dependencies, interfaces or quality attributes.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| ADRs in the repo | Versioned with the code, reviewed in PRs | Discipline needed to keep them current |
| Wiki / external docs | Easy to edit | Drifts from the code, not reviewed |
| No records | Zero effort | Decisions get re-argued, and the reasons are lost |

## Consequences

- Every PR that makes a significant decision includes an ADR.
- Accepted ADRs are not edited, only superseded.
