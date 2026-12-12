import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import type { Note, Video } from "../api/client";

interface SavedProgress {
  videoId: string;
  position: number;
  duration: number;
}

/** In-memory stand-in for the backend, reset after every test. */
export const db: { videos: Video[]; saves: SavedProgress[]; notes: Note[] } = {
  videos: [],
  saves: [],
  notes: [],
};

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

let nextNoteId = 1;
let clock = Date.parse("2026-12-10T12:00:00Z");

export function makeNote(overrides: Partial<Note> & Pick<Note, "video_id">): Note {
  // Each note is written one second after the previous one, so "the order written" is stable.
  const at = new Date((clock += 1000)).toISOString();
  return {
    id: `00000000-0000-4000-9000-${String(nextNoteId++).padStart(12, "0")}`,
    body: "A note",
    timestamp_seconds: null,
    created_at: at,
    updated_at: at,
    ...overrides,
  };
}

/** Mirrors the backend's US-5 order: general notes first, then by timestamp, ties as written. */
const notesOf = (videoId: string) =>
  db.notes
    .filter((n) => n.video_id === videoId)
    .sort(
      (a, b) =>
        Number(a.timestamp_seconds !== null) - Number(b.timestamp_seconds !== null) ||
        (a.timestamp_seconds ?? 0) - (b.timestamp_seconds ?? 0) ||
        a.created_at.localeCompare(b.created_at),
    );

/** Mirrors the backend's body rules: trimmed, 1–10 000 characters. */
function cleanBody(body: string | null | undefined): string | undefined {
  const trimmed = body?.trim() ?? "";
  return trimmed.length >= 1 && trimmed.length <= 10_000 ? trimmed : undefined;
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
  http.get("/api/videos/:id/notes", ({ params }) => {
    if (!db.videos.some((v) => v.id === params.id)) {
      return problem(404, "video_not_found", "This video is not in your library.");
    }
    return HttpResponse.json({ items: notesOf(String(params.id)) });
  }),
  http.post("/api/videos/:id/notes", async ({ request, params }) => {
    if (!db.videos.some((v) => v.id === params.id)) {
      return problem(404, "video_not_found", "This video is not in your library.");
    }
    const input = (await request.json()) as { body: string; timestamp_seconds?: number | null };
    const body = cleanBody(input.body);
    if (body === undefined) return problem(422, "invalid_note", "A note cannot be empty.");
    const note = makeNote({
      video_id: String(params.id),
      body,
      timestamp_seconds: input.timestamp_seconds ?? null,
    });
    db.notes.push(note);
    return HttpResponse.json(note, { status: 201 });
  }),
  http.patch("/api/notes/:id", async ({ request, params }) => {
    const note = db.notes.find((n) => n.id === params.id);
    if (!note) return problem(404, "note_not_found", "This note does not exist.");
    const input = (await request.json()) as {
      body?: string | null;
      timestamp_seconds?: number | null;
    };
    if ("body" in input) {
      const body = cleanBody(input.body);
      if (body === undefined) return problem(422, "invalid_note", "A note cannot be empty.");
      note.body = body;
    }
    if ("timestamp_seconds" in input) note.timestamp_seconds = input.timestamp_seconds ?? null;
    note.updated_at = new Date((clock += 1000)).toISOString();
    return HttpResponse.json(note);
  }),
  http.delete("/api/notes/:id", ({ params }) => {
    const before = db.notes.length;
    db.notes = db.notes.filter((n) => n.id !== params.id);
    if (db.notes.length === before) {
      return problem(404, "note_not_found", "This note does not exist.");
    }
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
  db.notes = [];
}
