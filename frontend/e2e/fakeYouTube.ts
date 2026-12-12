import type { Page } from "@playwright/test";

/**
 * A stand-in for https://www.youtube.com/iframe_api, served by intercepting that request.
 * Everything else is real: our player adapter, the CSP, the API and the database.
 * The test drives it through `window.__fakeYT` (YouTube's numeric states: 1 playing,
 * 2 paused, 0 ended).
 */
const FAKE_IFRAME_API = `
(() => {
  const players = [];
  class Player {
    constructor(element, options) {
      this.options = options;
      this.time = options.playerVars.start || 0;
      this.element = document.createElement("div");
      this.element.className = "fake-youtube";
      this.element.textContent = "Fake YouTube player: " + options.videoId;
      this.element.dataset.start = String(options.playerVars.start);
      element.replaceWith(this.element);
      players.push(this);
      setTimeout(() => options.events.onReady({ target: this }), 0);
    }
    playVideo() { this.emit(1); }
    pauseVideo() { this.emit(2); }
    seekTo(seconds) { this.time = seconds; }
    getCurrentTime() { return this.time; }
    getDuration() { return 600; }
    destroy() { this.element.remove(); }
    emit(state) { this.options.events.onStateChange({ data: state, target: this }); }
    fail(code) { this.options.events.onError({ data: code, target: this }); }
  }
  window.YT = { Player };
  window.__fakeYT = {
    get current() { return players[players.length - 1]; },
    get count() { return players.length; },
  };
  window.onYouTubeIframeAPIReady && window.onYouTubeIframeAPIReady();
})();
`;

export async function useFakeYouTube(page: Page): Promise<void> {
  await page.route("https://www.youtube.com/iframe_api", (route) =>
    route.fulfill({ contentType: "text/javascript", body: FAKE_IFRAME_API }),
  );
}

interface FakePlayerHandle {
  time: number;
  emit(state: number): void;
  fail(code: number): void;
}

/** Run `action` against the current fake player inside the page. */
export async function onPlayer(
  page: Page,
  action: "play" | "pause" | "end" | "fail",
  at?: number,
): Promise<void> {
  await page.waitForFunction(() => (globalThis as unknown as { __fakeYT?: object }).__fakeYT);
  await page.evaluate(
    ([action, at]) => {
      const player = (globalThis as unknown as { __fakeYT: { current: FakePlayerHandle } }).__fakeYT
        .current;
      if (at !== undefined) player.time = at;
      if (action === "play") player.emit(1);
      if (action === "pause") player.emit(2);
      if (action === "end") player.emit(0);
      if (action === "fail") player.fail(150);
    },
    [action, at] as const,
  );
}

/** The current fake player's position, in seconds. */
export async function playerTime(page: Page): Promise<number> {
  return page.evaluate(
    () =>
      (globalThis as unknown as { __fakeYT: { current: FakePlayerHandle } }).__fakeYT.current.time,
  );
}
