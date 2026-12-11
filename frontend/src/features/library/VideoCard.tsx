import { Link } from "react-router";
import type { Video } from "../../api/client";

const MODE_LABEL: Record<Video["playback_mode"], string> = { embedded: "Online" };

function Progress({ progress }: { progress: NonNullable<Video["progress"]> }) {
  if (progress.completed) return <span className="video-card__watched">Watched</span>;
  const percent = Math.round((100 * progress.position_seconds) / progress.duration_seconds);
  if (percent <= 0) return null;
  return (
    <div
      className="video-card__progress"
      role="progressbar"
      aria-label="Watched"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={percent}
    >
      <span style={{ width: `${percent}%` }} />
    </div>
  );
}

export function VideoCard({ video }: { video: Video }) {
  return (
    <article className="video-card" aria-label={video.title}>
      <div className="video-card__thumb">
        {video.thumbnail_url && <img src={video.thumbnail_url} alt="" loading="lazy" />}
        <span className="video-card__badge">{MODE_LABEL[video.playback_mode]}</span>
        {video.progress && <Progress progress={video.progress} />}
      </div>
      <h3 className="video-card__title">
        {/* Its ::after covers the whole card, so all of it is clickable (see App.css). */}
        <Link to={`/watch/${video.id}`} className="video-card__link">
          {video.title}
        </Link>
      </h3>
      <p className="video-card__channel">{video.channel}</p>
    </article>
  );
}
