import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";

export const handlers = [
  http.get("/api/health", () => HttpResponse.json({ status: "ok", version: "0.1.0" })),
];

export const server = setupServer(...handlers);
