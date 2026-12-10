import { expect, test } from "@playwright/test";

/** Runs against a server started with YVH_METADATA_PROVIDER=fake (titles are "Fake video <id>"). */
function randomVideoId(): string {
  const chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
  return Array.from({ length: 11 }, () => chars[Math.floor(Math.random() * chars.length)]).join("");
}

test("US-1/US-2: paste a link, see it in the library, and it is still there after reload", async ({
  page,
}) => {
  const id = randomVideoId();
  await page.goto("/");

  await page.getByRole("textbox", { name: "YouTube link" }).fill(`https://youtu.be/${id}`);
  await page.getByRole("button", { name: "Add" }).click();

  const card = page.getByRole("article", { name: `Fake video ${id}` });
  await expect(card).toBeVisible();
  await expect(card.getByText("Online")).toBeVisible();

  await page.reload();
  await expect(card).toBeVisible();
});

test("US-1: adding the same video again explains it is already in the library", async ({
  page,
}) => {
  const id = randomVideoId();
  await page.goto("/");
  const input = page.getByRole("textbox", { name: "YouTube link" });

  await input.fill(`https://youtu.be/${id}`);
  await page.getByRole("button", { name: "Add" }).click();
  await expect(page.getByRole("article", { name: `Fake video ${id}` })).toBeVisible();

  await input.fill(`https://www.youtube.com/watch?v=${id}&t=30`);
  await page.getByRole("button", { name: "Add" }).click();

  await expect(page.getByRole("alert")).toHaveText("This video is already in your library.");
});

test("US-1: a non-YouTube link is rejected with an explanation", async ({ page }) => {
  await page.goto("/");

  await page.getByRole("textbox", { name: "YouTube link" }).fill("https://vimeo.com/123");
  await page.getByRole("button", { name: "Add" }).click();

  await expect(page.getByRole("alert")).toHaveText(
    "Only YouTube links can be watched online for now.",
  );
});
