import { http, HttpResponse } from "msw";
import { ApiError, getHealth } from "./client";
import { server } from "../test/server";

describe("api client", () => {
  it("returns the parsed health payload", async () => {
    await expect(getHealth()).resolves.toEqual({ status: "ok", version: "0.1.0" });
  });

  it("throws ApiError carrying the problem details on failure", async () => {
    server.use(
      http.get("/api/health", () =>
        HttpResponse.json(
          { type: "about:blank", title: "Service Unavailable", status: 503 },
          { status: 503, headers: { "content-type": "application/problem+json" } },
        ),
      ),
    );

    const error = await getHealth().catch((e: unknown) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 503, title: "Service Unavailable" });
  });
});
