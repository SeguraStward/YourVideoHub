import type { Player, PlayerState } from "./player";

export const SAVE_EVERY_MS = 10_000;

export type SaveProgress = (
  positionSeconds: number,
  durationSeconds: number,
  options: { keepalive: boolean },
) => Promise<void>;

/**
 * Decides *when* to save watch progress (US-4). It knows nothing about React,
 * YouTube or HTTP: it reads a Player and calls `save`.
 */
export class ProgressTracker {
  private timer: ReturnType<typeof setInterval> | undefined;
  private started = false;
  private lastSaved: number | undefined;

  constructor(
    private readonly player: Player,
    private readonly save: SaveProgress,
  ) {}

  onStateChange(state: PlayerState): void {
    if (state === "playing") {
      this.started = true;
      this.timer ??= setInterval(() => void this.flush(), SAVE_EVERY_MS);
      return;
    }
    this.stop();
    if (state === "ended") {
      void this.saveAt(this.player.getDuration(), { keepalive: false });
    } else if (state === "paused" || state === "buffering") {
      void this.flush();
    }
  }

  /** Save the current position now (on pause, page hide, or leaving the page). */
  flush(options: { keepalive: boolean } = { keepalive: false }): Promise<void> {
    return this.saveAt(this.player.getCurrentTime(), options);
  }

  stop(): void {
    clearInterval(this.timer);
    this.timer = undefined;
  }

  private saveAt(position: number, options: { keepalive: boolean }): Promise<void> {
    const duration = this.player.getDuration();
    // Opening a video is not watching it, and a broken player reports a duration of 0.
    if (!this.started || !(duration > 0) || position === this.lastSaved) {
      return Promise.resolve();
    }
    this.lastSaved = position;
    return this.save(position, duration, options);
  }
}
