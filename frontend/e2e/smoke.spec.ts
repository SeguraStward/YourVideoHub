import { expect, test } from "@playwright/test";

test("home page shows the app and a healthy API", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "YourVideoHub" })).toBeVisible();
  await expect(page.getByText(/API online · v\d+\.\d+\.\d+/)).toBeVisible();
});

test("client-side routes are served by the SPA", async ({ page }) => {
  const response = await page.goto("/some/client/route");

  expect(response?.status()).toBe(200);
  await expect(page.getByRole("heading", { name: "YourVideoHub" })).toBeVisible();
});
