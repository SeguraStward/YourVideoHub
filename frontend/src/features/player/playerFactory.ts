import { createContext, useContext } from "react";
import type { CreatePlayer } from "./player";
import { createYouTubePlayer } from "./youtubePlayer";

/** Which player implementation to build. Tests provide a fake one. */
export const PlayerFactoryContext = createContext<CreatePlayer>(createYouTubePlayer);

export const usePlayerFactory = (): CreatePlayer => useContext(PlayerFactoryContext);
