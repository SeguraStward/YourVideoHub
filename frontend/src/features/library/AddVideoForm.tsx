import { useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import { useAddVideo } from "./queries";

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === "provider_unreachable") {
      return "Couldn’t reach YouTube. Check your connection and try again.";
    }
    if (error.detail) return error.detail;
  }
  return "Something went wrong. Please try again.";
}

export function AddVideoForm() {
  const [url, setUrl] = useState("");
  const add = useAddVideo();

  function submit(event: FormEvent) {
    event.preventDefault();
    add.mutate(url.trim(), { onSuccess: () => setUrl("") });
  }

  return (
    <form className="add-video" onSubmit={submit}>
      <label htmlFor="video-url">YouTube link</label>
      <div className="add-video__row">
        <input
          id="video-url"
          type="url"
          inputMode="url"
          autoComplete="off"
          placeholder="https://www.youtube.com/watch?v=…"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
        />
        <button type="submit" disabled={!url.trim() || add.isPending}>
          {add.isPending ? "Adding…" : "Add"}
        </button>
      </div>
      {add.isError && (
        <p className="add-video__error" role="alert">
          {errorMessage(add.error)}
        </p>
      )}
      <p className="add-video__status" role="status">
        {add.isSuccess ? `Added “${add.data.title}”` : ""}
      </p>
    </form>
  );
}
