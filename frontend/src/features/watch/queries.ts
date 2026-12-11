import { useQuery } from "@tanstack/react-query";
import { getVideo } from "../../api/client";

/**
 * Fetched once per visit: the start position must not change under a playing video,
 * and leaving the page drops it from the cache so the next visit resumes from fresh data.
 */
export function useVideo(id: string) {
  return useQuery({
    queryKey: ["videos", "detail", id],
    queryFn: () => getVideo(id),
    staleTime: Infinity,
    gcTime: 0,
    refetchOnWindowFocus: false,
  });
}
