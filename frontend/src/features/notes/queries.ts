import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { addNote, deleteNote, editNote, listNotes, type NoteChanges } from "../../api/client";

const notesKey = (videoId: string) => ["notes", videoId] as const;

export function useNotes(videoId: string) {
  return useQuery({ queryKey: notesKey(videoId), queryFn: () => listNotes(videoId) });
}

/**
 * Every change re-fetches the list instead of patching the cache: the server owns the
 * order (US-5), and a mutation only settles once the list on screen is up to date.
 */
function useRefetchNotes(videoId: string) {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: notesKey(videoId) });
}

export function useAddNote(videoId: string) {
  const refetch = useRefetchNotes(videoId);
  return useMutation({
    mutationFn: ({ body, timestampSeconds }: { body: string; timestampSeconds: number | null }) =>
      addNote(videoId, body, timestampSeconds),
    onSuccess: refetch,
  });
}

export function useEditNote(videoId: string) {
  const refetch = useRefetchNotes(videoId);
  return useMutation({
    mutationFn: ({ noteId, changes }: { noteId: string; changes: NoteChanges }) =>
      editNote(noteId, changes),
    onSuccess: refetch,
  });
}

export function useDeleteNote(videoId: string) {
  const refetch = useRefetchNotes(videoId);
  return useMutation({ mutationFn: (noteId: string) => deleteNote(noteId), onSuccess: refetch });
}
