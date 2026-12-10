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

test("the app runs under its Content Security Policy without browser errors", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("pageerror", (error) => errors.push(error.message));

  const response = await page.goto("/");
  await expect(page.getByText(/API online/)).toBeVisible();

  expect(response?.headers()["content-security-policy"]).toContain("default-src 'self'");
  expect(errors).toEqual([]);
});
