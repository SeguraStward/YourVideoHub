# 0002. Backend: Python + FastAPI

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

The backend must expose a REST API, run background downloads with progress reporting, extract video metadata, and stream files with Range support. The most capable downloader available, yt-dlp, is written in Python and offers a library API with progress hooks and structured metadata.

## Decision

We will build the backend in **Python 3.13+ with FastAPI**, Pydantic v2 for validation, SQLAlchemy 2 for persistence and **uv** for dependency management.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **FastAPI (Python)** | Calls yt-dlp in-process (progress hooks, typed metadata, real exceptions); OpenAPI generated from types; async; fast to write; strong testing story (pytest, httpx) | Higher memory use and slower CPU-bound work than Go (irrelevant here: the work is I/O-bound); needs mypy for type safety |
| Go (net/http, chi) | Single static binary, low memory, excellent concurrency, fast startup | yt-dlp must run as a **subprocess** and its CLI text output parsed for progress, which is brittle; more code for validation and OpenAPI |
| Node.js (Fastify, TypeScript) | One language across the stack, shared types | Same subprocess problem as Go; two runtimes in the image anyway (Python is needed for yt-dlp) |
| Django | Batteries included, admin | Heavier; sync-first; its ORM, admin and templates are mostly unneeded for a JSON API + SPA |

## Consequences

- The image needs Python plus ffmpeg. Node is only needed at build time for the SPA.
- mypy `--strict` and ruff are enforced in CI to compensate for Python's dynamic typing.
- FastAPI's OpenAPI output becomes the contract for the frontend (ADR-0004).
- Revisit if CPU-heavy features appear (for example, transcoding), or if yt-dlp is replaced by a non-Python tool.
