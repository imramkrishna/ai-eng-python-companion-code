# syntax=docker/dockerfile:1
# Atlas web image: Django (gunicorn + uvicorn workers), Celery worker and beat.
# Build from the repository root:  docker build -f web/Dockerfile -t atlas-web .

ARG PYTHON_VERSION=3.13

# ---- Stage 1: build the virtual environment --------------------------------
FROM python:${PYTHON_VERSION}-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app

# 1a. Dependencies only: this layer is rebuilt when the lockfile changes,
#     not when application code changes.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

# 1b. The project itself (the pulse package), installed non-editable.
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

# ---- Stage 2: the runtime image --------------------------------------------
FROM python:${PYTHON_VERSION}-slim AS runtime

RUN groupadd --system --gid 10001 atlas \
 && useradd --system --uid 10001 --gid atlas --no-create-home atlas

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=atlas_web.settings \
    PORT=8000

COPY --from=builder /app/.venv /app/.venv
COPY --chown=atlas:atlas web /app/web
WORKDIR /app/web

# Static files are collected at build time with a throwaway key.
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput -v0

ARG GIT_SHA=dev
ENV ATLAS_RELEASE=${GIT_SHA}
LABEL org.opencontainers.image.revision=${GIT_SHA}

USER atlas
EXPOSE 8000
CMD ["gunicorn", "atlas_web.asgi:application"]
