import { AddVideoForm } from "./AddVideoForm";
import { useVideos } from "./queries";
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

export function LibraryPage() {
  return (
    <section className="library" aria-labelledby="library-heading">
      <AddVideoForm />
      <h2 id="library-heading">Library</h2>
      <VideoGrid />
    </section>
  );
}
