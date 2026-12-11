import { expect, test, type Page } from "@playwright/test";
import { onPlayer, useFakeYouTube } from "./fakeYouTube";

/** Runs against a server started with YVH_METADATA_PROVIDER=fake (titles are "Fake video <id>"). */
function randomVideoId(): string {
  const chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
  return Array.from({ length: 11 }, () => chars[Math.floor(Math.random() * chars.length)]).join("");
}

async function addVideo(page: Page): Promise<string> {
  const id = randomVideoId();
  const response = await page.request.post("/api/videos", {
    data: { url: `https://youtu.be/${id}` },
  });
  expect(response.status()).toBe(201);
  return id;
}

test.beforeEach(async ({ page }) => {
  await useFakeYouTube(page);
});

test("US-3/US-4: watch, leave, and resume where you left off", async ({ page }) => {
  // Thumbnails of the random fake ids 404 on i.ytimg.com; only CSP errors matter here.
  const cspErrors: string[] = [];
  page.on("console", (m) => {
    if (/Content Security Policy/i.test(m.text())) cspErrors.push(m.text());
  });
  const id = await addVideo(page);
  const title = `Fake video ${id}`;

  await page.goto("/");
  await page.getByRole("link", { name: title }).click();

  await expect(page).toHaveURL(/\/watch\//);
  await expect(page.getByRole("heading", { name: title })).toBeVisible();
  await expect(page.locator(".fake-youtube")).toHaveAttribute("data-start", "0");

  await onPlayer(page, "play");
  await onPlayer(page, "pause", 120);
  await page.getByRole("link", { name: "← Library" }).click();

  const row = page.getByRole("region", { name: "Continue watching" });
  const card = row.getByRole("article", { name: title });
  await expect(card.getByRole("progressbar", { name: "Watched" })).toHaveAttribute(
    "aria-valuenow",
    "20",
  );

  await card.getByRole("link", { name: title }).click();
  await expect(page.locator(".fake-youtube")).toHaveAttribute("data-start", "120");
  expect(cspErrors).toEqual([]);
});

test("US-4: progress survives a reload of the watch page", async ({ page }) => {
  const id = await addVideo(page);
  await page.goto("/");
  await page.getByRole("link", { name: `Fake video ${id}` }).click();

  await onPlayer(page, "play");
  await onPlayer(page, "pause", 200);
  await expect
    .poll(async () =>
      (await page.request.get(page.url().replace("/watch/", "/api/videos/"))).json(),
    )
    .toMatchObject({ progress: { position_seconds: 200 } });
  await page.reload();

  await expect(page.locator(".fake-youtube")).toHaveAttribute("data-start", "200");
});

test("US-3: at the end the player is removed and our Finished screen is shown", async ({
  page,
}) => {
  const id = await addVideo(page);
  await page.goto("/");
  await page.getByRole("link", { name: `Fake video ${id}` }).click();

  await onPlayer(page, "play");
  await onPlayer(page, "end", 600);

  const finished = page.getByRole("region", { name: "Finished" });
  await expect(finished).toBeVisible();
  await expect(page.locator(".fake-youtube")).toHaveCount(0);

  await finished.getByRole("button", { name: "Replay" }).click();
  await expect(page.locator(".fake-youtube")).toHaveAttribute("data-start", "0");

  await page.getByRole("link", { name: "← Library" }).click();
  const card = page.getByRole("article", { name: `Fake video ${id}` }).first();
  await expect(card.getByText("Watched")).toBeVisible();
});

test("US-3: a video that cannot be embedded explains why and links to YouTube", async ({
  page,
}) => {
  const id = await addVideo(page);
  await page.goto("/");
  await page.getByRole("link", { name: `Fake video ${id}` }).click();

  await onPlayer(page, "fail");

  await expect(page.getByRole("alert")).toContainText("This video can’t be played here.");
  await expect(page.getByRole("link", { name: "Watch on YouTube" })).toHaveAttribute(
    "href",
    `https://www.youtube.com/watch?v=${id}`,
  );
});
