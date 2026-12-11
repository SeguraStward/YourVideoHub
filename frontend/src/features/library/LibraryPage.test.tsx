import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { db, makeProgress, makeVideo, server } from "../../test/server";
import { renderWithProviders } from "../../test/render";
import { LibraryPage } from "./LibraryPage";

const VALID_URL = "https://youtu.be/dQw4w9WgXcQ";

async function addVideo(url: string) {
  const user = userEvent.setup();
  const input = screen.getByRole("textbox", { name: "YouTube link" });
  await user.clear(input);
  await user.type(input, url);
  await user.click(screen.getByRole("button", { name: "Add" }));
  return user;
}

describe("LibraryPage", () => {
  describe("US-2 browse the library", () => {
    it("shows a calm empty state when there are no videos", async () => {
      renderWithProviders(<LibraryPage />);

      expect(await screen.findByText(/your library is empty/i)).toBeInTheDocument();
    });

    it("shows each video's title, channel and mode", async () => {
      db.videos = [makeVideo({ title: "Learning Rust", channel: "Rustacean" })];

      renderWithProviders(<LibraryPage />);

      const card = await screen.findByRole("article", { name: "Learning Rust" });
      expect(within(card).getByText("Rustacean")).toBeInTheDocument();
      expect(within(card).getByText("Online")).toBeInTheDocument();
    });

    it("keeps the order the API returns (most recent first)", async () => {
      db.videos = [makeVideo({ title: "Newest" }), makeVideo({ title: "Oldest" })];

      renderWithProviders(<LibraryPage />);

      const cards = await screen.findAllByRole("article");
      expect(cards.map((c) => c.getAttribute("aria-label"))).toEqual(["Newest", "Oldest"]);
    });

    it("tells the user when the library cannot be loaded", async () => {
      server.use(http.get("/api/videos", () => HttpResponse.json({}, { status: 500 })));

      renderWithProviders(<LibraryPage />);

      expect(await screen.findByRole("alert")).toHaveTextContent(/could not load/i);
    });
  });

  describe("US-2 cards open the watch page and show progress", () => {
    it("links each card to its watch page", async () => {
      const video = makeVideo({ title: "Learning Rust" });
      db.videos = [video];

      renderWithProviders(<LibraryPage />);

      const card = await screen.findByRole("article", { name: "Learning Rust" });
      expect(within(card).getByRole("link", { name: "Learning Rust" })).toHaveAttribute(
        "href",
        `/watch/${video.id}`,
      );
    });

    it("shows how much of a started video was watched", async () => {
      db.videos = [makeVideo({ title: "Half", progress: makeProgress(300, 600) })];

      renderWithProviders(<LibraryPage />);

      const card = await screen.findByRole("article", { name: "Half" });
      expect(within(card).getByRole("progressbar", { name: "Watched" })).toHaveAttribute(
        "aria-valuenow",
        "50",
      );
    });

    it("marks a completed video as watched instead of showing a bar", async () => {
      db.videos = [makeVideo({ title: "Done", progress: makeProgress(590, 600) })];

      renderWithProviders(<LibraryPage />);

      const card = await screen.findByRole("article", { name: "Done" });
      expect(within(card).getByText("Watched")).toBeInTheDocument();
      expect(within(card).queryByRole("progressbar")).not.toBeInTheDocument();
    });

    it("shows no progress on a video never played", async () => {
      db.videos = [makeVideo({ title: "New" })];

      renderWithProviders(<LibraryPage />);

      const card = await screen.findByRole("article", { name: "New" });
      expect(within(card).queryByRole("progressbar")).not.toBeInTheDocument();
    });
  });

  describe("US-2 Continue watching", () => {
    it("lists started, unfinished videos most recently watched first", async () => {
      db.videos = [
        makeVideo({ title: "Older", progress: makeProgress(60, 600, "2026-12-10T10:00:00Z") }),
        makeVideo({ title: "Finished", progress: makeProgress(599, 600) }),
        makeVideo({ title: "Newer", progress: makeProgress(60, 600, "2026-12-10T11:00:00Z") }),
        makeVideo({ title: "Never played" }),
      ];

      renderWithProviders(<LibraryPage />);

      const row = await screen.findByRole("region", { name: "Continue watching" });
      const cards = within(row).getAllByRole("article");
      expect(cards.map((c) => c.getAttribute("aria-label"))).toEqual(["Newer", "Older"]);
    });

    it("is hidden when there is nothing to continue", async () => {
      db.videos = [makeVideo({ title: "Never played" })];

      renderWithProviders(<LibraryPage />);

      await screen.findByRole("article", { name: "Never played" });
      expect(screen.queryByRole("region", { name: "Continue watching" })).not.toBeInTheDocument();
    });
  });

  describe("US-1 add a video to watch online", () => {
    it("adds the video and shows it in the library", async () => {
      renderWithProviders(<LibraryPage />);
      await screen.findByText(/your library is empty/i);

      await addVideo(VALID_URL);

      expect(await screen.findByRole("article", { name: "Added dQw4w9WgXcQ" })).toBeInTheDocument();
      expect(screen.getByRole("status")).toHaveTextContent("Added “Added dQw4w9WgXcQ”");
    });

    it("clears the field after adding", async () => {
      renderWithProviders(<LibraryPage />);

      await addVideo(VALID_URL);

      await screen.findByRole("article", { name: "Added dQw4w9WgXcQ" });
      expect(screen.getByRole("textbox", { name: "YouTube link" })).toHaveValue("");
    });

    it("explains that a duplicate is already in the library", async () => {
      db.videos = [makeVideo({ external_id: "dQw4w9WgXcQ" })];
      renderWithProviders(<LibraryPage />);

      await addVideo(VALID_URL);

      expect(await screen.findByRole("alert")).toHaveTextContent(
        "This video is already in your library.",
      );
    });

    it("shows the server's explanation for an invalid link", async () => {
      renderWithProviders(<LibraryPage />);

      await addVideo("https://example.com/nothing");

      expect(await screen.findByRole("alert")).toHaveTextContent("Paste a link to a video.");
    });

    it("keeps what the user typed when adding fails, so they can fix it", async () => {
      renderWithProviders(<LibraryPage />);

      await addVideo("https://example.com/nothing");

      await screen.findByRole("alert");
      expect(screen.getByRole("textbox", { name: "YouTube link" })).toHaveValue(
        "https://example.com/nothing",
      );
    });

    it("gives a friendly message when YouTube cannot be reached", async () => {
      server.use(
        http.post("/api/videos", () =>
          HttpResponse.json(
            { title: "Bad Gateway", status: 502, code: "provider_unreachable", detail: "x" },
            { status: 502 },
          ),
        ),
      );
      renderWithProviders(<LibraryPage />);

      await addVideo(VALID_URL);

      expect(await screen.findByRole("alert")).toHaveTextContent(/couldn’t reach youtube/i);
    });

    it("cannot submit an empty link", () => {
      renderWithProviders(<LibraryPage />);

      expect(screen.getByRole("button", { name: "Add" })).toBeDisabled();
    });
  });
});
