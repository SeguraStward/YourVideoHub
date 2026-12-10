import type { components } from "./schema";

export type Health = components["schemas"]["Health"];

/** An RFC 9457 Problem Details error returned by the API. */
export class ApiError extends Error {
  readonly status: number;
  readonly title: string;
  readonly detail: string | undefined;

  constructor(status: number, title: string, detail?: string) {
    super(detail ? `${title}: ${detail}` : title);
    this.name = "ApiError";
    this.status = status;
    this.title = title;
    this.detail = detail;
  }
}

interface Problem {
  title?: string;
  detail?: string;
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
      problem.title ?? response.statusText ?? "Request failed",
      problem.detail,
    );
  }
  return (await response.json()) as T;
}

export const getHealth = (): Promise<Health> => request<Health>("/health");
