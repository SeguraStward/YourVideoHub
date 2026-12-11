# 0005. Two playback modes: embedded and local

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

Users want to watch a video without the platform's distractions. Some only want to *watch* (no disk use, no legal grey area). Others want an *offline copy*. Both need the same progress tracking and notes.

The YouTube IFrame Player API lets a third-party page embed a video and read its state (`getCurrentTime`, `getDuration`, `onStateChange`). YouTube's API terms forbid covering, hiding or modifying parts of the player. When a video ends, the player shows suggested videos.

## Decision

1. A video's **playback mode is derived**: `local` if it has a local file, otherwise `embedded` if its provider supports embedding, otherwise `unavailable`.
2. **Embedded playback** uses the official IFrame Player API on `https://www.youtube-nocookie.com` with `rel=0`, `playsinline=1`, and no autoplay.
3. To avoid YouTube's end-screen suggestions, we **unmount the player when it reaches `ENDED`** and render our own "Finished" screen. We **never overlay** anything on top of a live player.
4. **Local playback** uses HTML5 `<video>` against `/api/videos/{id}/stream`, which supports Range requests.
5. The frontend defines one `Player` interface (`play`, `pause`, `seekTo`, `getCurrentTime`, `getDuration`, `onStateChange`) with `YouTubePlayer` and `LocalPlayer` implementations. Progress saving and note seeking are written once, against that interface.
6. Embedding is supported for **YouTube only** in v1. Other URLs must be downloaded.
7. Metadata for embedded YouTube videos comes from **YouTube oEmbed** (no API key), which returns title, channel and thumbnail. The duration is learned from the player on first play.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **Embedded and local, unified Player interface** | Choice for the user; legal-friendly default; one progress and notes implementation | Two players to maintain |
| Download only | One player, full control, fully distraction-free | Uses disk; slower to start; legal grey area for every video |
| Embed only | Simplest | No offline; depends entirely on YouTube |
| Overlay a cover on YouTube's end screen | Keeps the player mounted | Breaks YouTube API terms; fragile |
| yt-dlp `extract_info` for embed metadata | Works for any site, includes duration | Slower; breaks when sites change; adding a video would depend on the downloader |

## Consequences

- The Content Security Policy must allow `frame-src https://www.youtube-nocookie.com` and `script-src https://www.youtube.com` (the IFrame API loader). Nothing else: everything the player loads runs inside its own frame, under YouTube's policy.
- Owner-disabled embedding (errors 101/150) must be handled in the UI by offering *Download*. YouTube also answers `150` for videos that were deleted or made private, so the message must not blame the owner: it says the video cannot be played here.
- A broken player reports a duration of 0, so the client never saves progress without a positive duration.
- Some YouTube UI (title, logo, controls) remains visible in embedded mode. That is accepted, and the README says so.
- Adding Vimeo or another embed provider means a new `Player` implementation and a new metadata adapter. Nothing else changes.

## Verification (M3b spike, 2026-12-10)

A throwaway page served with the policy above, driven by headless Chromium: the API loaded, the player reported the duration, started at a requested position and played. The page itself made exactly two requests to `www.youtube.com` (scripts) and one frame on `www.youtube-nocookie.com`. With the previous policy (`script-src 'self'`) the loader was blocked, as expected. A non-existent video id produced error `150` and a duration of 0.
