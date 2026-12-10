import type { components } from "./schema";

export type Health = components["schemas"]["Health"];
export type Video = components["schemas"]["VideoResponse"];
type VideoList = components["schemas"]["VideoList"];

/** An RFC 9457 Problem Details error returned by the API. */
export class ApiError extends Error {
  readonly status: number;
  readonly title: string;
  readonly detail: string | undefined;
  /** Stable machine-readable reason, e.g. "duplicate_video". */
  readonly code: string | undefined;

  constructor(status: number, title: string, detail?: string, code?: string) {
    super(detail ? `${title}: ${detail}` : title);
    this.name = "ApiError";
    this.status = status;
    this.title = title;
    this.detail = detail;
    this.code = code;
  }
}

interface Problem {
  title?: string;
  detail?: string;
  code?: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: { Accept: "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const problem = (await response.json().catch(() => ({}))) as Problem;
    throw new ApiError(
      response.status,
      problem.title ?? (response.statusText || "Request failed"),
      problem.detail,
      problem.code,
    );
  }
  return (await response.json()) as T;
}

export const getHealth = (): Promise<Health> => request<Health>("/health");

export const listVideos = async (): Promise<Video[]> => (await request<VideoList>("/videos")).items;

export const addVideo = (url: string): Promise<Video> =>
  request<Video>("/videos", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, mode: "embed" }),
  });
