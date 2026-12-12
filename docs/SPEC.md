# YourVideoHub: Specification

| | |
|---|---|
| Status | Draft v0.1 |
| Last updated | 2026-12-08 |
| Scope | v1.0.0 |

Terms in *italics* are defined in the [Glossary](GLOSSARY.md). Architectural choices are justified in the [ADRs](adr/README.md).

---

## 1. Problem

Watching a specific video on a public platform exposes you to recommendations, comments, autoplay and home feeds designed to keep you there. People who want to *learn from* or *enjoy* a chosen set of videos have no calm place to do it, keep track of where they stopped, or take notes.

## 2. Goals

1. Watch a chosen video with **no algorithmic content** around it.
2. Keep a **personal library** of videos you added on purpose.
3. **Resume** every video where you left off.
4. Take **timestamped notes** while watching.
5. Optionally **download** a video to watch it offline from your own disk.
6. **Easy to self-host**: one container, one data folder.

## 3. Non-goals (v1)

- Public hosting or multi-tenant SaaS.
- User accounts or per-person libraries. v1 has **one household, one library** (see the future work section).
- Discovery, recommendations, or social features of any kind.
- Transcoding or adaptive bitrate streaming. Downloaded files are served as-is.
- Mobile native apps. The web UI is responsive instead.
- Playlists and channel subscriptions (future work).

## 4. Users and context

- **Household member:** anyone with network access to the instance. Trusted.
- **Operator:** the person who runs the container. Usually also a household member.
- Runs on a home server, NAS or laptop. LAN access, optionally exposed through a reverse proxy. If it is exposed, the *household password* (M7) must be enabled.

## 5. User stories and acceptance criteria

Each story maps to a milestone (section 11). The acceptance criteria become tests.

### US-1 Add a video to watch online (M2)
*As a household member, I paste a link and choose "Watch online", so that it appears in my library without downloading anything.*
- Given a valid YouTube URL (`youtube.com/watch?v=`, `youtu.be/`, `youtube.com/shorts/`, `m.youtube.com`), the video is created with *playback mode* `embedded` and its title, channel and thumbnail filled in.
- Different URL forms of the same video are treated as the same video. Adding it twice returns **409** and points to the existing video.
- A URL that is not http(s), or that is malformed, returns **422** with a readable message.
- In v1, a non-YouTube URL cannot be *embedded*. The UI offers *Download* instead.

### US-2 Browse the library (M2)
- The library shows every video as a card with thumbnail, title, channel, duration (when known), a progress bar and a mode badge (*Online* / *Offline*).
- A **Continue watching** row shows started but unfinished videos, most recent first.
- The default order is most recently added.

### US-3 Watch with no distractions (M3)
- The *Watch page* shows only the player, the title, the channel and the notes panel. There's no related content from YourVideoHub.
- The embedded player uses `youtube-nocookie.com` with `rel=0` and no autoplay of other videos.
- When an embedded video **ends**, YourVideoHub **unmounts** the player and shows its own "Finished" screen with *Back to library* and *Replay*. YouTube's end screen of suggestions is never shown. This is done by removing the player, not by covering it (ADR-0005).
- If the video cannot be embedded (player errors 100/101/150: embedding disabled, removed or private), the page says it can't be played here and links to it on YouTube. From M5 it also offers *Download*. YouTube uses `150` for several of these cases, so the message doesn't blame the owner.

### US-4 Resume where I left off (M3)
- While playing, the client saves the position every **10 s**, on pause, on seek (reported by the player as *buffering*), when leaving the watch page, and on page hide (`visibilitychange` / `pagehide`). Saves that may outlive the page use `fetch` with `keepalive`, which works like `sendBeacon` but can send the `PUT`.
- Nothing is saved until playback has started (opening a video is not watching it), or while the player reports a duration of 0.
- Opening a video with saved progress starts at that position. If the position is within the last 5 s or at ≥ 95 % of the duration, playback restarts from 0.
- At ≥ 95 % the video is marked *completed* and leaves *Continue watching*.
- This works the same way for `embedded` and `local` playback.

### US-5 Timestamped notes (M4)
- I can add a note while watching. It captures the current position by default, and I can clear the timestamp to make it a general note.
  - The position is captured when I start writing (the note box gets focus), not when I save. That is the moment I meant.
  - A cleared timestamp can be set again to the current position. With no player on screen (the video ended or can't play), a new note is a general note.
- Notes are listed in timestamp order. General notes come first. Notes at the same second keep the order they were written.
- Clicking a note's timestamp seeks the player there and plays. If the player is gone (the *Finished* screen), a new one starts at that time.
- Notes can be edited and deleted. Body: plain text, 1–10 000 characters, surrounding spaces trimmed, line breaks kept.
  - Deleting asks for a second click to confirm.
  - If a save fails, the text stays in the box and the reason is shown.
- Keyboard:
  - `n` focuses the note box and pauses the player. It is ignored while typing in a field or with Ctrl, Cmd or Alt held.
  - `Esc` returns to the player, and resumes the video only if `n` paused it. In the edit box, `Esc` cancels the edit.
  - `Ctrl+Enter` (or `Cmd+Enter`) saves the note. `Enter` starts a new line.
  - Limitation: while focus is inside the YouTube player, the browser sends keys to YouTube's iframe, so `n` works again once you click on the page.

### US-6 Download a video (M5)
- When adding, I can choose *Download*. The video is created at once with status `pending` and a *download job* is queued.
- An existing `embedded` video has a *Download for offline* action.
- The Downloads page shows each job's status, percentage, speed and ETA, updated live (polling every 1 s in v1).
- A failed job shows the reason and can be **retried**. A queued or running job can be **cancelled**.
- Jobs survive a container restart: running jobs are reset to `queued` at startup.
- Downloads run **one at a time** by default (configurable).

### US-7 Watch downloaded videos (M6)
- A video with a *local file* plays from disk with the HTML5 `<video>` element. Seeking works through HTTP **Range** requests (206 Partial Content).
- The thumbnail is stored locally, so the library works fully offline.
- If a video has both a local file and an embed source, the local file is preferred.

### US-8 Search and housekeeping (M7)
- Search by title or channel, case- and accent-insensitive, results as you type (debounced 250 ms).
- Deleting a video removes its notes, progress, jobs and local files, after a confirmation step.
- Optional **household password** (`YVH_PASSWORD`): when set, all `/api` routes except `/api/health` require a session cookie obtained by logging in.

## 6. Functional design

### 6.1 Domain model

```mermaid
erDiagram
    VIDEO ||--o| WATCH_PROGRESS : has
    VIDEO ||--o{ NOTE : has
    VIDEO ||--o{ DOWNLOAD_JOB : has
    VIDEO {
        uuid id PK
        string source_url
        string provider "youtube | generic"
        string external_id "e.g. YouTube video id"
        string title
        string channel
        int duration_seconds "nullable"
        string thumbnail_url "nullable"
        string local_file "nullable, relative to media dir"
        string local_thumbnail "nullable"
        string status "ready | pending | failed"
        datetime created_at
    }
    WATCH_PROGRESS {
        uuid video_id PK
        float position_seconds
        float duration_seconds
        bool completed
        datetime updated_at
    }
    NOTE {
        uuid id PK
        uuid video_id FK
        float timestamp_seconds "nullable"
        text body
        datetime created_at
        datetime updated_at
    }
    DOWNLOAD_JOB {
        uuid id PK
        uuid video_id FK
        string state
        float progress_pct
        string error "nullable"
        int attempts
        datetime created_at
        datetime updated_at
    }
```

- **Playback mode** is *derived*, not stored: `local` if `local_file` is set, `embedded` if the provider supports embedding, otherwise `unavailable`.
- Uniqueness: `(provider, external_id)` is unique for providers that have ids. Otherwise `source_url` is unique after normalization.

### 6.2 Download job state machine

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running: worker picks job
    queued --> cancelled: user cancels
    running --> succeeded: file + metadata saved
    running --> failed: error
    running --> cancelled: user cancels
    running --> queued: app restart (recovery)
    failed --> queued: user retries
    succeeded --> [*]
    cancelled --> [*]
```

Invalid transitions raise a domain error. This state machine is the first thing built test-first in M5.

### 6.3 REST API (prefix `/api`, JSON)

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/health` | Liveness, version, DB reachable | 200 |
| POST | `/videos` | `{url, mode: "embed"\|"download"}` | 201 (+ `Location`); 409 duplicate; 422 invalid |
| GET | `/videos` | `?q=&filter=continue\|completed\|offline&cursor=` | 200 page |
| GET | `/videos/{id}` | Detail including progress | 200; 404 |
| DELETE | `/videos/{id}` | Delete video and its data and files | 204 |
| POST | `/videos/{id}/download` | Queue a download for an existing video | 202 job |
| GET | `/videos/{id}/stream` | Local file, supports `Range` | 200/206; 404; 416 |
| GET | `/videos/{id}/thumbnail` | Local thumbnail | 200; 404 |
| PUT | `/videos/{id}/progress` | `{position_seconds, duration_seconds}` | 204 |
| GET | `/videos/{id}/notes` | List notes in US-5 order | 200; 404 |
| POST | `/videos/{id}/notes` | `{body, timestamp_seconds?}` | 201; 404; 422 |
| PATCH | `/notes/{id}` | Edit: only the fields sent change; `"timestamp_seconds": null` makes it a general note | 200; 404; 422 |
| DELETE | `/notes/{id}` | Delete | 204; 404 |
| GET | `/downloads` | List jobs (`?state=`) | 200 |
| POST | `/downloads/{id}/cancel` | Cancel | 202 |
| POST | `/downloads/{id}/retry` | Retry a failed job | 202 |
| POST | `/session` / DELETE `/session` | Log in / out (only when a password is set) | 204 |

- Errors use **RFC 9457 Problem Details** (`application/problem+json`) with a stable `code` field (`invalid_url`, `unsupported_provider`, `video_unavailable`, `duplicate_video`, `provider_unreachable`, `video_not_found`, `note_not_found`, `invalid_note`, `validation_error`, `database_unreachable`) that the UI switches on.
- The OpenAPI schema produced by FastAPI is the contract. The frontend's TypeScript types are **generated** from it, and CI fails if they are stale.

### 6.4 Frontend routes

| Route | Screen |
|---|---|
| `/` | Library: *Add video* field at the top, *Continue watching* row, search, grid |
| `/watch/:id` | Watch page: player, title and channel, notes panel, *Download for offline* action |
| `/downloads` | Downloads: jobs with live progress, cancel and retry |
| `/login` | Only when a household password is set |

Design principle: **calm UI**. No infinite scroll of other content, no counters or badges that pull your attention, and the watch page has a dark theme.

## 7. Architecture

Hexagonal, also called ports and adapters. The domain does not import frameworks.

```
backend/app/
  domain/          entities, value objects, state machine, domain errors (pure Python)
  application/     use cases (AddVideo, SaveProgress, QueueDownload, ...) + ports (interfaces)
  adapters/
    persistence/   SQLAlchemy repositories, Alembic migrations
    youtube/       URL parsing, oEmbed metadata
    ytdlp/         Downloader implementation
    files/         media storage (paths, deletion, thumbnails)
  api/             FastAPI routers, schemas, error mapping, auth dependency
  worker/          download worker loop
  main.py          composition root (wires adapters into use cases)
frontend/src/
  api/             generated OpenAPI types + thin fetch client
  features/        library/, watch/, notes/, downloads/ (component + hooks + tests)
  players/         Player interface with YouTubePlayer and LocalPlayer implementations
```

**Ports** (backend): `VideoRepository`, `NoteRepository`, `JobRepository`, `MetadataFetcher`, `Downloader`, `MediaStorage`, `Clock`. Every port has an in-memory **fake** used by unit tests.

**Player abstraction** (frontend): both players implement `{ play, pause, seekTo, getCurrentTime, getDuration, destroy }` and report `onStateChange` / `onError` events given at creation, so progress and notes logic is written once (`frontend/src/features/player/`).

**Deployment:** one Docker image. FastAPI serves the API and the built SPA as static files. Volume: `/data` (holds `yourvideohub.db` and `media/`).

## 8. Non-functional requirements

| Area | Requirement |
|---|---|
| Performance | Library of 5 000 videos: `GET /videos` p95 < 100 ms on a Raspberry Pi 4 class device |
| Reliability | No data loss on container restart; jobs recover; SQLite in WAL mode |
| Security | Server only fetches `http(s)` URLs; the stream endpoint resolves files **by id only** (no paths from the client, which prevents path traversal); the password is hashed (argon2) and the cookie is `HttpOnly` + `SameSite=Lax`; a CSP restricts frames to `youtube-nocookie.com`; the container runs as a non-root user |
| Privacy | No telemetry. Embedded videos use the privacy-enhanced (nocookie) domain |
| Accessibility | WCAG 2.2 AA: keyboard navigable, visible focus, labelled controls, axe checks in E2E |
| Observability | Structured JSON logs; request id per request; `/api/health` |
| Portability | Images for `linux/amd64` and `linux/arm64` |
| Configuration | Environment variables only (`YVH_DATA_DIR`, `YVH_PASSWORD`, `YVH_MAX_CONCURRENT_DOWNLOADS`, `YVH_LOG_LEVEL`, `YVH_METADATA_PROVIDER` = `oembed` or `fake` for E2E) |

## 9. Quality strategy

See [ADR-0009](adr/0009-testing-strategy-tdd.md).

| Level | Tool | Runs | Scope |
|---|---|---|---|
| Unit | pytest / Vitest | every PR | domain, use cases with fakes, hooks, components |
| Integration | pytest + httpx + real SQLite | every PR | API routes and repositories end to end inside the backend |
| Contract | pytest | **nightly** | the real yt-dlp and oEmbed adapters against the live internet |
| E2E | Playwright | every PR (against the Docker image) | add, watch, resume, note; a download with the fake downloader |

- Coverage gate: **90 %** on `domain/` and `application/`, 80 % overall. Coverage is a signal, not a target.
- Static checks: ruff (lint + format), mypy `--strict`, ESLint, Prettier, `tsc --noEmit`, hadolint, actionlint.

## 10. CI/CD

See [ADR-0010](adr/0010-ci-cd-github-actions-ghcr.md).

- **`ci.yml`** (PR and push to `main`): backend lint, typecheck and tests; frontend lint, typecheck and tests; OpenAPI types up to date; Docker build; Playwright E2E against the built image. All jobs must pass to merge.
- **`release.yml`** (push to `main` and tags `v*`): multi-arch image pushed to `ghcr.io/<owner>/yourvideohub` with tags `main`, `sha-<short>` and semver on tags.
- **`nightly.yml`**: contract tests plus a check for new yt-dlp releases.
- **Dependabot**: pip, npm, GitHub Actions, Docker, weekly. yt-dlp daily.
- Branch protection on `main`: PR required, CI green, linear history (squash merge).

## 11. Milestones

Each milestone is delivered as one or more PRs of small, Conventional Commits.

| # | Milestone | Done when |
|---|---|---|
| M0 | Foundation | Spec, glossary, ADRs, README, license, contributing guide are merged |
| M1 | Walking skeleton | `GET /api/health` is shown by the React app; CI is green; the image is on GHCR; `docker compose up` works |
| M2 | Library (embedded) | US-1 and US-2 pass |
| M3 | Player and progress | US-3 and US-4 pass |
| M4 | Notes | US-5 passes |
| M5 | Downloads | US-6 passes with the fake downloader, plus the real yt-dlp adapter with a contract test |
| M6 | Local playback | US-7 passes, including Range tests |
| M7 | Quality of life | US-8 passes |
| M8 | v1.0.0 | Changelog, backup and restore docs, tagged release |

## 12. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| yt-dlp breaks when sites change | Downloads fail | Adapter boundary, nightly contract test, daily Dependabot, clear error messages |
| YouTube changes embed behaviour or terms | Embedded mode degrades | Player behind an interface; *Download* is the fallback; don't depend on undocumented parameters |
| Legal exposure of downloading | User risk | Self-hosted only, explicit README notice, *Watch online* is the default |
| SQLite write contention | Slow saves while downloading | WAL mode, short transactions, throttled progress writes; switch criteria in ADR-0003 |
| Large media fills the disk | Failed downloads | Check free space before a job starts (M5); show disk usage (future) |

## 13. Future work (not v1)

Multiple profiles, playlists and collections, channel subscriptions with manual "fetch new", subtitles, Server-Sent Events instead of polling, browser extension "Send to YourVideoHub", Vimeo embed provider, PWA offline shell, export of notes to Markdown.
