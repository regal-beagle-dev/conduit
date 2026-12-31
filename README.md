# conduit

The arcade's API: players, sessions, saves and results.

What it does is written down in the arcade repository, in
[`docs/api.md`](https://github.com/regal-beagle-dev/arcade/blob/main/docs/api.md). That page
is the contract: it changes first, and this code follows.

## What it does

- `GET /healthz` is 200 when the API can reach its database and 503 when it can't.
- Devices: `PUT /devices/<device>` joins and hands back the cookie, `GET /devices` lists
  them, and `PATCH /devices/<device>` names one.
- Players: `GET /players` lists them, `POST /players` adds one, and
  `PATCH /players/<player>` changes one. A player has a `timeZone`, which says when
  their day starts, and an `avatar`: what they wear, as an item in each slot, how tall and
  how wide their body is, and the number they like on a shirt.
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
- Items: `GET /players/<player>/items` lists what a player has won, been given or bought,
  each once, oldest first. A player gets an item from an `award` event in one of their
  runs, from a gift an admin makes on the admin page, or by buying it. Conduit keeps no
  list of items.
- Points: a player comes back with `points`, every `points` event in their runs added up,
  less what they have spent. `PUT /players/<player>/items/<item>` with a `cost` buys an
  item, once. Conduit doesn't know what an item costs: it takes the cost it is sent and
  checks the player has that many points.
- Settings: `GET /settings` lists the arcade's own settings that an admin has changed,
  such as what playing pays and what an item costs, and `GET /games/<game>/settings` lists
  one game's. `PATCH` on either changes some of them, with an admin's PIN. Conduit keeps
  only what was changed, and no list of what a setting means.
- Settings for one player: the same four calls under `/players/<player>/` hold what was
  changed for that player alone, such as which math facts they practice. Conduit keeps the
  two layers apart and merges nothing.
- PINs: `POST /pin` says whose PIN it is. An admin sets theirs on the admin page. Five
  wrong PINs within ten minutes lock every PIN, with a 429, until the oldest is ten
  minutes old.
- The admin page: `/admin/` is where an admin signs in to add and rename players, give a
  player an item, name devices, set a PIN, and read runs, saves, purchases, changed
  settings and the set-aside pile. Nothing can be deleted there.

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

`python -m play_through` plays a made-up game through every call the API has, the way two
computers at home would. The first adds a player, dresses them, plays a run in which they
win an item and earn points, sends its events out of order, and buys a belt. It reads the
settings and is refused a change with a made-up PIN. Given an admin's own with `--pin`, it
also changes two of the made-up game's settings, puts one back, and sets one for its
player alone. The second sends a run
that was played three days ago, finish first, and the script watches the report call it
abandoned, then incomplete, then a win.

Everything it sends is kept for good, like anything else the API is sent. Run it against
a live arcade before real players exist, or not at all. Point it at a running API:

```sh
ARCADE_ORIGIN=http://127.0.0.1:8080 uv run python manage.py runserver 8080
uv run python -m play_through http://127.0.0.1:8080
```

## Stand it up at home

This runs the real container on one machine, with a clean database, before anything is
deployed. Put the machine's own address on the home network in place of `192.168.1.20`.

```sh
docker compose up -d --wait                                   # Postgres
docker compose exec postgres createdb -U conduit arcade_home  # a clean database
docker build -t conduit:dev .
docker run -d --name conduit-home --network conduit_default -p 8080:8080 \
  -e DJANGO_SECRET_KEY="$(openssl rand -hex 32)" \
  -e DATABASE_URL=postgres://conduit:conduit@postgres:5432/arcade_home \
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.20 \
  -e ARCADE_ORIGIN=http://localhost:8080 \
  -e FIRST_ADMIN_USERNAME=me \
  -e FIRST_ADMIN_PASSWORD='a long passphrase' \
  conduit:dev
docker logs conduit-home   # the migrations, then "Made me the arcade's first admin"
```

Then try it:

- On that machine, open `http://localhost:8080/admin/` and sign in, and read the API at
  `http://localhost:8080/api/v1/docs`.
- From any other device at home, open `http://192.168.1.20:8080/healthz` and
  `http://192.168.1.20:8080/api/v1/docs`.
- From any machine with this repository, play the made-up game against it:
  `uv run python -m play_through http://192.168.1.20:8080 --origin http://localhost:8080`.
  The players and runs it makes then show on the admin page.

One limit: every cookie is marked Secure, so a browser keeps them only over HTTPS or on
`localhost`. Signing in to the admin page from another device, and a lobby or a game
joining from one, need the arcade's real HTTPS address, which the lab's gateway gives.

To stop it, `docker rm -f conduit-home`. Its data stays in the `arcade_home` database
until `docker compose exec postgres dropdb -U conduit arcade_home`.

## The admin page

`/admin/` is Django's admin with the arcade's own look, light and dark. It has six pages:
players, devices, users, runs, saves and the set-aside pile. Players and devices can be
added to or renamed. Runs, saves and set-aside events can only be read, and nothing can
be deleted. Every time is shown in UTC.

Whoever signs in is a user, and being an admin is a box on that user. Only an admin
can sign in to the admin page, and an admin can do everything on it.

An admin's PIN is set on their user's page: 4 to 8 digits, different from everyone
else's, and never shown again. It opens the settings for grown-ups inside the arcade and
nothing else. "Changed settings" lists every change made there, with who made it.

The first admin is made when the container starts, if `FIRST_ADMIN_USERNAME` and
`FIRST_ADMIN_PASSWORD` are set and no user is an admin yet. A password Django would
refuse on the admin page, such as a short or common one, stops the container with the
reason. Once someone has signed in, further users are added on the admin page, and the
two variables do nothing more.

Locally:

```sh
FIRST_ADMIN_USERNAME=me FIRST_ADMIN_PASSWORD='a long passphrase' \
  uv run python manage.py ensure_first_admin
uv run python manage.py runserver 8080   # then open http://localhost:8080/admin/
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
| `FIRST_ADMIN_USERNAME` | no | The name of the first admin to make, if there is none. Set it with the password, or not at all |
| `FIRST_ADMIN_PASSWORD` | no | That admin's password. It is checked the way the admin page checks one |
| `DJANGO_LOG_LEVEL` | no | How much to log. `INFO` unless set |
| `WEB_CONCURRENCY` | no | How many worker processes. 2 unless set |
| `GUNICORN_CMD_ARGS` | no | Any other [gunicorn option](https://docs.gunicorn.org/en/stable/settings.html) |

The container answers four paths, and the gateway has to send all four to it:
`/api/`, `/healthz`, `/admin/` and `/static/`. The last holds the admin page's style
sheets, gathered into the image when it is built.

`/healthz` answers whatever host name it is called by, so a probe can call the container by
its address. If the database takes a query and never answers, `/healthz` waits with it, and
the probe's own timeout is what counts that as a failure.

## Releasing

Merging to `main` is the release. The version is one line in `VERSION`, such as `v1.4.0`.
A pull request that should ship raises it.

When `main` gets a version that has no tag yet, the `ci` workflow runs the tests and the
image check, publishes `ghcr.io/regal-beagle-dev/conduit:v1.4.0` for amd64 and arm64, and
tags the commit it built. A merge that leaves `VERSION` alone publishes nothing.

Nothing is deployed by a release: the `arcade` repository names the version it wants. After
the first release, check on GitHub that the `conduit` package is public, or the cluster
can't pull it.

## Going live

The steps, in order and with how to tell each one worked, are on the Go live tab of
[Conduit: architecture](https://claude.ai/artifact/MLpCmDXwkv2fFnbgHVM4kL#1b05401d-2740).
In short: push `main`, tag a release, add the first admin's password to the lab's secret,
add conduit's deploy files and four gateway routes in the `arcade` repo, and sign in at
`/admin/`.

Every version is pinned: packages in `uv.lock`, images in the `Dockerfile`. Dependabot
proposes new ones each week, and merging its pull request is the upgrade. Postgres stays
at 18.7 by hand, to match the lab.
