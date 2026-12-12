import { useState, type Ref } from "react";
import type { Note } from "../../api/client";
import { formatTimestamp } from "./formatTimestamp";
import { NoteForm } from "./NoteForm";
import { useAddNote, useDeleteNote, useEditNote, useNotes } from "./queries";

interface Props {
  videoId: string;
  /** The player's position, or `null` when there is no player. */
  currentTime(): number | null;
  onSeek(seconds: number): void;
  /** Esc in the new-note box: back to the video. */
  onEscape(): void;
  noteBoxRef?: Ref<HTMLTextAreaElement>;
}

/** US-5: write, list, edit and delete notes, and jump to the moment a note is about. */
export function NotesPanel({ videoId, currentTime, onSeek, onEscape, noteBoxRef }: Props) {
  const notes = useNotes(videoId);
  const add = useAddNote(videoId);

  let list;
  if (notes.isPending) {
    list = <p className="muted">Loading notes…</p>;
  } else if (notes.isError) {
    list = <p className="error">Could not load your notes.</p>;
  } else if (notes.data.length === 0) {
    list = <p className="muted">No notes yet. Press n to write one at the current moment.</p>;
  } else {
    list = (
      <ol className="notes__list" aria-label="Your notes">
        {notes.data.map((note) => (
          <NoteItem
            key={note.id}
            note={note}
            videoId={videoId}
            currentTime={currentTime}
            onSeek={onSeek}
          />
        ))}
      </ol>
    );
  }

  return (
    <section className="notes" aria-labelledby="notes-heading">
      <h3 id="notes-heading">Notes</h3>
      <NoteForm
        label="New note"
        submitLabel="Add note"
        currentTime={currentTime}
        onSubmit={(body, timestampSeconds) => add.mutateAsync({ body, timestampSeconds })}
        onEscape={onEscape}
        textBoxRef={noteBoxRef}
      />
      {list}
    </section>
  );
}

interface ItemProps {
  note: Note;
  videoId: string;
  currentTime(): number | null;
  onSeek(seconds: number): void;
}

function NoteItem({ note, videoId, currentTime, onSeek }: ItemProps) {
  const [mode, setMode] = useState<"viewing" | "editing" | "confirming-delete">("viewing");
  const edit = useEditNote(videoId);
  const remove = useDeleteNote(videoId);

  if (mode === "editing") {
    const cancel = () => setMode("viewing");
    return (
      <li className="note">
        <NoteForm
          label="Edit note"
          submitLabel="Save"
          initialBody={note.body}
          initialTimestamp={note.timestamp_seconds}
          currentTime={currentTime}
          onSubmit={async (body, timestampSeconds) => {
            await edit.mutateAsync({
              noteId: note.id,
              changes: { body, timestamp_seconds: timestampSeconds },
            });
            setMode("viewing");
          }}
          onEscape={cancel}
          onCancel={cancel}
          autoFocus
        />
      </li>
    );
  }

  const time = note.timestamp_seconds;
  return (
    <li className="note">
      {time === null ? (
        <span className="note__time note__time--general">General</span>
      ) : (
        <button
          type="button"
          className="note__time"
          aria-label={`Play from ${formatTimestamp(time)}`}
          onClick={() => onSeek(time)}
        >
          {formatTimestamp(time)}
        </button>
      )}
      <p className="note__body">{note.body}</p>
      <span className="note__actions">
        {mode === "viewing" ? (
          <>
            <button type="button" onClick={() => setMode("editing")}>
              Edit
            </button>
            <button type="button" onClick={() => setMode("confirming-delete")}>
              Delete
            </button>
          </>
        ) : (
          <>
            <button
              type="button"
              className="danger"
              disabled={remove.isPending}
              onClick={() => remove.mutate(note.id)}
            >
              Confirm delete
            </button>
            <button type="button" onClick={() => setMode("viewing")}>
              Keep
            </button>
          </>
        )}
      </span>
      {remove.isError && (
        <p className="error" role="alert">
          Could not delete this note. Try again.
        </p>
      )}
    </li>
  );
}
