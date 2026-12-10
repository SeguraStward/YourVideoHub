import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { getHealth } from "./api/client";
import { LibraryPage } from "./features/library/LibraryPage";
import "./App.css";

function ApiStatus() {
  const health = useQuery({ queryKey: ["health"], queryFn: getHealth, retry: false });

  if (health.isPending) return <span>Checking API…</span>;
  if (health.isError) return <span className="error">API unreachable</span>;
  return <span>API online · v{health.data.version}</span>;
}

export function App() {
  const [queryClient] = useState(() => new QueryClient());

  return (
    <QueryClientProvider client={queryClient}>
      <div className="shell">
        <header className="shell__header">
          <h1>YourVideoHub</h1>
          <p className="muted">Your videos, without the noise.</p>
        </header>
        <main>
          <LibraryPage />
        </main>
        <footer className="shell__footer">
          <ApiStatus />
        </footer>
      </div>
    </QueryClientProvider>
  );
}
