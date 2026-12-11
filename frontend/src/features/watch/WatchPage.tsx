import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router";
import { ApiError, type Video } from "../../api/client";
import { NotesPanel } from "../notes/NotesPanel";
import type { Player } from "../player/player";
import { PlayerView } from "../player/PlayerView";
import { useVideo } from "./queries";

type Stage =
  | { name: "watching"; startSeconds: number; attempt: number }
  | { name: "finished"; attempt: number }
  | { name: "unplayable"; attempt: number };

/** Keys typed into a field are text, not shortcuts. */
function isTyping(target: EventTarget | null): boolean {
  return (
    target instanceof HTMLElement &&
    (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))
  );
}

function Watch({ video }: { video: Video }) {
  const [stage, setStage] = useState<Stage>(() => ({
    name: "watching",
    startSeconds: video.progress?.resume_position_seconds ?? 0,
    attempt: 0,
  }));
  const playerRef = useRef<Player | null>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const noteBoxRef = useRef<HTMLTextAreaElement>(null);
  const playing = useRef(false);
  // Esc resumes the video only when `n` is what paused it.
  const resumeOnEscape = useRef(false);

  // US-5: `n` pauses and opens the note box. Keys pressed inside the YouTube player go to
  // its iframe, which the browser keeps out of reach, so `n` works when the page has focus.
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== "n" && event.key !== "N") return;
      if (event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return;
      if (isTyping(event.target)) return;
      event.preventDefault(); // or the n lands in the box that just got focus
      resumeOnEscape.current = playing.current;
      playerRef.current?.pause();
      noteBoxRef.current?.focus();
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, []);

  function backToVideo() {
    stageRef.current?.focus();
    if (resumeOnEscape.current) playerRef.current?.play();
    resumeOnEscape.current = false;
  }

  function seek(seconds: number) {
    const player = playerRef.current;
    if (player) {
      player.seekTo(seconds);
      player.play();
    } else {
      // The video ended or failed, so its player is gone: start a new one there.
      setStage((s) => ({ name: "watching", startSeconds: seconds, attempt: s.attempt + 1 }));
    }
  }

  return (
    <>
      <div
        className="watch__stage"
        ref={stageRef}
        tabIndex={-1}
        role="region"
        aria-label="Video player"
      >
        {stage.name === "watching" && (
          <PlayerView
            key={stage.attempt}
            video={video}
            startSeconds={stage.startSeconds}
            onEnded={() => setStage({ name: "finished", attempt: stage.attempt })}
            onUnplayable={() => setStage({ name: "unplayable", attempt: stage.attempt })}
            onPlayer={(player) => {
              playerRef.current = player;
              if (!player) playing.current = false;
            }}
            onStateChange={(state) => {
              playing.current = state === "playing" || state === "buffering";
              // Resumed some other way (e.g. clicked the video): nothing left for Esc to do.
              if (playing.current) resumeOnEscape.current = false;
            }}
          />
        )}
        {stage.name === "finished" && (
          <section className="watch__screen" aria-labelledby="finished-heading">
            <h3 id="finished-heading">Finished</h3>
            <div className="watch__actions">
              <Link to="/">Back to library</Link>
              <button
                type="button"
                onClick={() =>
                  setStage({ name: "watching", startSeconds: 0, attempt: stage.attempt + 1 })
                }
              >
                Replay
              </button>
            </div>
          </section>
        )}
        {stage.name === "unplayable" && (
          <div className="watch__screen" role="alert">
            <p>This video can’t be played here.</p>
            <p className="muted">
              It may have been removed or made private, or its owner doesn’t allow embedding.
            </p>
            <a href={video.source_url} target="_blank" rel="noreferrer">
              Watch on YouTube
            </a>
          </div>
        )}
      </div>
      <h2 className="watch__title">{video.title}</h2>
      <p className="muted">{video.channel}</p>
      <NotesPanel
        videoId={video.id}
        currentTime={() => playerRef.current?.getCurrentTime() ?? null}
        onSeek={seek}
        onEscape={backToVideo}
        noteBoxRef={noteBoxRef}
      />
    </>
  );
}

export function WatchPage() {
  const { id = "" } = useParams();
  const video = useVideo(id);

  let content;
  if (video.isPending) {
    content = <p className="muted">Loading…</p>;
  } else if (video.isError) {
    const notFound = video.error instanceof ApiError && video.error.status === 404;
    content = (
      <p className="error" role="alert">
        {notFound ? "This video is not in your library." : "Could not load this video."}
      </p>
    );
  } else {
    content = <Watch key={video.data.id} video={video.data} />;
  }

  return (
    <article className="watch">
      <Link to="/" className="watch__back">
        ← Library
      </Link>
      {content}
    </article>
  );
}
