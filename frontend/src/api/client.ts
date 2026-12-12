import type { components } from "./schema";

export type Health = components["schemas"]["Health"];
export type Video = components["schemas"]["VideoResponse"];
type VideoList = components["schemas"]["VideoList"];
export type Note = components["schemas"]["NoteResponse"];
type NoteList = components["schemas"]["NoteList"];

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
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const getHealth = (): Promise<Health> => request<Health>("/health");

export type VideoFilter = "continue";

export const listVideos = async (filter?: VideoFilter): Promise<Video[]> =>
  (await request<VideoList>(filter ? `/videos?filter=${filter}` : "/videos")).items;

export const getVideo = (id: string): Promise<Video> =>
  request<Video>(`/videos/${encodeURIComponent(id)}`);

/**
 * `keepalive` lets the request finish after the tab is closed or navigated away
 * (like `sendBeacon`, but it can send a PUT with a JSON body).
 */
export const saveProgress = (
  id: string,
  positionSeconds: number,
  durationSeconds: number,
  { keepalive = false }: { keepalive?: boolean } = {},
): Promise<void> =>
  request<undefined>(`/videos/${encodeURIComponent(id)}/progress`, {
    method: "PUT",
    keepalive,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ position_seconds: positionSeconds, duration_seconds: durationSeconds }),
  });

export const addVideo = (url: string): Promise<Video> =>
  request<Video>("/videos", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, mode: "embed" }),
  });

/** In US-5 order: general notes first, then by timestamp. */
export const listNotes = async (videoId: string): Promise<Note[]> =>
  (await request<NoteList>(`/videos/${encodeURIComponent(videoId)}/notes`)).items;

/** `timestampSeconds: null` makes a general note. */
export const addNote = (
  videoId: string,
  body: string,
  timestampSeconds: number | null,
): Promise<Note> =>
  request<Note>(`/videos/${encodeURIComponent(videoId)}/notes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ body, timestamp_seconds: timestampSeconds }),
  });

/** Only the fields given change; `timestamp_seconds: null` clears the timestamp. */
export interface NoteChanges {
  body?: string;
  timestamp_seconds?: number | null;
}

export const editNote = (noteId: string, changes: NoteChanges): Promise<Note> =>
  request<Note>(`/notes/${encodeURIComponent(noteId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(changes),
  });

export const deleteNote = (noteId: string): Promise<void> =>
  request<undefined>(`/notes/${encodeURIComponent(noteId)}`, { method: "DELETE" });
