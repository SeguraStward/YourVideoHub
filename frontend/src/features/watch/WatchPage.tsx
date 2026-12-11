import { useState } from "react";
import { Link, useParams } from "react-router";
import { ApiError, type Video } from "../../api/client";
import { PlayerView } from "../player/PlayerView";
import { useVideo } from "./queries";

type Stage =
  | { name: "watching"; startSeconds: number; attempt: number }
  | { name: "finished"; attempt: number }
  | { name: "unplayable"; attempt: number };

function Watch({ video }: { video: Video }) {
  const [stage, setStage] = useState<Stage>(() => ({
    name: "watching",
    startSeconds: video.progress?.resume_position_seconds ?? 0,
    attempt: 0,
  }));

  return (
    <>
      <div className="watch__stage">
        {stage.name === "watching" && (
          <PlayerView
            key={stage.attempt}
            video={video}
            startSeconds={stage.startSeconds}
            onEnded={() => setStage({ name: "finished", attempt: stage.attempt })}
            onUnplayable={() => setStage({ name: "unplayable", attempt: stage.attempt })}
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
