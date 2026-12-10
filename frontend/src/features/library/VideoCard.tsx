import type { Video } from "../../api/client";

const MODE_LABEL: Record<Video["playback_mode"], string> = { embedded: "Online" };

export function VideoCard({ video }: { video: Video }) {
  return (
    <article className="video-card" aria-label={video.title}>
      <div className="video-card__thumb">
        {video.thumbnail_url && <img src={video.thumbnail_url} alt="" loading="lazy" />}
        <span className="video-card__badge">{MODE_LABEL[video.playback_mode]}</span>
      </div>
      <h3 className="video-card__title">{video.title}</h3>
      <p className="video-card__channel">{video.channel}</p>
    </article>
  );
}
