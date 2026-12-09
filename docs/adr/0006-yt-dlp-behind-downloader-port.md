# 0006. yt-dlp as a library behind a `Downloader` port

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

Downloading needs a tool that supports many sites, merges audio and video, and reports progress. yt-dlp is the de facto standard, but sites change often and it breaks regularly until it is updated. Tests must not depend on the internet.

## Decision

- We define a **`Downloader` port** in the application layer:
  `download(url, target_dir, on_progress, cancel_token) -> DownloadResult(file, thumbnail, metadata)`.
- The production adapter **`YtDlpDownloader`** uses the `yt_dlp` **Python package in-process**. It is configured to output a single MP4-compatible file (`bv*+ba/b`, merged with ffmpeg), write the thumbnail, and use a filename template based on the video's UUID (never on its title).
- All other code depends only on the port. Unit and integration tests use **`FakeDownloader`**, which writes a tiny sample file and emits scripted progress.
- The real adapter is covered by a **contract test** that runs **nightly**, not on PRs.
- yt-dlp is pinned in `uv.lock` and updated by Dependabot **daily**.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **yt-dlp library in-process** | Progress hooks and metadata as Python objects; real exceptions; one image | yt-dlp runs in our process (mitigated: it runs in a worker thread; failures are caught per job) |
| yt-dlp CLI as a subprocess | Isolation; easy to kill | Parsing stdout for progress is brittle; JSON output must be reassembled |
| Separate yt-dlp Docker image or sidecar | Updated independently | Two containers, a shared volume and remote control; complexity a household app doesn't need |
| Write our own downloader | No dependency | Unrealistic; sites change constantly |

## Consequences

- The runtime image contains ffmpeg.
- Cancellation is cooperative: the progress hook checks the cancel token and raises.
- Errors are mapped to user-readable categories (`unsupported_url`, `unavailable`, `network`, `disk_full`, `unknown`).
- If yt-dlp ever becomes unsuitable, only the adapter changes.
