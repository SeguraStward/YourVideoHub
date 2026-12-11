/**
 * The one interface every player implements (ADR-0005), so progress saving and,
 * later, note seeking are written once: `YouTubePlayer` now, `LocalPlayer` in M6.
 */
export type PlayerState = "unstarted" | "playing" | "paused" | "buffering" | "ended";

export interface Player {
  play(): void;
  pause(): void;
  seekTo(seconds: number): void;
  /** Seconds from the start; 0 until the player is ready. */
  getCurrentTime(): number;
  /** Seconds; 0 until known (and for videos that cannot be played). */
  getDuration(): number;
  /** Remove the player from the page. Safe to call more than once. */
  destroy(): void;
}

export interface PlayerEvents {
  onStateChange(state: PlayerState): void;
  /** The video cannot be played here (removed, private, or embedding disabled). */
  onError(): void;
}

export interface PlayerOptions {
  /** The provider's id, e.g. the 11-character YouTube id. */
  videoId: string;
  startSeconds: number;
  events: PlayerEvents;
}

/** Builds a player inside `container`, which the player owns until `destroy()`. */
export type CreatePlayer = (container: HTMLElement, options: PlayerOptions) => Player;
