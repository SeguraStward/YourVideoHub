import { http, HttpResponse } from "msw";
import { addVideo, ApiError, getHealth, getVideo, listVideos, saveProgress } from "./client";
import { db, makeProgress, makeVideo, server } from "../test/server";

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
});
