import { FakePlayer } from "../../test/fakePlayer";
import { ProgressTracker, type SaveProgress } from "./progressTracker";

/** US-4: save the position every 10 s, on pause, on seek and when leaving the page. */
describe("ProgressTracker", () => {
  let player: FakePlayer;
  let saves: { position: number; duration: number; keepalive: boolean }[];
  let tracker: ProgressTracker;

  beforeEach(() => {
    vi.useFakeTimers();
    player = new FakePlayer({
      videoId: "dQw4w9WgXcQ",
      startSeconds: 0,
      events: { onStateChange: () => {}, onError: () => {} },
    });
    saves = [];
    const save: SaveProgress = (position, duration, { keepalive }) => {
      saves.push({ position, duration, keepalive });
      return Promise.resolve();
    };
    tracker = new ProgressTracker(player, save);
  });

  afterEach(() => {
    tracker.stop();
    vi.useRealTimers();
  });

  const positions = () => saves.map((s) => s.position);

  it("saves nothing if the video was opened but never played", async () => {
    tracker.onStateChange("unstarted");
    await tracker.flush();

    expect(saves).toEqual([]);
  });

  it("saves every 10 seconds while playing", () => {
    tracker.onStateChange("playing");
    player.currentTime = 10;
    vi.advanceTimersByTime(10_000);
    player.currentTime = 20;
    vi.advanceTimersByTime(10_000);

    expect(positions()).toEqual([10, 20]);
  });

  it("saves on pause and stops the 10 second saves", () => {
    tracker.onStateChange("playing");
    player.currentTime = 42;
    tracker.onStateChange("paused");
    vi.advanceTimersByTime(60_000);

    expect(positions()).toEqual([42]);
  });

  it("saves when seeking, which the player reports as buffering", () => {
    tracker.onStateChange("playing");
    player.currentTime = 300;
    tracker.onStateChange("buffering");

    expect(positions()).toEqual([300]);
  });

  it("saves the full duration when the video ends, so it counts as completed", () => {
    tracker.onStateChange("playing");
    player.currentTime = 599.2;
    tracker.onStateChange("ended");
    vi.advanceTimersByTime(60_000);

    expect(saves).toEqual([{ position: 600, duration: 600, keepalive: false }]);
  });

  it("never saves while the duration is unknown (a broken player reports 0)", () => {
    player.duration = 0;
    tracker.onStateChange("playing");
    vi.advanceTimersByTime(10_000);
    tracker.onStateChange("paused");

    expect(saves).toEqual([]);
  });

  it("does not send the same position twice", async () => {
    tracker.onStateChange("playing");
    player.currentTime = 42;
    tracker.onStateChange("paused");
    await tracker.flush();

    expect(positions()).toEqual([42]);
  });

  it("flushes with keepalive when the page is being hidden or closed", async () => {
    tracker.onStateChange("playing");
    player.currentTime = 77;
    await tracker.flush({ keepalive: true });

    expect(saves).toEqual([{ position: 77, duration: 600, keepalive: true }]);
  });

  it("keeps saving after a replay, even at a position saved before", () => {
    tracker.onStateChange("playing");
    player.currentTime = 600;
    tracker.onStateChange("ended");
    tracker.onStateChange("playing");
    player.currentTime = 10;
    vi.advanceTimersByTime(10_000);

    expect(positions()).toEqual([600, 10]);
  });

  it("stop() ends the 10 second saves", () => {
    tracker.onStateChange("playing");
    tracker.stop();
    player.currentTime = 10;
    vi.advanceTimersByTime(30_000);

    expect(saves).toEqual([]);
  });
});
