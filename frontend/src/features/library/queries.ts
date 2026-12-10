import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { addVideo, listVideos } from "../../api/client";

const videosKey = ["videos"] as const;

export function useVideos() {
  return useQuery({ queryKey: videosKey, queryFn: listVideos });
}

export function useAddVideo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: addVideo,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: videosKey }),
  });
}
