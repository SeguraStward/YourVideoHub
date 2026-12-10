# Contributing

Thanks for your interest! This project is built in small, test-driven steps. Read the [spec](docs/SPEC.md), the [glossary](docs/GLOSSARY.md) and the [ADRs](docs/adr/README.md) first.

## Workflow

1. Open or pick an issue. Larger changes need an ADR (`docs/adr/0000-template.md`).
2. Branch from `main`: `git switch -c feat/short-topic`.
3. Work test-first (red, green, refactor). See [ADR-0009](docs/adr/0009-testing-strategy-tdd.md).
4. Commit with [Conventional Commits](https://www.conventionalcommits.org/):
   ```
   feat(api): return 409 when a video is added twice
   test(domain): cover invalid job state transitions
   docs(adr): add 0012 subtitles storage
   ```
5. Open a PR whose title is also a Conventional Commit. CI must be green. PRs are squash-merged.

## Pull request checklist

- [ ] Tests cover the change, and the acceptance criterion is named in the test
- [ ] `docs/` updated (spec, glossary, ADR) if behaviour or a decision changed
- [ ] No secrets, media files or databases committed

## Local setup

See the README's *Development* section. Run `pre-commit install` once after cloning.

## Architecture rules

The backend follows ports and adapters (SPEC §7). `uv run lint-imports` (run by CI and pre-commit) fails if an import breaks the layers:

```
app.main → app.container → app.api | app.adapters → app.application → app.domain
```

- Arrows point inward: a layer may import the layers to its right, never to its left.
- `app.api` and `app.adapters` must not import each other. The web layer gets everything through the `Services` interface in `app/api/dependencies.py`, which `app/container.py` implements.
- `app.domain` and `app.application` must not import frameworks or I/O libraries (FastAPI, Pydantic, SQLAlchemy, httpx2…).

When a port has a fake, add its behaviour to a **contract test** (see `tests/integration/test_video_repository_contract.py`) so the fake and the real adapter are held to the same rules.

## Changing the API

The frontend's API types are generated from the backend, and CI fails if they are stale. After you change a route or a schema, run:

```bash
(cd backend && uv run python -m app.openapi_export) > frontend/src/api/openapi.json
(cd frontend && pnpm api:types)
```

Commit both generated files together with the backend change.

## Changing the database

The schema is managed by Alembic. The app applies pending migrations by itself on startup.

1. Change the models in `backend/app/adapters/persistence/models.py`.
2. Generate a migration with the next number, then **read it** before committing:
   ```bash
   cd backend
   uv run alembic revision --autogenerate --rev-id 0002 -m "add notes table"
   ```
3. Migrations must not import application code (they are frozen in time). Replace any `app.…` types with plain `sa.…` types.
4. `uv run pytest` fails if the models and the migrations disagree, and checks that downgrade works.
