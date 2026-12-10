import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { db, makeVideo, server } from "../../test/server";
import { renderWithQuery } from "../../test/render";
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
      renderWithQuery(<LibraryPage />);

      expect(await screen.findByText(/your library is empty/i)).toBeInTheDocument();
    });

    it("shows each video's title, channel and mode", async () => {
      db.videos = [makeVideo({ title: "Learning Rust", channel: "Rustacean" })];

      renderWithQuery(<LibraryPage />);

      const card = await screen.findByRole("article", { name: "Learning Rust" });
      expect(within(card).getByText("Rustacean")).toBeInTheDocument();
      expect(within(card).getByText("Online")).toBeInTheDocument();
    });

    it("keeps the order the API returns (most recent first)", async () => {
      db.videos = [makeVideo({ title: "Newest" }), makeVideo({ title: "Oldest" })];

      renderWithQuery(<LibraryPage />);

      const cards = await screen.findAllByRole("article");
      expect(cards.map((c) => c.getAttribute("aria-label"))).toEqual(["Newest", "Oldest"]);
    });

    it("tells the user when the library cannot be loaded", async () => {
      server.use(http.get("/api/videos", () => HttpResponse.json({}, { status: 500 })));

      renderWithQuery(<LibraryPage />);

      expect(await screen.findByRole("alert")).toHaveTextContent(/could not load/i);
    });
  });

  describe("US-1 add a video to watch online", () => {
    it("adds the video and shows it in the library", async () => {
      renderWithQuery(<LibraryPage />);
      await screen.findByText(/your library is empty/i);

      await addVideo(VALID_URL);

      expect(await screen.findByRole("article", { name: "Added dQw4w9WgXcQ" })).toBeInTheDocument();
      expect(screen.getByRole("status")).toHaveTextContent("Added “Added dQw4w9WgXcQ”");
    });

    it("clears the field after adding", async () => {
      renderWithQuery(<LibraryPage />);

      await addVideo(VALID_URL);

      await screen.findByRole("article", { name: "Added dQw4w9WgXcQ" });
      expect(screen.getByRole("textbox", { name: "YouTube link" })).toHaveValue("");
    });

    it("explains that a duplicate is already in the library", async () => {
      db.videos = [makeVideo({ external_id: "dQw4w9WgXcQ" })];
      renderWithQuery(<LibraryPage />);

      await addVideo(VALID_URL);

      expect(await screen.findByRole("alert")).toHaveTextContent(
        "This video is already in your library.",
      );
    });

    it("shows the server's explanation for an invalid link", async () => {
      renderWithQuery(<LibraryPage />);

      await addVideo("https://example.com/nothing");

      expect(await screen.findByRole("alert")).toHaveTextContent("Paste a link to a video.");
    });

    it("keeps what the user typed when adding fails, so they can fix it", async () => {
      renderWithQuery(<LibraryPage />);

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
      renderWithQuery(<LibraryPage />);

      await addVideo(VALID_URL);

      expect(await screen.findByRole("alert")).toHaveTextContent(/couldn’t reach youtube/i);
    });

    it("cannot submit an empty link", () => {
      renderWithQuery(<LibraryPage />);

      expect(screen.getByRole("button", { name: "Add" })).toBeDisabled();
    });
  });
});
