import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router";
import { getHealth } from "./api/client";
import { LibraryPage } from "./features/library/LibraryPage";
import { WatchPage } from "./features/watch/WatchPage";
import "./App.css";

function ApiStatus() {
  const health = useQuery({ queryKey: ["health"], queryFn: getHealth, retry: false });

  if (health.isPending) return <span>Checking API…</span>;
  if (health.isError) return <span className="error">API unreachable</span>;
  return <span>API online · v{health.data.version}</span>;
}

function NotFound() {
  return (
    <p>
      Nothing here. <Link to="/">Go to your library</Link>.
    </p>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LibraryPage />} />
      <Route path="/watch/:id" element={<WatchPage />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

export function App() {
  const [queryClient] = useState(() => new QueryClient());

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="shell">
          <header className="shell__header">
            <h1>
              <Link to="/" className="shell__home">
                YourVideoHub
              </Link>
            </h1>
            <p className="muted">Your videos, without the noise.</p>
          </header>
          <main>
            <AppRoutes />
          </main>
          <footer className="shell__footer">
            <ApiStatus />
          </footer>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
