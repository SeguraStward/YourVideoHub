import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { getHealth } from "./api/client";
import "./App.css";

function ApiStatus() {
  const health = useQuery({ queryKey: ["health"], queryFn: getHealth, retry: false });

  if (health.isPending) return <p className="status">Checking API…</p>;
  if (health.isError)
    return (
      <p className="status status--error" role="alert">
        API unreachable
      </p>
    );
  return <p className="status status--ok">API online · v{health.data.version}</p>;
}

export function App() {
  const [queryClient] = useState(() => new QueryClient());

  return (
    <QueryClientProvider client={queryClient}>
      <main className="shell">
        <h1>YourVideoHub</h1>
        <p className="tagline">Your videos, without the noise.</p>
        <ApiStatus />
      </main>
    </QueryClientProvider>
  );
}
