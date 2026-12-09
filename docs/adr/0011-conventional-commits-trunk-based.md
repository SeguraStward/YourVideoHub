# 0011. Conventional Commits and trunk-based flow

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

The history should read as a story of the project. It also drives versioning and the changelog.

## Decision

- **Trunk-based development:** `main` is always releasable. Work happens on short-lived branches named `<type>/<short-topic>` (for example, `feat/add-video-embed`), merged by PR with **squash merge**.
- **Conventional Commits 1.0** for every commit and every PR title:
  `type(scope): imperative summary`. The types are `feat`, `fix`, `test`, `refactor`, `docs`, `build`, `ci`, `chore`, `perf` and `style`. The scopes are `api`, `domain`, `worker`, `web`, `player`, `db`, `docker`, `ci` and `docs`.
- Breaking changes use `!` or a `BREAKING CHANGE:` footer.
- **Semantic Versioning.** Versions are `0.x` until v1 is feature-complete. Tags are `vX.Y.Z`.
- Commit messages are checked by a `commit-msg` hook (pre-commit) and the PR title is checked in CI.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **Trunk-based + Conventional Commits** | Small PRs; automated changelog; clean history | Needs feature flags for long work (rare here) |
| GitFlow | Explicit release branches | Heavy for a single deployable; long-lived branches drift |
| Free-form messages | No friction | Unreadable history; manual changelog |

## Consequences

- See [CONTRIBUTING.md](../../CONTRIBUTING.md) for the day-to-day workflow.
