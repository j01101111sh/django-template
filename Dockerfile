# syntax=docker/dockerfile:1

# See docs/docker.md. Stages: `frontend` builds the scripts and styles, `python`
# installs the locked dependencies into a virtualenv, and `runtime` copies only those
# two results, so Node, uv and their caches never reach the final image.

# Image tags are written out, not passed as build arguments, so Dependabot updates them.
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

# Keep the version in step with .python-version.
FROM python:3.15-slim-trixie AS base


# --- frontend: scripts and styles in static/dist ------------------------------
FROM node:26-slim AS frontend

WORKDIR /src

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

# Tailwind scans the templates for class names, so the whole project is copied.
COPY . .
RUN npm run build


# --- python: locked runtime dependencies in /opt/venv ------------------------
FROM base AS python

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /src

# --locked installs exactly what uv.lock pins, and fails if it is out of date.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-dev --group prod --no-install-project


# --- runtime: the image that ships -------------------------------------------
FROM base AS runtime

# manage.py defaults to the development settings, so production is chosen here.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}" \
    DJANGO_SETTINGS_MODULE=config.settings.prod \
    DATA_DIR=/data

# An unprivileged user with no login shell. The fixed ids keep volumes readable
# from one image to the next.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home \
       --home-dir /code --shell /usr/sbin/nologin app

WORKDIR /code

COPY --from=python /opt/venv /opt/venv
# Owned by root, so the running app cannot change its own code.
COPY . .
COPY --from=frontend /src/static/dist static/dist

# The production settings refuse to load without their required variables, so this
# one command gets placeholders. It connects to no database.
RUN SECRET_KEY=collectstatic-only \
    APP_BASE_URL=http://localhost \
    DATABASE_URL=sqlite://:memory: \
    python manage.py collectstatic --noinput

# Generated secret keys and a SQLite database live here. Mount a volume on it; a new
# named volume starts out owned by `app`.
RUN mkdir -m 0700 /data && chown app:app /data

USER app

# Shown in the footer and the admin. Last, because they change with every commit.
ARG APP_VERSION=dev
ARG APP_COMMIT=
ENV APP_VERSION=${APP_VERSION} \
    APP_COMMIT=${APP_COMMIT}

EXPOSE 8000

# Is the web process up? The start period covers the wait for the database and the
# migrations. See docs/health.md.
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD ["python", "/code/scripts/healthcheck.py"]

ENTRYPOINT ["python", "-m", "config.entrypoint"]
CMD ["web"]
