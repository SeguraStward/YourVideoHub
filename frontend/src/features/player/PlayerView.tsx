import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { saveProgress, type Video } from "../../api/client";
import type { Player, PlayerState } from "./player";
import { usePlayerFactory } from "./playerFactory";
import { ProgressTracker } from "./progressTracker";

interface Props {
  video: Video;
  startSeconds: number;
  onEnded(): void;
  onUnplayable(): void;
  /** Gets the live player once it is built, and `null` once it is gone (e.g. for notes). */
  onPlayer?(player: Player | null): void;
  onStateChange?(state: PlayerState): void;
}

/**
 * Mounts a player and saves progress while it lives (US-4). Unmounting it removes the
 * player from the page entirely, which is how the end screen is avoided (ADR-0005).
 */
export function PlayerView({
  video,
  startSeconds,
  onEnded,
  onUnplayable,
  onPlayer,
  onStateChange,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const createPlayer = usePlayerFactory();
  const queryClient = useQueryClient();
  // Read the latest callbacks without re-creating the player when they change.
  const callbacks = useRef({ onEnded, onUnplayable, onPlayer, onStateChange });
  useEffect(() => {
    callbacks.current = { onEnded, onUnplayable, onPlayer, onStateChange };
  });

  const { id, external_id: externalId } = video;

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    // The player's events need the tracker, and the tracker needs the player.
    const live: { tracker?: ProgressTracker } = {};

    const player = createPlayer(container, {
      videoId: externalId,
      startSeconds,
      events: {
        onStateChange: (state) => {
          live.tracker?.onStateChange(state);
          callbacks.current.onStateChange?.(state);
          if (state === "ended") callbacks.current.onEnded();
        },
        onError: () => callbacks.current.onUnplayable(),
      },
    });
    // A failed save is not worth interrupting the video for: the next one retries.
    const tracker = new ProgressTracker(player, (position, duration, options) =>
      saveProgress(id, position, duration, options).catch(() => undefined),
    );
    live.tracker = tracker;
    callbacks.current.onPlayer?.(player);

    const saveNow = () => void tracker.flush({ keepalive: true });
    const onVisibilityChange = () => {
      if (document.visibilityState === "hidden") saveNow();
    };
    window.addEventListener("pagehide", saveNow);
    document.addEventListener("visibilitychange", onVisibilityChange);

    return () => {
      window.removeEventListener("pagehide", saveNow);
      document.removeEventListener("visibilitychange", onVisibilityChange);
      callbacks.current.onPlayer?.(null);
      tracker.stop();
      const saved = tracker.flush({ keepalive: true });
      player.destroy();
      // Refresh the library's progress bars once the last position is stored.
      void saved.then(() => queryClient.invalidateQueries({ queryKey: ["videos"] }));
    };
  }, [createPlayer, queryClient, id, externalId, startSeconds]);

  return <div ref={containerRef} className="player" />;
}
