# Glossary

These are the words we use in code, tests, issues and the UI. If a term is not here, add it before using it. Code names are given in `backticks`.

| Term | Code | Meaning |
|---|---|---|
| **Library** | — | All videos the household has added. v1 has exactly one library. |
| **Video** | `Video` | One item in the library, identified by a UUID. It can be watched online, offline, or both. |
| **Source URL** | `source_url` | The link the user pasted, normalized (tracking parameters removed). |
| **Provider** | `Provider` | Where the video comes from: `youtube` or `generic` (any other site yt-dlp supports). |
| **External id** | `external_id` | The provider's id for the video (for example, the 11-character YouTube id). Used to detect duplicates. |
| **Playback mode** | `PlaybackMode` | *Derived*, never stored. `local` (has a local file), `embedded` (provider allows embedding), or `unavailable`. |
| **Watch online** | `mode: "embed"` | The user's choice when adding: create the video without downloading. Playback mode becomes `embedded`. |
| **Download** | `mode: "download"` | The user's choice when adding: create the video and queue a download job. |
| **Local file** | `local_file` | Path of the downloaded media, **relative** to the media directory. Never accepted from clients. |
| **Download job** | `DownloadJob` | One attempt to fetch a video's media. Has a *job state*. |
| **Job state** | `JobState` | `queued`, `running`, `succeeded`, `failed` or `cancelled`. See the state machine in SPEC section 6.2. |
| **Worker** | `DownloadWorker` | The background loop inside the API process that runs queued jobs. |
| **Watch progress** | `WatchProgress` | Last position and duration of a video, plus whether it is *completed*. |
| **Completed** | `completed` | Progress has reached ≥ 95 % of the duration. |
| **Continue watching** | `filter=continue` | Videos with progress > 0 that are not completed. |
| **Note** | `Note` | Free text attached to a video, optionally with a *timestamp*. |
| **Timestamp** | `timestamp_seconds` | A position in the video, in seconds. Notes without one are *general notes*. |
| **Watch page** | `/watch/:id` | The distraction-free screen with the player and the notes panel. |
| **Household password** | `YVH_PASSWORD` | Optional shared secret that protects the instance. |
| **Port** | `*Port` / Protocol | An interface the application layer needs (for example, `Downloader`). The domain depends on ports, never on adapters. |
| **Adapter** | — | A concrete implementation of a port (for example, `YtDlpDownloader` or `SqlVideoRepository`). |
| **Fake** | `Fake*` | An in-memory adapter used in tests. |
