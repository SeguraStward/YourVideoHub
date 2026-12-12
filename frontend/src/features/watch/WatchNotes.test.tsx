import { act, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { AppRoutes } from "../../App";
import type { Note } from "../../api/client";
import { fakePlayerFactory } from "../../test/fakePlayer";
import { renderWithProviders } from "../../test/render";
import { db, makeNote, makeVideo, server } from "../../test/server";

/** US-5 on the watch page, with a fake player and the in-memory backend. */
function setup(notes: (videoId: string) => Note[] = () => []) {
  const video = makeVideo({ title: "Learning Rust" });
  db.videos = [video];
  db.notes = notes(video.id);
  const players = fakePlayerFactory();
  renderWithProviders(<AppRoutes />, { route: `/watch/${video.id}`, createPlayer: players.create });
  return { video, players };
}

async function playerReady(players: ReturnType<typeof fakePlayerFactory>) {
  await waitFor(() => expect(players.players.length).toBeGreaterThan(0));
  return players.current;
}

const noteList = () => screen.findByRole("list", { name: "Your notes" });
const noteBox = () => screen.getByRole("textbox", { name: "New note" });
/** The note box appears once the video has loaded. */
const loaded = () => screen.findByRole("textbox", { name: "New note" });

async function noteItem(text: string) {
  const items = within(await noteList()).getAllByRole("listitem");
  const item = items.find((li) => li.textContent.includes(text));
  if (!item) throw new Error(`No note containing "${text}"`);
  return item;
}

describe("Notes on the watch page (US-5)", () => {
  describe("listing", () => {
    it("lists general notes first, then by timestamp", async () => {
      setup((id) => [
        makeNote({ video_id: id, body: "Later point", timestamp_seconds: 125 }),
        makeNote({ video_id: id, body: "About the whole video" }),
        makeNote({ video_id: id, body: "Early point", timestamp_seconds: 3 }),
      ]);

      const items = within(await noteList()).getAllByRole("listitem");

      expect(items.map((li) => li.querySelector(".note__body")?.textContent)).toEqual([
        "About the whole video",
        "Early point",
        "Later point",
      ]);
      const [general, , later] = items as [HTMLElement, HTMLElement, HTMLElement];
      expect(within(later).getByRole("button", { name: "Play from 2:05" })).toBeInTheDocument();
      expect(within(general).queryByRole("button", { name: /play from/i })).toBeNull();
    });

    it("says when there are no notes yet", async () => {
      setup();

      expect(await screen.findByText(/no notes yet/i)).toBeInTheDocument();
    });

    it("says so when the notes cannot be loaded", async () => {
      server.use(http.get("/api/videos/:id/notes", () => HttpResponse.error()));
      setup();

      expect(await screen.findByText(/could not load your notes/i)).toBeInTheDocument();
    });
  });

  describe("adding", () => {
    it("captures the position when you start writing", async () => {
      const { video, players } = setup();
      const player = await playerReady(players);
      player.currentTime = 83.4;

      await userEvent.click(noteBox());
      player.currentTime = 90; // the video keeps playing while you type
      await userEvent.type(noteBox(), "The borrow checker, explained");
      expect(screen.getByText("at 1:23")).toBeInTheDocument();
      await userEvent.click(screen.getByRole("button", { name: "Add note" }));

      expect(await noteItem("The borrow checker")).toHaveTextContent("1:23");
      expect(db.notes).toMatchObject([
        { video_id: video.id, body: "The borrow checker, explained", timestamp_seconds: 83.4 },
      ]);
      expect(noteBox()).toHaveValue("");
    });

    it("can clear the timestamp to make a general note, and put it back", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      player.currentTime = 30;
      await userEvent.click(noteBox());

      await userEvent.click(screen.getByRole("button", { name: "Remove timestamp" }));
      expect(screen.getByText("General note")).toBeInTheDocument();
      player.currentTime = 45;
      await userEvent.click(screen.getByRole("button", { name: "Use current time" }));
      expect(screen.getByText("at 0:45")).toBeInTheDocument();
      await userEvent.click(screen.getByRole("button", { name: "Remove timestamp" }));
      await userEvent.type(noteBox(), "Whole video");
      await userEvent.click(screen.getByRole("button", { name: "Add note" }));

      await noteItem("Whole video");
      expect(db.notes).toMatchObject([{ body: "Whole video", timestamp_seconds: null }]);
    });

    it("captures a fresh position for the next note", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      player.currentTime = 10;
      await userEvent.type(noteBox(), "First");
      await userEvent.click(screen.getByRole("button", { name: "Add note" }));
      await noteItem("First");

      player.currentTime = 20;
      await userEvent.click(noteBox());
      await userEvent.type(noteBox(), "Second");
      await userEvent.click(screen.getByRole("button", { name: "Add note" }));

      await noteItem("Second");
      expect(db.notes.map((n) => n.timestamp_seconds)).toEqual([10, 20]);
    });

    it("can be saved with Ctrl+Enter, while Enter starts a new line", async () => {
      setup();
      await loaded();
      await userEvent.type(noteBox(), "Line one{Enter}line two{Control>}{Enter}{/Control}");

      await noteItem("line two");
      expect(db.notes).toMatchObject([{ body: "Line one\nline two" }]);
    });

    it("cannot add an empty note", async () => {
      setup();
      await loaded();
      await userEvent.type(noteBox(), "   ");

      expect(screen.getByRole("button", { name: "Add note" })).toBeDisabled();
    });

    it("keeps your text and explains when saving fails", async () => {
      server.use(
        http.post("/api/videos/:id/notes", () =>
          HttpResponse.json(
            { title: "Unprocessable", status: 422, code: "invalid_note", detail: "Too long." },
            { status: 422 },
          ),
        ),
      );
      setup();
      await loaded();
      await userEvent.type(noteBox(), "Some text");
      await userEvent.click(screen.getByRole("button", { name: "Add note" }));

      expect(await screen.findByRole("alert")).toHaveTextContent("Too long.");
      expect(noteBox()).toHaveValue("Some text");
    });

    it("makes a general note when there is no player (after the video ended)", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      act(() => player.emit("playing"));
      act(() => player.emit("ended", 600));
      await screen.findByRole("region", { name: "Finished" });

      await userEvent.click(noteBox());

      expect(screen.getByText("General note")).toBeInTheDocument();
    });
  });

  describe("seeking", () => {
    it("clicking a timestamp seeks the player there and plays", async () => {
      const { players } = setup((id) => [
        makeNote({ video_id: id, body: "Key idea", timestamp_seconds: 125 }),
      ]);
      const player = await playerReady(players);

      await userEvent.click(
        within(await noteItem("Key idea")).getByRole("button", { name: "Play from 2:05" }),
      );

      expect(player.calls).toEqual(["seek 125", "play"]);
    });

    it("starts a new player there when the video has ended", async () => {
      const { players } = setup((id) => [
        makeNote({ video_id: id, body: "Key idea", timestamp_seconds: 125 }),
      ]);
      const first = await playerReady(players);
      act(() => first.emit("playing"));
      act(() => first.emit("ended", 600));

      await userEvent.click(
        within(await noteItem("Key idea")).getByRole("button", { name: "Play from 2:05" }),
      );

      expect(players.players).toHaveLength(2);
      expect(players.current.options.startSeconds).toBe(125);
    });
  });

  describe("editing and deleting", () => {
    it("edits a note's text", async () => {
      setup((id) => [makeNote({ video_id: id, body: "Draft", timestamp_seconds: 60 })]);

      await userEvent.click(within(await noteItem("Draft")).getByRole("button", { name: "Edit" }));
      const box = screen.getByRole("textbox", { name: "Edit note" });
      await userEvent.clear(box);
      await userEvent.type(box, "Final wording");
      await userEvent.click(screen.getByRole("button", { name: "Save" }));

      expect(await noteItem("Final wording")).toHaveTextContent("1:00");
      expect(db.notes).toMatchObject([{ body: "Final wording", timestamp_seconds: 60 }]);
    });

    it("can turn a timed note into a general note", async () => {
      setup((id) => [makeNote({ video_id: id, body: "Point", timestamp_seconds: 60 })]);

      await userEvent.click(within(await noteItem("Point")).getByRole("button", { name: "Edit" }));
      const form = screen.getByRole("form", { name: "Edit note" });
      await userEvent.click(within(form).getByRole("button", { name: "Remove timestamp" }));
      await userEvent.click(within(form).getByRole("button", { name: "Save" }));

      await waitFor(() => expect(db.notes).toMatchObject([{ timestamp_seconds: null }]));
      expect(
        within(await noteItem("Point")).queryByRole("button", { name: /play from/i }),
      ).toBeNull();
    });

    it("cancelling an edit (button or Esc) keeps the note as it was", async () => {
      setup((id) => [makeNote({ video_id: id, body: "Original" })]);

      await userEvent.click(
        within(await noteItem("Original")).getByRole("button", { name: "Edit" }),
      );
      await userEvent.type(screen.getByRole("textbox", { name: "Edit note" }), " changed");
      await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
      await userEvent.click(
        within(await noteItem("Original")).getByRole("button", { name: "Edit" }),
      );
      await userEvent.type(screen.getByRole("textbox", { name: "Edit note" }), " again{Escape}");

      expect(screen.queryByRole("textbox", { name: "Edit note" })).toBeNull();
      expect(await noteItem("Original")).not.toHaveTextContent("changed");
      expect(db.notes).toMatchObject([{ body: "Original" }]);
    });

    it("deletes a note after you confirm", async () => {
      setup((id) => [
        makeNote({ video_id: id, body: "Keep me" }),
        makeNote({ video_id: id, body: "Remove me" }),
      ]);
      const item = await noteItem("Remove me");

      await userEvent.click(within(item).getByRole("button", { name: "Delete" }));
      await userEvent.click(within(item).getByRole("button", { name: "Keep" }));
      expect(db.notes).toHaveLength(2);
      await userEvent.click(within(item).getByRole("button", { name: "Delete" }));
      await userEvent.click(within(item).getByRole("button", { name: "Confirm delete" }));

      await waitFor(() => expect(screen.queryByText("Remove me")).toBeNull());
      expect(db.notes.map((n) => n.body)).toEqual(["Keep me"]);
    });
  });

  describe("keyboard", () => {
    it("n pauses the player and focuses the note box, without typing an n", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      act(() => player.emit("playing", 50));

      await userEvent.keyboard("n");

      expect(player.calls).toEqual(["pause"]);
      expect(noteBox()).toHaveFocus();
      expect(noteBox()).toHaveValue("");
      expect(screen.getByText("at 0:50")).toBeInTheDocument();
    });

    it("n while typing is just a letter", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      act(() => player.emit("playing"));

      await userEvent.type(noteBox(), "nan");

      expect(noteBox()).toHaveValue("nan");
      expect(player.calls).toEqual([]);
    });

    it("n with a modifier key is left to the browser", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      act(() => player.emit("playing"));

      await userEvent.keyboard("{Control>}n{/Control}");

      expect(player.calls).toEqual([]);
      expect(noteBox()).not.toHaveFocus();
    });

    it("Esc returns to the player and resumes the video that n paused", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      act(() => player.emit("playing"));
      await userEvent.keyboard("n");
      act(() => player.emit("paused"));

      await userEvent.keyboard("{Escape}");

      expect(screen.getByRole("region", { name: "Video player" })).toHaveFocus();
      expect(player.calls).toEqual(["pause", "play"]);
    });

    it("Esc does not start a video that was already paused", async () => {
      const { players } = setup();
      const player = await playerReady(players);
      act(() => player.emit("playing"));
      act(() => player.emit("paused"));
      await userEvent.keyboard("n");

      await userEvent.keyboard("{Escape}");

      expect(screen.getByRole("region", { name: "Video player" })).toHaveFocus();
      expect(player.calls).toEqual(["pause"]);
    });
  });
});
