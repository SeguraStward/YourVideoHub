import type { CreatePlayer, Player, PlayerState } from "./player";

/*
 * The YouTube IFrame Player API (ADR-0005), behind our Player interface.
 * Only the small part of the `YT` global that we use is typed here.
 * Reference: https://developers.google.com/youtube/iframe_api_reference
 */

interface YTEvent<T = undefined> {
  data: T;
  target: YTPlayer;
}

export interface YTPlayer {
  playVideo(): void;
  pauseVideo(): void;
  seekTo(seconds: number, allowSeekAhead: boolean): void;
  getCurrentTime(): number;
  getDuration(): number;
  destroy(): void;
}

export interface YTPlayerOptions {
  host: string;
  videoId: string;
  playerVars: Record<string, string | number>;
  events: {
    onReady(event: { target: YTPlayer }): void;
    onStateChange(event: YTEvent<number>): void;
    onError(event: YTEvent<number>): void;
  };
}

export interface YouTubeNamespace {
  Player: new (element: HTMLElement, options: YTPlayerOptions) => YTPlayer;
}

declare global {
  interface Window {
    YT?: YouTubeNamespace;
    onYouTubeIframeAPIReady?: () => void;
  }
}

const API_SRC = "https://www.youtube.com/iframe_api";
const HOST = "https://www.youtube-nocookie.com";

const STATES: Record<number, PlayerState> = {
  [-1]: "unstarted",
  0: "ended",
  1: "playing",
  2: "paused",
  3: "buffering",
  5: "unstarted", // "video cued"
};

let api: Promise<YouTubeNamespace> | undefined;

function loadApi(): Promise<YouTubeNamespace> {
  if (window.YT?.Player) return Promise.resolve(window.YT);
  api ??= new Promise<YouTubeNamespace>((resolve, reject) => {
    const previous = window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady = () => {
      previous?.();
      if (window.YT) resolve(window.YT);
    };
    const script = document.createElement("script");
    script.src = API_SRC;
    script.async = true;
    script.onerror = () => {
      api = undefined; // allow a retry on the next player
      script.remove();
      reject(new Error("Could not load the YouTube player"));
    };
    document.head.append(script);
  });
  return api;
}

export const createYouTubePlayer: CreatePlayer = (container, { videoId, startSeconds, events }) => {
  // YouTube replaces the element it is given with an iframe; give it a child we own,
  // so React keeps full control of `container`.
  const element = document.createElement("div");
  container.append(element);
  let yt: YTPlayer | undefined;
  let ready = false;
  let destroyed = false;

  loadApi().then(
    (YT) => {
      if (destroyed) return;
      yt = new YT.Player(element, {
        host: HOST,
        videoId,
        playerVars: {
          rel: 0, // related videos only from the same channel
          playsinline: 1,
          iv_load_policy: 3, // no annotations
          start: Math.floor(startSeconds),
          origin: window.location.origin,
        },
        events: {
          onReady: () => {
            ready = true;
          },
          onStateChange: ({ data }) => {
            const state = STATES[data];
            if (state) events.onStateChange(state);
          },
          // 2 bad id, 5 HTML5 error, 100 not found, 101/150 embedding disabled (or removed).
          onError: () => events.onError(),
        },
      });
    },
    () => {
      if (!destroyed) events.onError();
    },
  );

  const whenReady = (action: (player: YTPlayer) => void) => {
    if (ready && yt) action(yt);
  };

  const player: Player = {
    play: () => whenReady((p) => p.playVideo()),
    pause: () => whenReady((p) => p.pauseVideo()),
    seekTo: (seconds) => whenReady((p) => p.seekTo(seconds, true)),
    getCurrentTime: () => (ready && yt ? yt.getCurrentTime() : 0),
    getDuration: () => (ready && yt ? yt.getDuration() : 0),
    destroy: () => {
      if (destroyed) return;
      destroyed = true;
      yt?.destroy();
      container.replaceChildren();
    },
  };
  return player;
};
