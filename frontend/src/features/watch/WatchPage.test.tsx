import { act, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AppRoutes } from "../../App";
import { fakePlayerFactory } from "../../test/fakePlayer";
import { renderWithProviders } from "../../test/render";
import { db, makeProgress, makeVideo } from "../../test/server";

function setup(progress: ReturnType<typeof makeProgress> | null = null) {
  const video = makeVideo({
    title: "Learning Rust",
    channel: "Rustacean",
    external_id: "dQw4w9WgXcQ",
    progress,
  });
  db.videos = [video];
  const players = fakePlayerFactory();
  renderWithProviders(<AppRoutes />, {
    route: `/watch/${video.id}`,
    createPlayer: players.create,
  });
  return { video, players };
}

async function playerReady(players: ReturnType<typeof fakePlayerFactory>) {
  await waitFor(() => expect(players.players.length).toBeGreaterThan(0));
  return players.current;
}

describe("WatchPage", () => {
  describe("US-3 watch with no distractions", () => {
    it("shows only the player, the title, the channel and a way back", async () => {
      const { players } = setup();

      expect(await screen.findByRole("heading", { name: "Learning Rust" })).toBeInTheDocument();
      expect(screen.getByText("Rustacean")).toBeInTheDocument();
      expect(screen.getByRole("link", { name: /library/i })).toHaveAttribute("href", "/");
      expect((await playerReady(players)).options.videoId).toBe("dQw4w9WgXcQ");
    });

    it("says so when the video is not in the library", async () => {
      db.videos = [];
      renderWithProviders(<AppRoutes />, { route: "/watch/unknown" });

      expect(await screen.findByRole("alert")).toHaveTextContent(/not in your library/i);
      expect(screen.getByRole("link", { name: /library/i })).toHaveAttribute("href", "/");
    });

    it("removes the player when the video ends and shows its own Finished screen", async () => {
      const { players } = setup();
      const player = await playerReady(players);

      act(() => player.emit("playing"));
      act(() => player.emit("ended", 600));

      expect(player.destroyed).toBe(true);
      const finished = await screen.findByRole("region", { name: "Finished" });
      expect(within(finished).getByRole("link", { name: "Back to library" })).toHaveAttribute(
        "href",
        "/",
      );
      expect(within(finished).getByRole("button", { name: "Replay" })).toBeInTheDocument();
    });

    it("replays from the start in a new player", async () => {
      const { players } = setup(makeProgress(120));
      const first = await playerReady(players);
      act(() => first.emit("playing"));
      act(() => first.emit("ended", 600));

      await userEvent.click(await screen.findByRole("button", { name: "Replay" }));

      expect(players.players).toHaveLength(2);
      expect(players.current.options.startSeconds).toBe(0);
      expect(screen.queryByRole("region", { name: "Finished" })).not.toBeInTheDocument();
    });

    it("explains when the video cannot be played here, with a link to YouTube", async () => {
      const { video, players } = setup();
      const player = await playerReady(players);

      act(() => player.fail());

      expect(player.destroyed).toBe(true);
      expect(await screen.findByRole("alert")).toHaveTextContent(
        "This video can’t be played here.",
      );
      expect(screen.getByRole("link", { name: "Watch on YouTube" })).toHaveAttribute(
        "href",
        video.source_url,
      );
    });
  });

  describe("US-4 resume where I left off", () => {
    it("starts where you left off", async () => {
      const { players } = setup(makeProgress(120));

      expect((await playerReady(players)).options.startSeconds).toBe(120);
    });

    it("starts from the beginning when never watched", async () => {
      const { players } = setup(null);

      expect((await playerReady(players)).options.startSeconds).toBe(0);
    });

    it("starts from the beginning when the video was finished", async () => {
      const { players } = setup(makeProgress(590));

      expect((await playerReady(players)).options.startSeconds).toBe(0);
    });

    it("saves the position when you pause", async () => {
      const { video, players } = setup();
      const player = await playerReady(players);

      act(() => player.emit("playing"));
      act(() => player.emit("paused", 42));

      await waitFor(() =>
        expect(db.saves).toEqual([{ videoId: video.id, position: 42, duration: 600 }]),
      );
    });

    it("saves the position when the page is hidden or closed", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      act(() => player.emit("playing"));
      player.currentTime = 77;

      act(() => {
        window.dispatchEvent(new Event("pagehide"));
      });

      await waitFor(() => expect(db.saves.map((s) => s.position)).toEqual([77]));
    });

    it("saves the position when going back to the library", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      act(() => player.emit("playing"));
      player.currentTime = 95;

      await userEvent.click(screen.getByRole("link", { name: /library/i }));

      expect(player.destroyed).toBe(true);
      await waitFor(() => expect(db.saves.map((s) => s.position)).toEqual([95]));
      expect(await screen.findByRole("heading", { name: "Library" })).toBeInTheDocument();
    });
  });
});
