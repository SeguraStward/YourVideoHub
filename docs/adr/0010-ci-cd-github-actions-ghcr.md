# 0010. CI/CD with GitHub Actions and GHCR

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

The repository is public on GitHub. We want every change verified automatically from the first feature, and a ready-to-run image for operators.

## Decision

- **GitHub Actions** with three workflows:
  - `ci.yml` (pull requests and pushes to `main`): backend lint, types and tests with coverage; frontend lint, types and tests; OpenAPI types up to date; `actionlint` and `hadolint`; Docker build; Playwright E2E against the built image.
  - `release.yml` (push to `main` and `v*` tags): builds multi-arch images with Buildx and pushes them to **GitHub Container Registry** (`ghcr.io/<owner>/yourvideohub`) with the tags `main`, `sha-<short>` and `X.Y.Z` / `X.Y` / `latest` for releases. Signed with build provenance attestation.
  - `nightly.yml`: contract tests against real providers. A failure opens or updates an issue.
- **Dependabot** for `pip`/uv, `npm`, `github-actions` and `docker`.
- **Branch protection** on `main`: PR required, all CI checks required, squash merge only, linear history.
- Actions are pinned to a full commit SHA. Workflow permissions are least-privilege (`contents: read` by default, `packages: write` only in release).
- **Continuous delivery, not deployment:** the image is published automatically, and operators decide when to pull it.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **GitHub Actions + GHCR** | Native to the repo host; free for public repos; registry permissions tied to the repo | Lock-in to GitHub |
| GitLab CI | Excellent pipelines | The repo is on GitHub |
| Docker Hub | Most familiar registry | Pull rate limits; separate credentials |

## Consequences

- CI exists **before** the first feature (milestone M1). No feature is merged without a green pipeline.
- Release notes come from Conventional Commits (ADR-0011).
