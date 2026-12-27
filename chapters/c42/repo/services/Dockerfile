# syntax=docker/dockerfile:1
# Atlas AI service image. Build from services/:  docker build -t atlas-ai services
ARG PYTHON_VERSION=3.13

FROM python:${PYTHON_VERSION}-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

FROM python:${PYTHON_VERSION}-slim AS runtime
RUN groupadd --system --gid 10001 atlas \
 && useradd --system --uid 10001 --gid atlas --no-create-home atlas
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY --from=builder /app/.venv /app/.venv
COPY --chown=atlas:atlas atlas_ai /app/atlas_ai
WORKDIR /app
ARG GIT_SHA=dev
ENV ATLAS_RELEASE=${GIT_SHA}
USER atlas
EXPOSE 8001
# Exec form: uvicorn is PID 1 and receives SIGTERM directly.
# Worker count comes from UVICORN_WORKERS (uvicorn reads UVICORN_* variables).
ENV UVICORN_WORKERS=2
CMD ["uvicorn", "atlas_ai.app:app", "--host", "0.0.0.0", "--port", "8001", \
     "--proxy-headers", "--forwarded-allow-ips", "*"]
