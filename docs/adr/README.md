# Architecture Decision Records

We record every significant decision as an ADR, using the format by Michael Nygard. An ADR is **immutable once accepted**. To change a decision, write a new ADR that *supersedes* the old one, and update the old one's status.

## Process

1. Copy [`0000-template.md`](0000-template.md) to `NNNN-short-title.md`, using the next number.
2. Open a PR with status **Proposed**.
3. When it is merged, set the status to **Accepted**.

## Index

| # | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-backend-fastapi.md) | Backend: Python + FastAPI | Accepted |
| [0003](0003-database-sqlite.md) | Database: SQLite, behind SQLAlchemy | Accepted |
| [0004](0004-frontend-react.md) | Frontend: React + TypeScript + Vite | Accepted |
| [0005](0005-two-playback-modes.md) | Two playback modes: embedded and local | Accepted |
| [0006](0006-yt-dlp-behind-downloader-port.md) | yt-dlp as a library behind a `Downloader` port | Accepted |
| [0007](0007-in-process-job-worker.md) | In-process job worker with a persistent queue | Accepted |
| [0008](0008-monorepo-single-image.md) | Monorepo and single Docker image | Accepted |
| [0009](0009-testing-strategy-tdd.md) | Testing strategy and TDD | Accepted |
| [0010](0010-ci-cd-github-actions-ghcr.md) | CI/CD with GitHub Actions and GHCR | Accepted |
| [0011](0011-conventional-commits-trunk-based.md) | Conventional Commits and trunk-based flow | Accepted |
