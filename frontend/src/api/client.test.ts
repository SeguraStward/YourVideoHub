import { http, HttpResponse } from "msw";
import { addVideo, ApiError, getHealth, listVideos } from "./client";
import { db, makeVideo, server } from "../test/server";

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
});
