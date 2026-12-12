import { expect, type Page } from "@playwright/test";

/** Runs against a server started with YVH_METADATA_PROVIDER=fake (titles are "Fake video <id>"). */
function randomVideoId(): string {
  const chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
  return Array.from({ length: 11 }, () => chars[Math.floor(Math.random() * chars.length)]).join("");
}

/** Adds a new video through the API and returns its YouTube id. */
export async function addVideo(page: Page): Promise<string> {
  const id = randomVideoId();
  const response = await page.request.post("/api/videos", {
    data: { url: `https://youtu.be/${id}` },
  });
  expect(response.status()).toBe(201);
  return id;
}
