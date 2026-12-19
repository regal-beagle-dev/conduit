# conduit

The arcade's API: players, sessions, saves and results.

What it does is written down in the arcade repository, in
[`docs/api.md`](https://github.com/regal-beagle-dev/arcade/blob/main/docs/api.md). That page
is the contract: it changes first, and this code follows.

## What works so far

- `GET /healthz` is 200 when the API can reach its database and 503 when it can't.
- Devices: `PUT /devices/<device>` joins and hands back the cookie, `GET /devices` lists
  them, and `PATCH /devices/<device>` names one.
- Players: `GET /players` lists them, `POST /players` adds one, and
  `PATCH /players/<player>` changes one. A player has a `timeZone`, which says when
  their day starts.
- Who is playing: `GET /profile` says, `PUT /profile` starts playing as a player, and
  `DELETE /profile` stops.
- Sessions and runs: `PUT /sessions/<session>` and `PUT /runs/<run>` record what a
  device sends, and both are safe to send again.
- Events: `POST /runs/<run>/events` takes up to 100 at a time, in any order, with
  whatever data the game sends. Nothing sent is dropped.
- Saves: `PUT /players/<player>/games/<game>/saves/<save>` keeps a version, and
  `GET /players/<player>/games/<game>/saves/current` reads the newest.
- Reports: `GET /players/<player>/report` adds up what a player has done, over all time
  or between a `from` and a `to` day. It is worked out when asked, so events that arrive
  late change it.
- Leaderboards: `GET /games/<game>/leaders` lists up to 20 of the group's players, best
  first, by `score`, `wins` or `stats.<name>`, over all time or between two days.

The admin page is still to come.

The API describes itself. `/api/v1/openapi.json` is an OpenAPI description generated from
the running code, open to anything that asks, and `/api/v1/docs` is a page for reading it.
The page loads its viewer from a CDN, so it needs the internet; the description doesn't.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Docker.

```sh
docker compose up -d --wait         # Postgres, for development and the tests
uv run python manage.py migrate
uv run python manage.py runserver 8080
```

## Check it

```sh
uv run pytest
uv run ruff check && uv run ruff format --check
```

`python -m play_through` goes through every call the API has so far, the way one browser on
the arcade would. Point it at a running API:

```sh
ARCADE_ORIGIN=http://127.0.0.1:8080 uv run python manage.py runserver 8080
uv run python -m play_through http://127.0.0.1:8080
```

## The container

One image, serving on port 8080 as user 10001. When it starts it brings the database up to
date with `migrate`, then serves.

```sh
docker build -t conduit:dev .
bin/smoke-image conduit:dev         # checks the image, then plays through the API on it
```

Every setting comes from the environment:

| Variable | Needed | What it is |
|---|---|---|
| `DJANGO_SECRET_KEY` | yes | A long random string. It signs each device's cookie, so changing it makes every device join again |
| `DATABASE_URL` | yes | `postgres://user:password@host:5432/name`. Percent-encode any odd characters in the password |
| `DJANGO_ALLOWED_HOSTS` | yes | The host names the API answers to, separated by commas: `arcade.regalbeagle.dev` |
| `ARCADE_ORIGIN` | yes | Where the arcade's pages are served from: `https://arcade.regalbeagle.dev`. A write from anywhere else is refused |
| `DJANGO_LOG_LEVEL` | no | How much to log. `INFO` unless set |
| `WEB_CONCURRENCY` | no | How many worker processes. 2 unless set |
| `GUNICORN_CMD_ARGS` | no | Any other [gunicorn option](https://docs.gunicorn.org/en/stable/settings.html) |

`/healthz` answers whatever host name it is called by, so a probe can call the container by
its address. If the database takes a query and never answers, `/healthz` waits with it, and
the probe's own timeout is what counts that as a failure.

A tag such as `v1.0.0` publishes `ghcr.io/regal-beagle-dev/conduit:v1.0.0`.

Every version is pinned: packages in `uv.lock`, images in the `Dockerfile`. Dependabot
proposes new ones each week, and merging its pull request is the upgrade. Postgres stays
at 18.7 by hand, to match the lab.
