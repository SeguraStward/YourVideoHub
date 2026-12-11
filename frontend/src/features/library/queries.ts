import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { addVideo, listVideos } from "../../api/client";

/** Every list and detail lives under this key, so one invalidation refreshes them all. */
const videosKey = ["videos"] as const;

export function useVideos() {
  // Wrapped on purpose: TanStack Query passes a context object as the first argument.
  return useQuery({ queryKey: [...videosKey, "all"], queryFn: () => listVideos() });
}

export function useContinueWatching() {
  return useQuery({ queryKey: [...videosKey, "continue"], queryFn: () => listVideos("continue") });
}

export function useAddVideo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: addVideo,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: videosKey }),
  });
}
