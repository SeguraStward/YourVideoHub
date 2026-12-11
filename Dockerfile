# syntax=docker/dockerfile:1
# Single image: FastAPI serves the API and the built React app (ADR-0008).
# Base images are pinned by digest (immutable); Dependabot proposes digest updates.

# ---- 0. uv binary (a stage, so Dependabot can track its version) ----------
FROM ghcr.io/astral-sh/uv:0.13.14@sha256:c27ad011934a5ce853963fef628d402706dac38f6621bf9ccdae416e8fb225e8 AS uv

# ---- 1. Build the frontend ------------------------------------------------
# The output (HTML, CSS, JS) is the same for every CPU, so this stage runs once on the
# builder's own platform instead of under QEMU emulation for each target (it is faster,
# and Node tools can freeze under emulation: a publish once hung for 6 hours here).
FROM --platform=$BUILDPLATFORM node:22-alpine@sha256:2dcba0c1231f6aeb65339ab6c76a46f4c1e5f697de5a48243abdcbf50edbc498 AS web
WORKDIR /web
RUN corepack enable
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm build

# ---- 2. Install backend dependencies -------------------------------------
FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS backend
COPY --from=uv /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/app ./app
RUN uv sync --frozen --no-dev --no-editable

# ---- 3. Runtime ----------------------------------------------------------
FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS runtime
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
