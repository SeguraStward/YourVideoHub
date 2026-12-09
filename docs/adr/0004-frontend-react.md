# 0004. Frontend: React + TypeScript + Vite

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

The UI is small: a library grid, a watch page with a player and a notes panel, a downloads list, and an add-video dialog. It must wrap two very different players (the YouTube IFrame API and HTML5 `<video>`) behind one interface, and it must be well tested.

## Decision

We will build a **single-page app with React 19, TypeScript (strict) and Vite**, using:
- **React Router** for routing,
- **TanStack Query** for server state (caching, polling download progress),
- types **generated from the backend's OpenAPI** (`openapi-typescript`) plus a thin `fetch` client,
- **Vitest + Testing Library + MSW** for unit and component tests, and **Playwright** for E2E,
- **pnpm** as the package manager.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **React** | Largest ecosystem and hiring market; best testing tools; many accessible component libraries; well-known patterns for wrapping imperative players in hooks | More boilerplate; larger runtime (~45 kB gz); re-render pitfalls need care |
| Svelte 5 | Less code, very small bundles, simple reactivity, enjoyable | Smaller ecosystem and job market; fewer testing and component resources |
| Vue 3 | Gentle learning curve, good docs, single-file components | Ecosystem between the two; less common in the job market where the author is looking |
| Server-rendered (Jinja + htmx) | No build step, very small | Rich player and notes interactions (seek sync, keyboard shortcuts) get awkward; weaker component testing |

All the SPA options would work for this app's size. React is chosen for **tooling, testing ecosystem and career value**, not for a technical need that the others cannot meet.

## Consequences

- Node is needed at build time only. The built static files are served by FastAPI (ADR-0008).
- CI checks that the generated API types match the backend's current OpenAPI schema.
- Revisit if the bundle size or the complexity becomes a problem. Svelte would be the first alternative to evaluate.
