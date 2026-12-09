# 0003. Database: SQLite, behind SQLAlchemy

- **Status:** Accepted
- **Date:** 2026-12-08

## Context

v1 serves one household from one container. Expected data: up to a few thousand videos, their notes, and progress updates every ~10 seconds from a few clients at a time, plus download-job progress updates. Operators are home users: setup and backup must be trivial.

## Decision

We will use **SQLite in WAL mode**, accessed only through **SQLAlchemy 2** repositories, with schema changes managed by **Alembic** migrations. The database file lives at `$YVH_DATA_DIR/yourvideohub.db`. Search uses SQLite **FTS5**.

## Alternatives considered

| Option | Pros | Cons |
|---|---|---|
| **SQLite** | Zero operations: no extra container, credentials or upgrades; backup means copying one file; very fast for reads; tests run against the *real* engine in memory in milliseconds; FTS5 built in | One writer at a time; not shareable across several app instances; fewer types (no native UUID or array) |
| PostgreSQL | Concurrent writers, rich types, strong full-text search, scales to many instances | Extra container and secrets; harder backups for home users; CI needs a service or testcontainers; more than one household needs |
| A JSON file / TinyDB | Simplest | No transactions, constraints or migrations; corrupts under concurrency |

## Consequences

- All writes are short transactions. Progress writes are throttled on the client (10 s) and in the worker (≥ 1 % change or 2 s).
- No SQLite-specific SQL outside the repository adapters, except FTS5, which is isolated in `SqlVideoRepository.search`.
- **Revisit (move to PostgreSQL) if any of these become true:** multiple app replicas; multi-user SaaS; sustained `database is locked` errors; more than ~50 concurrent writers. The migration path is a new SQLAlchemy URL, an Alembic run, and a Postgres-specific search implementation.
