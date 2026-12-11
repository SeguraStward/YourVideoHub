import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import type { Video } from "../api/client";

interface SavedProgress {
  videoId: string;
  position: number;
  duration: number;
}

/** In-memory stand-in for the backend, reset after every test. */
export const db: { videos: Video[]; saves: SavedProgress[] } = { videos: [], saves: [] };

/** Mirrors the backend's US-4 rules (95 % completed; restart within the last 5 s). */
export function makeProgress(
  position: number,
  duration = 600,
  updatedAt = "2026-12-10T12:00:00Z",
): NonNullable<Video["progress"]> {
  const completed = position >= 0.95 * duration;
  return {
    position_seconds: position,
    duration_seconds: duration,
    completed,
    resume_position_seconds: completed || duration - position <= 5 ? 0 : position,
    updated_at: updatedAt,
  };
}

let nextId = 1;

export function makeVideo(overrides: Partial<Video> = {}): Video {
  const externalId = overrides.external_id ?? `vid${String(nextId).padStart(8, "0")}`;
  return {
    id: `00000000-0000-4000-8000-${String(nextId++).padStart(12, "0")}`,
    provider: "youtube",
    external_id: externalId,
    source_url: `https://www.youtube.com/watch?v=${externalId}`,
    title: `Video ${externalId}`,
    channel: "Some channel",
    thumbnail_url: `https://i.ytimg.com/vi/${externalId}/hqdefault.jpg`,
    duration_seconds: null,
    progress: null,
    playback_mode: "embedded",
    created_at: "2026-12-10T12:00:00Z",
    ...overrides,
  };
}

function problem(status: number, code: string, detail: string, extra: object = {}) {
  return HttpResponse.json(
    { type: "about:blank", title: "Error", status, code, detail, ...extra },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

export const handlers = [
  http.get("/api/health", () =>
    HttpResponse.json({ status: "ok", version: "0.1.0", database: "ok" }),
  ),
  http.get("/api/videos", ({ request }) => {
    const filter = new URL(request.url).searchParams.get("filter");
    if (filter === null) return HttpResponse.json({ items: db.videos });
    if (filter !== "continue") return problem(422, "validation_error", "Unknown filter.");
    const started = db.videos.filter(
      (v) => v.progress && v.progress.position_seconds > 0 && !v.progress.completed,
    );
    const watchedAt = (v: Video) => v.progress?.updated_at ?? "";
    started.sort((a, b) => watchedAt(b).localeCompare(watchedAt(a)));
    return HttpResponse.json({ items: started });
  }),
  http.get("/api/videos/:id", ({ params }) => {
    const video = db.videos.find((v) => v.id === params.id);
    if (!video) return problem(404, "video_not_found", "This video is not in your library.");
    return HttpResponse.json(video);
  }),
  http.put("/api/videos/:id/progress", async ({ request, params }) => {
    const video = db.videos.find((v) => v.id === params.id);
    if (!video) return problem(404, "video_not_found", "This video is not in your library.");
    const body = (await request.json()) as { position_seconds: number; duration_seconds: number };
    db.saves.push({
      videoId: video.id,
      position: body.position_seconds,
      duration: body.duration_seconds,
    });
    video.progress = makeProgress(
      body.position_seconds,
      body.duration_seconds,
      new Date().toISOString(),
    );
    video.duration_seconds ??= body.duration_seconds;
    return new HttpResponse(null, { status: 204 });
  }),
  http.post("/api/videos", async ({ request }) => {
    const { url } = (await request.json()) as { url: string };
    const match = /youtu\.be\/([\w-]{11})|[?&]v=([\w-]{11})/.exec(url);
    const externalId = match?.[1] ?? match?.[2];
    if (!externalId) return problem(422, "invalid_url", "Paste a link to a video.");
    const existing = db.videos.find((v) => v.external_id === externalId);
    if (existing) {
      return problem(409, "duplicate_video", "This video is already in your library.", {
        existing_id: existing.id,
      });
    }
    const video = makeVideo({ external_id: externalId, title: `Added ${externalId}` });
    db.videos = [video, ...db.videos];
    return HttpResponse.json(video, { status: 201 });
  }),
];

export const server = setupServer(...handlers);

export function resetDb() {
  db.videos = [];
  db.saves = [];
}
