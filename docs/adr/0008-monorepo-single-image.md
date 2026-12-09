# 0008. Monorepo and single Docker image

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

The backend and the frontend change together: an API change usually means a UI change, and the API types are shared through OpenAPI generation. Home operators want a single thing to run.

## Decision

- **One repository**, with `backend/`, `frontend/`, `docs/` and `.github/` at the top level.
- **One multi-stage Dockerfile:**
  1. a `node` stage builds the SPA (`pnpm build`),
  2. a `python` stage installs dependencies with uv,
  3. a slim runtime stage holds Python, ffmpeg, the app and the SPA's `dist/`. It runs as a non-root user and exposes port `8000`.
- FastAPI serves `/api/*`, and serves the SPA for every other path (falling back to `index.html` for client-side routes).
- A `compose.yaml` at the root is used for local and home deployment, with one volume at `/data`.
- Images are built for `linux/amd64` and `linux/arm64`.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **Monorepo + single image** | Atomic cross-stack PRs; one artifact; same origin, so no CORS | Larger build context; CI must be path-aware for speed |
| Separate repositories | Independent release cadence | Version skew; two pipelines; contract drift |
| Separate frontend (nginx) and backend images | Each scales independently | Two containers for home users; CORS or a proxy setup |

## Consequences

- CI uses path filters so frontend-only changes skip backend jobs, and the reverse. The Docker build and E2E tests always run.
- During development, Vite's dev server proxies `/api` to `localhost:8000`.
