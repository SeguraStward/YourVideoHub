# syntax=docker/dockerfile:1
# Single image: FastAPI serves the API and the built React app (ADR-0008).

# ---- 1. Build the frontend ------------------------------------------------
FROM node:25-alpine AS web
WORKDIR /web
RUN corepack enable
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm build

# ---- 2. Install backend dependencies -------------------------------------
FROM python:3.13-slim AS backend
COPY --from=ghcr.io/astral-sh/uv:0.7 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/app ./app
RUN uv sync --frozen --no-dev --no-editable

# ---- 3. Runtime ----------------------------------------------------------
FROM python:3.13-slim AS runtime
LABEL org.opencontainers.image.source="https://github.com/SeguraStward/YourVideoHub" \
      org.opencontainers.image.description="Self-hosted, distraction-free video library" \
      org.opencontainers.image.licenses="MIT"
RUN groupadd --gid 10001 yvh && useradd --create-home --uid 10001 --gid 10001 yvh \
    && mkdir /data && chown 10001:10001 /data
WORKDIR /app
COPY --from=backend /app/.venv /app/.venv
COPY --from=web /web/dist /app/static
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    YVH_DATA_DIR=/data \
    YVH_STATIC_DIR=/app/static
USER 10001:10001
EXPOSE 8000
VOLUME ["/data"]
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health', timeout=2)"]
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
