import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter } from "react-router";
import type { CreatePlayer } from "../features/player/player";
import { PlayerFactoryContext } from "../features/player/playerFactory";
import { fakePlayerFactory } from "./fakePlayer";

interface Options {
  /** The URL the app starts at. */
  route?: string;
  createPlayer?: CreatePlayer;
}

/**
 * Render with what the real app provides: a fresh query cache (no retries, so failures
 * show immediately), a router, and a player factory (a fake one unless given).
 */
export function renderWithProviders(ui: ReactElement, options: Options = {}) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  const createPlayer = options.createPlayer ?? fakePlayerFactory().create;
  return render(
    <QueryClientProvider client={client}>
      <PlayerFactoryContext value={createPlayer}>
        <MemoryRouter initialEntries={[options.route ?? "/"]}>{ui}</MemoryRouter>
      </PlayerFactoryContext>
    </QueryClientProvider>,
  );
}
