import { AddVideoForm } from "./AddVideoForm";
import { useContinueWatching, useVideos } from "./queries";
import { VideoCard } from "./VideoCard";

function VideoGrid() {
  const videos = useVideos();

  if (videos.isPending) return <p className="muted">Loading your library…</p>;
  if (videos.isError) {
    return (
      <p className="error" role="alert">
        Could not load your library. Is the server running?
      </p>
    );
  }
  if (videos.data.length === 0) {
    return <p className="muted">Your library is empty. Paste a YouTube link above to begin.</p>;
  }
  return (
    <ul className="video-grid">
      {videos.data.map((video) => (
        <li key={video.id}>
          <VideoCard video={video} />
        </li>
      ))}
    </ul>
  );
}

/** Started, unfinished videos (glossary: Continue watching). Hidden when there are none. */
function ContinueWatching() {
  const videos = useContinueWatching();

  if (!videos.data?.length) return null;
  return (
    <section className="continue" aria-labelledby="continue-heading">
      <h2 id="continue-heading">Continue watching</h2>
      <ul className="video-row">
        {videos.data.map((video) => (
          <li key={video.id}>
            <VideoCard video={video} />
          </li>
        ))}
      </ul>
    </section>
  );
}

export function LibraryPage() {
  return (
    <section className="library" aria-labelledby="library-heading">
      <AddVideoForm />
      <ContinueWatching />
      <h2 id="library-heading">Library</h2>
      <VideoGrid />
    </section>
  );
}
