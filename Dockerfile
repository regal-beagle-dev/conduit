# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.14.11-slim AS build

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Exactly what uv.lock lists, without the development tools.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=.python-version,target=.python-version \
    uv sync --locked --no-dev


FROM python:3.14.11-slim

# The user is a number, not a name: a cluster told to refuse root can only check a number.
RUN groupadd --gid 10001 conduit \
 && useradd --uid 10001 --gid 10001 --no-create-home --home-dir /app \
        --shell /usr/sbin/nologin conduit

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

WORKDIR /app

COPY --from=build /app/.venv .venv
COPY manage.py gunicorn.conf.py ./
COPY --chmod=755 bin/start bin/start
COPY config config
COPY conduit conduit

# Compiled and gathered now, because the running container may not be able to write.
RUN python -m compileall -q config conduit

# collectstatic reads none of these. They are only there so the settings load.
RUN DJANGO_SECRET_KEY=build DJANGO_ALLOWED_HOSTS=build ARCADE_ORIGIN=https://build \
    DATABASE_URL=postgres://build:build@build/build \
    python manage.py collectstatic --noinput

USER 10001:10001
EXPOSE 8080

CMD ["/app/bin/start"]
