# conduit

The arcade's API: players, sessions, saves and results. Django, Django Ninja, Postgres, uv
and pytest, shipped as one container.

## Read first

These three pages live in the arcade repository (`regal-beagle-dev/arcade`), checked out
beside this one:

- `../arcade/docs/api.md` is the contract. Build exactly that.
- `../arcade/docs/decisions.md` is how the arcade behaves on purpose, and why.
- `../arcade/README.md` explains how things get deployed.

## Rules

- If the contract is missing something, wrong or undecided, stop and ask. Don't fill the
  gap.
- Never edit anything in `../arcade`. The contract page changes first, then the code.
- Projects agree through the contract and never by reading each other's source. Don't open
  the games, the lobby or the lab to decide how conduit behaves, and don't copy from them.
- Left out: any frontend, jamma, deployment files, and everything under "Not decided" in
  the contract.
- Work in small stages, and wait for an OK before starting one.
- A model field, setting or dependency is added when something reads it, not before.

## Coding style

- **No docstrings**, on modules, classes or functions. A docstring is reserved for
  something explicitly complex. Names carry the meaning and commits tell the story.
- **No header comments** at the top of any file, whatever its type. A comment is one
  line, and only where a line would otherwise look arbitrary.
- **One class per file**, named after it in snake_case: `models/player.py` holds `Player`,
  `constraints/id_constraint.py` holds `IdConstraint`. Each package's `__init__.py`
  re-exports its classes, so callers write `from conduit.core.constraints import
  IdConstraint`.
- **Classes over functions.** A free function is for where a framework is built around
  them: a Ninja call, a pytest fixture, gunicorn's hook, Django's `manage.py`.
- **SOLID.** Small classes with one job, depending on each other through their public
  methods.
- **Ruff** formats and lints, at 88 columns. Django conventions. Type hints on everything
  new.

## Architecture

These were chosen on purpose. Follow them, and ask before changing one.

- **One package per kind of class** inside each app: `models/`, `constraints/`, `fields/`,
  `auth/`, `cookies/`, `api/` and so on.
- **Calls are plain functions**, one module per resource in the app's `api/` package
  (`api/profile_api.py`), each with its own Ninja `router`. A call is a few lines: it reads
  the request, hands off to a class, and returns. Logic never lives in the call.
- **Schemas live under the calls**, in `api/schemas/`, three to a resource:
  `Base<Thing>Schema` holds the fields both directions share, `<Thing>SchemaOutbound` is
  what a call returns, and `<Thing>SchemaInbound` is what a call accepts. Add the inbound
  one with the first call that takes a body.
- **`IdConstraint.for_prefix` returns a plain `CheckConstraint`**, not a subclass.
  Migrations then record the pattern itself, so changing it produces a new migration.
- **Tests are one `Test…` class per file**, named after the class or module under test.

## Branches and commits

- Branches are named `crr/<what-it-does>`, such as `crr/init-conduit`.
- **Atomic commits.** Each does one thing and passes the checks on its own. Suggest the
  commits that tell the story before making them.
- A commit message is a subject and a body:

  ```
  <Action verb> short description

  A longer description stating and justifying the work being done. Not exhaustive
  unless it needs to be.
  ```

## Commands

```sh
docker compose up -d --wait        # Postgres 18.7 on 127.0.0.1:54330
uv run pytest
uv run ruff check && uv run ruff format --check
uv run python manage.py runserver  # local settings; every variable has a default
docker build -t conduit:dev . && bin/smoke-image conduit:dev
```

Run all three checks before calling a stage done: the tests, ruff, and `bin/smoke-image`.

## Layout

Laid out like cookiecutter-django, with one package per kind of class inside each app.

- `config/` holds the settings (`base`, `local`, `test`, `production`), `urls.py`, and
  `api.py`, which joins each app's routers into the API at `/api/v1/`.
- `conduit/core/` holds what every app uses and has no tables: `ids/`, `fields/`,
  `constraints/`, `models/` (abstract only), `errors/`, `middleware/`, `views/`, `probes/`
  and `log_filters/`.
- `conduit/users/` holds adults, who sign in to the admin page. An adult is a plain Django
  admin user with a `usr_` id.
- `conduit/groups/` holds a group and what it owns: `models/`, `cookies/`, `auth/`, and
  `api/` with its `schemas/`.
- Tests sit in each app's `tests/`. Shared fixtures are in `conduit/conftest.py`.

## How the code does things

- **Ids.** `PrefixedId.generate(IdPrefix.PLAYER)` makes one and `PrefixedId.is_valid(value,
  IdPrefix.PLAYER)` checks one. A model's id is `PrefixedIdField(prefix=IdPrefix.PLAYER,
  primary_key=True)`, with `auto=True` when the API makes the id and without it when a
  device does. Every model also lists `IdConstraint.for_prefix(...)` in its `Meta`, so the
  database checks the id too.
- **Calls.** `config/api.py` adds each resource's `router` to the API.
- **Errors.** Raise `ApiError(status, "a sentence a person can read")`. Every error under
  `/api/` leaves as `ErrorResponse`'s `{"error": ...}`, including ones Django or Ninja
  raise themselves.
- **Who is calling.** A router takes `auth=DeviceAuth()`, and a call reads the device from
  `request.auth`. `DeviceCookie` holds only a signed device id; who is playing is
  `Device.current_player`.
- **Writes.** `ATOMIC_REQUESTS` is off on purpose: Ninja turns an exception into a response
  inside the view, so Django would commit a half-finished write. Code that writes opens its
  own `transaction.atomic()`.
- **Nothing cascades.** Results are kept forever, so every foreign key is `PROTECT`.
- **Settings.** Every value that differs between environments comes from an environment
  variable. `README.md` lists them.
- **Tests** are named as sentences about behavior and run against real Postgres.

## Settled, and not yet on the contract page

- A player stays picked on a device until someone else is picked or they stop. The API
  doesn't time a player out; idling out is for the games' shared script to do.
- A browser with no cookie, or one the API can't read, gets 401.
- The container runs `migrate` and then serves. See `bin/start`.
- Postgres is 18.7, the version the lab runs.
- A nickname has no length limit in the database until the contract sets the rule.
