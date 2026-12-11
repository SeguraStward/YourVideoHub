import { http, HttpResponse } from "msw";
import {
  addNote,
  addVideo,
  ApiError,
  deleteNote,
  editNote,
  getHealth,
  getVideo,
  listNotes,
  listVideos,
  saveProgress,
} from "./client";
import { db, makeNote, makeProgress, makeVideo, server } from "../test/server";

describe("api client", () => {
  it("returns the parsed health payload", async () => {
    await expect(getHealth()).resolves.toEqual({ status: "ok", version: "0.1.0", database: "ok" });
  });

  it("throws ApiError carrying the problem details on failure", async () => {
    server.use(
      http.get("/api/health", () =>
        HttpResponse.json(
          {
            type: "about:blank",
            title: "Service Unavailable",
            status: 503,
            code: "database_unreachable",
          },
          { status: 503, headers: { "content-type": "application/problem+json" } },
        ),
      ),
    );

    const error = await getHealth().catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 503,
      title: "Service Unavailable",
      code: "database_unreachable",
    });
  });

  it("falls back to the status text when the error body is not JSON", async () => {
    server.use(http.get("/api/health", () => new HttpResponse("oops", { status: 500 })));

    const error = await getHealth().catch((e: unknown) => e);

    expect(error).toMatchObject({ status: 500, code: undefined });
  });

  it("lists videos", async () => {
    const video = makeVideo();
    db.videos = [video];

    await expect(listVideos()).resolves.toEqual([video]);
  });

  it("adds a video in embed mode", async () => {
    let body: unknown;
    server.use(
      http.post("/api/videos", async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(makeVideo(), { status: 201 });
      }),
    );

    await addVideo("https://youtu.be/dQw4w9WgXcQ");

    expect(body).toEqual({ url: "https://youtu.be/dQw4w9WgXcQ", mode: "embed" });
  });

  it("lists only Continue watching with the continue filter", async () => {
    const started = makeVideo({ progress: makeProgress(30) });
    db.videos = [makeVideo(), started];

    await expect(listVideos("continue")).resolves.toEqual([started]);
  });

  it("gets one video with its progress", async () => {
    const video = makeVideo({ progress: makeProgress(30) });
    db.videos = [video];

    await expect(getVideo(video.id)).resolves.toEqual(video);
  });

  it("raises video_not_found for an unknown video", async () => {
    await expect(getVideo("nope")).rejects.toMatchObject({ status: 404, code: "video_not_found" });
  });

  it("saves progress (204, no body)", async () => {
    const video = makeVideo();
    db.videos = [video];

    await expect(saveProgress(video.id, 42.5, 600)).resolves.toBeUndefined();

    expect(db.saves).toEqual([{ videoId: video.id, position: 42.5, duration: 600 }]);
  });

  it("can send the save with keepalive, so it outlives a closing tab", async () => {
    const video = makeVideo();
    db.videos = [video];
    const fetchSpy = vi.spyOn(globalThis, "fetch");

    await saveProgress(video.id, 50, 600, { keepalive: true });

    expect(fetchSpy).toHaveBeenCalledWith(
      `/api/videos/${video.id}/progress`,
      expect.objectContaining({ method: "PUT", keepalive: true }),
    );
    fetchSpy.mockRestore();
  });

  describe("notes", () => {
    it("lists a video's notes in the order the API returns", async () => {
      const video = makeVideo();
      db.videos = [video];
      const general = makeNote({ video_id: video.id, body: "General" });
      const at30 = makeNote({ video_id: video.id, timestamp_seconds: 30 });
      db.notes = [at30, general];

      await expect(listNotes(video.id)).resolves.toEqual([general, at30]);
    });

    it("adds a note with a timestamp, or without one", async () => {
      const video = makeVideo();
      db.videos = [video];

      const timed = await addNote(video.id, "Key idea", 42.5);
      const general = await addNote(video.id, "About the whole video", null);

      expect(timed).toMatchObject({
        video_id: video.id,
        body: "Key idea",
        timestamp_seconds: 42.5,
      });
      expect(general.timestamp_seconds).toBeNull();
    });

    it("sends only the fields being edited", async () => {
      let body: unknown;
      server.use(
        http.patch("/api/notes/:id", async ({ request }) => {
          body = await request.json();
          return HttpResponse.json(makeNote({ video_id: "v" }));
        }),
      );

      await editNote("n1", { timestamp_seconds: null });

      expect(body).toEqual({ timestamp_seconds: null });
    });

    it("deletes a note (204, no body)", async () => {
      const video = makeVideo();
      db.videos = [video];
      const note = makeNote({ video_id: video.id });
      db.notes = [note];

      await expect(deleteNote(note.id)).resolves.toBeUndefined();

      expect(db.notes).toEqual([]);
    });

    it("raises invalid_note for an empty note", async () => {
      const video = makeVideo();
      db.videos = [video];

      await expect(addNote(video.id, "   ", null)).rejects.toMatchObject({
        status: 422,
        code: "invalid_note",
      });
    });
  });
});
