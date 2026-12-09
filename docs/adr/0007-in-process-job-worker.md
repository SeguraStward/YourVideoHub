# 0007. In-process job worker with a persistent queue

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

Downloads take from seconds to many minutes. They must run in the background, report progress, survive restarts, be cancellable, and be limited in concurrency. The deployment is a single container for one household.

## Decision

- Jobs are rows in the **`download_jobs` table**, which is the queue.
- A **`DownloadWorker`** starts with the FastAPI app (lifespan) and polls for `queued` jobs. It runs each download in a thread pool (`asyncio.to_thread`), up to `YVH_MAX_CONCURRENT_DOWNLOADS` (default 1).
- At startup, jobs left in `running` are moved back to `queued` (crash recovery).
- State changes go through the domain state machine (SPEC section 6.2), so an invalid transition fails loudly.
- The UI gets progress by **polling** `GET /api/downloads` every second while a job is active. SSE is future work.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **DB table + in-process worker** | No extra services; jobs persist; simple to test with fakes | Cannot scale beyond one process (not needed) |
| Celery / RQ + Redis | Battle-tested, distributed | Two more containers; ops burden; too much for one household |
| FastAPI `BackgroundTasks` | Built in | Lost on restart; no queue, concurrency limit or cancellation |
| arq / Dramatiq | Lighter than Celery | Still needs Redis |

## Consequences

- Only **one app replica** may run. This is documented, and it is consistent with ADR-0003.
- The worker loop is written against ports, so it can be driven in tests step by step (`run_once()`), without real time or threads.
- Revisit together with ADR-0003 if the project moves to multi-instance deployment.
