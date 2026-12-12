import type { CreatePlayer, Player, PlayerOptions, PlayerState } from "../features/player/player";

/** A scriptable stand-in for a real player (ADR-0009: fakes over mocks). */
export class FakePlayer implements Player {
  currentTime: number;
  duration = 600;
  destroyed = false;
  readonly calls: string[] = [];

  constructor(readonly options: PlayerOptions) {
    this.currentTime = options.startSeconds;
  }

  play() {
    this.calls.push("play");
  }
  pause() {
    this.calls.push("pause");
  }
  seekTo(seconds: number) {
    this.calls.push(`seek ${seconds}`);
    this.currentTime = seconds;
  }
  getCurrentTime() {
    return this.currentTime;
  }
  getDuration() {
    return this.duration;
  }
  destroy() {
    this.destroyed = true;
  }

  /** Simulate the player changing state, optionally after moving to `at` seconds. */
  emit(state: PlayerState, at?: number) {
    if (at !== undefined) this.currentTime = at;
    this.options.events.onStateChange(state);
  }

  fail() {
    this.options.events.onError();
  }
}

/** A CreatePlayer that records every player it builds. */
export function fakePlayerFactory() {
  const players: FakePlayer[] = [];
  const create: CreatePlayer = (_container, options) => {
    const player = new FakePlayer(options);
    players.push(player);
    return player;
  };
  return {
    create,
    players,
    get current(): FakePlayer {
      const player = players.at(-1);
      if (!player) throw new Error("No player was created");
      return player;
    },
  };
}
