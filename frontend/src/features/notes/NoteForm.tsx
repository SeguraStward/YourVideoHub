import { useState, type FormEvent, type KeyboardEvent, type Ref } from "react";
import { ApiError } from "../../api/client";
import { formatTimestamp } from "./formatTimestamp";

/** Same limit as the backend (US-5). */
const NOTE_BODY_MAX = 10_000;

interface Props {
  /** Names both the form and its text box, e.g. "New note". */
  label: string;
  submitLabel: string;
  initialBody?: string;
  /**
   * A number or `null` (a general note). Leave it out to capture the player's position
   * when you start writing, which is the moment you decided to take the note.
   */
  initialTimestamp?: number | null;
  /** The player's position, or `null` when there is no player. */
  currentTime(): number | null;
  /** Resolves once saved; the form then starts over. Rejects to keep the text. */
  onSubmit(body: string, timestampSeconds: number | null): Promise<unknown>;
  onEscape(): void;
  onCancel?(): void;
  textBoxRef?: Ref<HTMLTextAreaElement>;
  autoFocus?: boolean;
}

/** Writing or editing one note: its text and its optional timestamp. */
export function NoteForm({
  label,
  submitLabel,
  initialBody = "",
  initialTimestamp,
  currentTime,
  onSubmit,
  onEscape,
  onCancel,
  textBoxRef,
  autoFocus,
}: Props) {
  const [body, setBody] = useState(initialBody);
  // `undefined` means "not captured yet".
  const [timestamp, setTimestamp] = useState<number | null | undefined>(initialTimestamp);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const canSubmit = body.trim().length > 0 && !saving;

  async function submit() {
    if (!canSubmit) return;
    setSaving(true);
    setError(null);
    try {
      await onSubmit(body, timestamp ?? null);
      setBody(initialBody);
      setTimestamp(initialTimestamp);
    } catch (e) {
      setError(
        e instanceof ApiError && e.detail ? e.detail : "Could not save your note. Try again.",
      );
    } finally {
      setSaving(false);
    }
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      onEscape();
    } else if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      void submit();
    }
  }

  return (
    <form
      className="note-form"
      aria-label={label}
      onSubmit={(event: FormEvent) => {
        event.preventDefault();
        void submit();
      }}
    >
      <textarea
        ref={textBoxRef}
        aria-label={label}
        placeholder="Write a note… (Ctrl+Enter to save)"
        value={body}
        maxLength={NOTE_BODY_MAX}
        rows={2}
        autoFocus={autoFocus}
        onChange={(event) => setBody(event.target.value)}
        onFocus={() => {
          if (timestamp === undefined) setTimestamp(currentTime());
        }}
        onKeyDown={onKeyDown}
      />
      <div className="note-form__row">
        {typeof timestamp === "number" && (
          <span className="note-form__time">
            <span>at {formatTimestamp(timestamp)}</span>
            <button type="button" aria-label="Remove timestamp" onClick={() => setTimestamp(null)}>
              ✕
            </button>
          </span>
        )}
        {timestamp === null && (
          <span className="note-form__time">
            <span>General note</span>
            <button type="button" onClick={() => setTimestamp(currentTime())}>
              Use current time
            </button>
          </span>
        )}
        <span className="note-form__actions">
          {onCancel && (
            <button type="button" onClick={onCancel}>
              Cancel
            </button>
          )}
          <button type="submit" className="primary" disabled={!canSubmit}>
            {submitLabel}
          </button>
        </span>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </form>
  );
}
