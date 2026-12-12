import { expect, test } from "@playwright/test";
import { onPlayer, playerTime, useFakeYouTube } from "./fakeYouTube";
import { addVideo } from "./helpers";

test.beforeEach(async ({ page }) => {
  await useFakeYouTube(page);
});

test("US-5: note a moment with n, find it after a reload, and jump back to it", async ({
  page,
}) => {
  const id = await addVideo(page);
  await page.goto("/");
  await page.getByRole("link", { name: `Fake video ${id}` }).click();

  await onPlayer(page, "play", 95);
  await page.keyboard.press("n");
  const box = page.getByRole("textbox", { name: "New note" });
  await expect(box).toBeFocused();
  await expect(page.getByText("at 1:35")).toBeVisible();
  await box.fill("The key idea");
  await box.press("Control+Enter");

  const notes = page.getByRole("list", { name: "Your notes" });
  await expect(notes.getByRole("listitem")).toHaveCount(1);
  await page.reload();
  await expect(notes.getByRole("listitem")).toContainText("The key idea");

  await onPlayer(page, "play", 0);
  await notes.getByRole("button", { name: "Play from 1:35" }).click();

  await expect.poll(() => playerTime(page)).toBe(95);
});

test("US-5: edit a note into a general note, then delete it", async ({ page }) => {
  const id = await addVideo(page);
  await page.goto("/");
  await page.getByRole("link", { name: `Fake video ${id}` }).click();
  await onPlayer(page, "play", 30);
  const box = page.getByRole("textbox", { name: "New note" });
  await box.fill("Draft");
  await page.getByRole("button", { name: "Add note" }).click();
  const note = page.getByRole("list", { name: "Your notes" }).getByRole("listitem");
  await expect(note).toContainText("0:30");

  await note.getByRole("button", { name: "Edit" }).click();
  const form = page.getByRole("form", { name: "Edit note" });
  await form.getByRole("textbox").fill("About the whole video");
  await form.getByRole("button", { name: "Remove timestamp" }).click();
  await form.getByRole("button", { name: "Save" }).click();
  await expect(note).toContainText("General");
  await expect(note).toContainText("About the whole video");

  await note.getByRole("button", { name: "Delete" }).click();
  await note.getByRole("button", { name: "Confirm delete" }).click();
  await expect(page.getByText(/no notes yet/i)).toBeVisible();
});
