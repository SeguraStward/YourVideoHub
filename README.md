# YourVideoHub

[![CI](https://github.com/SeguraStward/YourVideoHub/actions/workflows/ci.yml/badge.svg)](https://github.com/SeguraStward/YourVideoHub/actions/workflows/ci.yml)

> Your videos, without the noise. A self-hosted, distraction-free video library.

YourVideoHub is a small web app you run at home. Paste a video link and choose one of two options:

- **Watch online:** the video plays inside YourVideoHub's own interface. There's no recommendations sidebar, no comments, no autoplay rabbit hole, and no home feed.
- **Download:** the video is saved to your own disk and streamed from there, so it plays offline.

Either way, YourVideoHub remembers **where you stopped** and lets you write **timestamped notes** that jump you back to that moment.

> **Status: early development.** *Watch online* works: add YouTube links, watch them without distractions and resume where you stopped. Notes and downloads are next. The project is being built in public, one step at a time: specification first, then ADRs, CI/CD and test-driven features. Follow the [roadmap](#roadmap).

---

## Why

Video platforms are built to keep you watching *their* next video. YourVideoHub is built so you can watch *your* video and then leave. You curate a library on purpose, and nothing else gets in.

## Features (planned for v1)

| Feature | Description |
|---|---|
| Paste a link | Add a video by URL and choose *Watch online* or *Download* |
| Distraction-free player | Embedded or local playback with no recommendations or end-screen suggestions |
| Resume where you left off | Watch progress is saved automatically for every video |
| Timestamped notes | Write notes while watching (press `n`); click one to seek to that moment |
| Offline library | Downloaded videos are stored locally and stream with seeking support |
| Search | Find videos by title or channel |
| Single container | One Docker image; your data lives in one mounted folder |

## How it works

```mermaid
flowchart LR
    U[Browser<br/>React SPA] -->|REST /api| A[FastAPI]
    A --> DB[(SQLite)]
    A --> W[Download worker]
    W -->|yt-dlp + ffmpeg| FS[(Media folder)]
    A -->|Range requests| FS
    U -.->|Watch online| YT[YouTube embedded player]
```

| Layer | Technology | Decision |
|---|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Alembic | [ADR-0002](docs/adr/0002-backend-fastapi.md) |
| Database | SQLite (WAL mode) | [ADR-0003](docs/adr/0003-database-sqlite.md) |
| Frontend | React, TypeScript, Vite | [ADR-0004](docs/adr/0004-frontend-react.md) |
| Playback | YouTube IFrame Player API or local `<video>` | [ADR-0005](docs/adr/0005-two-playback-modes.md) |
| Downloads | yt-dlp (as a library) behind a port | [ADR-0006](docs/adr/0006-yt-dlp-behind-downloader-port.md) |
| Jobs | In-process worker with a persistent job table | [ADR-0007](docs/adr/0007-in-process-job-worker.md) |
| Delivery | GitHub Actions publishing to GHCR, Docker Compose | [ADR-0010](docs/adr/0010-ci-cd-github-actions-ghcr.md) |

## Quick start

```bash
curl -O https://raw.githubusercontent.com/SeguraStward/YourVideoHub/main/compose.yaml
docker compose up -d
```

Then open http://localhost:8000. Your library is stored in the `yvh-data` Docker volume.

> Prefer a folder on the host (`-v ./data:/data`)? The container runs as user `10001`, so give it the folder first: `mkdir data && sudo chown 10001:10001 data`.

Images are published to `ghcr.io/segurastward/yourvideohub` for `linux/amd64` and `linux/arm64`: `main` follows the latest green commit, and version tags (`1.2.3`) arrive with releases.

### Logs and troubleshooting

```bash
docker compose logs -f yourvideohub
```

Logs are JSON, one event per line. Every request has an id, returned in the `X-Request-ID` response header and shown in error messages. Search the logs for that id to see what happened. Set `YVH_LOG_LEVEL=debug` for more detail.

## Development

Requirements: [uv](https://docs.astral.sh/uv/) (it installs Python 3.13 for you), Node 22.22+ with pnpm (`corepack enable`), Docker, and [pre-commit](https://pre-commit.com/).

```bash
pre-commit install            # lint, format and commit-message checks on every commit

# Backend: http://localhost:8000/api/docs
cd backend
uv sync
uv run uvicorn app.main:create_app --factory --reload

# Frontend: http://localhost:5173 (proxies /api to the backend)
cd frontend
pnpm install
pnpm dev
```

| Task | Backend (`backend/`) | Frontend (`frontend/`) |
|---|---|---|
| Unit and integration tests | `uv run pytest --cov` | `pnpm test` (`pnpm test:watch` while doing TDD) |
| Lint and format | `uv run ruff check . && uv run ruff format .` | `pnpm lint && pnpm format` |
| Type check | `uv run mypy app tests` | `pnpm typecheck` |
| E2E (needs the app on :8000) | | `pnpm test:e2e` |

Full image locally: `docker compose up --build`.

## Documentation

- [Product & technical specification](docs/SPEC.md)
- [Glossary (ubiquitous language)](docs/GLOSSARY.md)
- [Architecture Decision Records](docs/adr/README.md)
- [Contributing guide](CONTRIBUTING.md)

## Roadmap

- [x] **M0:** Foundation: spec, ADRs, repo conventions
- [x] **M1:** Walking skeleton: `/health` from API to UI, CI pipeline, Docker image on GHCR
- [x] **M2:** Library: add a video by URL in *Watch online* mode, list videos
- [x] **M3:** Player: embedded player, watch progress, resume
- [x] **M4:** Notes: timestamped notes with click-to-seek
- [ ] **M5:** Downloads: job queue and the yt-dlp adapter
- [ ] **M6:** Local playback: streaming with Range requests, thumbnails
- [ ] **M7:** Quality of life: search, delete, optional household password
- [ ] **M8:** v1.0.0 release: changelog, backup and restore guide

## Responsible use

YourVideoHub is meant for **personal, private use** on your own hardware.

- *Watch online* uses the official YouTube embedded player and follows the YouTube API terms. YourVideoHub never hides or covers the player's own controls or branding.
- *Download* uses yt-dlp. Downloading content may violate a platform's Terms of Service or copyright law where you live. Only download content you have the right to download. You are responsible for how you use this feature.

YourVideoHub is not affiliated with YouTube or Google.

## License

[MIT](LICENSE)
