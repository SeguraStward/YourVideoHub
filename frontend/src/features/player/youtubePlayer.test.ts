import type { PlayerEvents, PlayerState } from "./player";
import type { YouTubeNamespace, YTPlayerOptions } from "./youtubePlayer";

/** A stand-in for the `YT` global that https://www.youtube.com/iframe_api defines. */
class FakeYTPlayer {
  static created: FakeYTPlayer[] = [];
  destroyed = false;
  time = 0;
  readonly calls: string[] = [];

  constructor(
    readonly element: HTMLElement,
    readonly options: YTPlayerOptions,
  ) {
    FakeYTPlayer.created.push(this);
  }
  playVideo() {
    this.calls.push("play");
  }
  pauseVideo() {
    this.calls.push("pause");
  }
  seekTo(seconds: number, allowSeekAhead: boolean) {
    this.calls.push(`seek ${seconds} ${allowSeekAhead}`);
  }
  getCurrentTime() {
    return this.time;
  }
  getDuration() {
    return 600;
  }
  destroy() {
    this.destroyed = true;
  }
  /** Simulate YouTube calling back. */
  ready() {
    this.options.events.onReady({ target: this });
  }
  state(data: number) {
    this.options.events.onStateChange({ data, target: this });
  }
  error(data: number) {
    this.options.events.onError({ data, target: this });
  }
}

const fakeYT = { Player: FakeYTPlayer } as unknown as YouTubeNamespace;

type Win = Window & { YT?: YouTubeNamespace; onYouTubeIframeAPIReady?: () => void };
const win = window as Win;

function recorder() {
  const states: PlayerState[] = [];
  let errors = 0;
  const events: PlayerEvents = {
    onStateChange: (s) => states.push(s),
    onError: () => errors++,
  };
  return { events, states, errors: () => errors };
}

async function load() {
  vi.resetModules(); // the module caches the loading promise
  return import("./youtubePlayer");
}

function firstYT(): FakeYTPlayer {
  const player = FakeYTPlayer.created[0];
  if (!player) throw new Error("No YouTube player was created");
  return player;
}

function loaderScript(): HTMLScriptElement {
  const script = document.head.querySelector("script");
  if (!script) throw new Error("The API script was not added");
  return script;
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("createYouTubePlayer", () => {
  beforeEach(() => {
    FakeYTPlayer.created = [];
    delete win.YT;
    delete win.onYouTubeIframeAPIReady;
    document.head.querySelectorAll("script").forEach((s) => s.remove());
  });

  it("loads the IFrame API script from YouTube only once", async () => {
    const { createYouTubePlayer } = await load();
    const container = document.createElement("div");

    createYouTubePlayer(container, { videoId: "a", startSeconds: 0, events: recorder().events });
    createYouTubePlayer(container, { videoId: "b", startSeconds: 0, events: recorder().events });

    const scripts = document.head.querySelectorAll("script");
    expect(scripts).toHaveLength(1);
    expect(scripts[0]?.src).toBe("https://www.youtube.com/iframe_api");

    win.YT = fakeYT;
    win.onYouTubeIframeAPIReady?.();
    await flush();
    expect(FakeYTPlayer.created).toHaveLength(2);
  });

  it("uses the privacy-enhanced host with no related videos and the start position", async () => {
    win.YT = fakeYT;
    const { createYouTubePlayer } = await load();

    createYouTubePlayer(document.createElement("div"), {
      videoId: "dQw4w9WgXcQ",
      startSeconds: 120.7,
      events: recorder().events,
    });
    await flush();

    const { options } = firstYT();
    expect(options.host).toBe("https://www.youtube-nocookie.com");
    expect(options.videoId).toBe("dQw4w9WgXcQ");
    expect(options.playerVars).toMatchObject({
      rel: 0,
      playsinline: 1,
      start: 120,
      iv_load_policy: 3,
      origin: window.location.origin,
    });
    expect(options.playerVars).not.toHaveProperty("autoplay");
  });

  it("builds the iframe in a child element, leaving the container to React", async () => {
    win.YT = fakeYT;
    const { createYouTubePlayer } = await load();
    const container = document.createElement("div");

    createYouTubePlayer(container, { videoId: "a", startSeconds: 0, events: recorder().events });
    await flush();

    expect(firstYT().element.parentElement).toBe(container);
  });

  it("translates YouTube's numeric states", async () => {
    win.YT = fakeYT;
    const { createYouTubePlayer } = await load();
    const rec = recorder();
    createYouTubePlayer(document.createElement("div"), {
      videoId: "a",
      startSeconds: 0,
      events: rec.events,
    });
    await flush();

    for (const code of [-1, 1, 3, 2, 0, 5]) firstYT().state(code);

    expect(rec.states).toEqual([
      "unstarted",
      "playing",
      "buffering",
      "paused",
      "ended",
      "unstarted",
    ]);
  });

  it.each([2, 5, 100, 101, 150])("reports error %i as unplayable", async (code) => {
    win.YT = fakeYT;
    const { createYouTubePlayer } = await load();
    const rec = recorder();
    createYouTubePlayer(document.createElement("div"), {
      videoId: "a",
      startSeconds: 0,
      events: rec.events,
    });
    await flush();

    firstYT().error(code);

    expect(rec.errors()).toBe(1);
  });

  it("forwards controls once ready and reads 0 before that", async () => {
    win.YT = fakeYT;
    const { createYouTubePlayer } = await load();
    const player = createYouTubePlayer(document.createElement("div"), {
      videoId: "a",
      startSeconds: 0,
      events: recorder().events,
    });

    expect(player.getCurrentTime()).toBe(0);
    expect(player.getDuration()).toBe(0);
    player.play(); // ignored: not ready yet

    await flush();
    const yt = firstYT();
    yt.ready();
    yt.time = 33;
    player.play();
    player.pause();
    player.seekTo(90);

    expect(yt.calls).toEqual(["play", "pause", "seek 90 true"]);
    expect(player.getCurrentTime()).toBe(33);
    expect(player.getDuration()).toBe(600);
  });

  it("never creates a player that was destroyed while the API was loading", async () => {
    const { createYouTubePlayer } = await load();
    const player = createYouTubePlayer(document.createElement("div"), {
      videoId: "a",
      startSeconds: 0,
      events: recorder().events,
    });

    player.destroy();
    win.YT = fakeYT;
    win.onYouTubeIframeAPIReady?.();
    await flush();

    expect(FakeYTPlayer.created).toHaveLength(0);
  });

  it("destroys the YouTube player and its element", async () => {
    win.YT = fakeYT;
    const { createYouTubePlayer } = await load();
    const container = document.createElement("div");
    const player = createYouTubePlayer(container, {
      videoId: "a",
      startSeconds: 0,
      events: recorder().events,
    });
    await flush();

    player.destroy();
    player.destroy();

    expect(firstYT().destroyed).toBe(true);
    expect(container.children).toHaveLength(0);
  });

  it("reports an error when the API script cannot load (offline, blocked)", async () => {
    const { createYouTubePlayer } = await load();
    const rec = recorder();
    createYouTubePlayer(document.createElement("div"), {
      videoId: "a",
      startSeconds: 0,
      events: rec.events,
    });

    loaderScript().dispatchEvent(new Event("error"));
    await flush();

    expect(rec.errors()).toBe(1);
  });
});
