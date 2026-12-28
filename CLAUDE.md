# conduit

The arcade's API: players, sessions, saves and results. Django, Django Ninja, Postgres, uv
and pytest, shipped as one container.

## Read first

These three pages live in the arcade repository (`regal-beagle-dev/arcade`), checked out
beside this one:

- `../arcade/docs/api.md` is the contract. Build exactly that.
- `../arcade/docs/decisions.md` is how the arcade behaves on purpose, and why.
- `../arcade/README.md` explains how things get deployed.

Two more pages describe the architecture, and conduit has to keep fitting them. Both are
Claude Docs, so read them with the Claude Docs connector, not a web fetch.

- [The Arcade: architecture](https://claude.ai/artifact/BDz9hYJKzXSfMVgvYk4jx6) holds the
  three layers, the nine principles every layer keeps, and the five connections the lab
  offers.
- [Conduit: architecture](https://claude.ai/artifact/MLpCmDXwkv2fFnbgHVM4kL) says how
  conduit meets them, how it is laid out inside, what is built, and what is settled but
  not on the contract page yet. Update it in the same piece of work whenever the layout,
  a connection, a stage or a settled answer changes. It has a drawing of the tables,
  which changes with any model, and two more tabs: Go live, the steps to deploy, and
  Handoff, where things stand for whoever picks the work up.

## Rules

- If the contract is missing something, wrong or undecided, stop and ask. Don't fill the
  gap.
- Never edit anything in `../arcade`. The contract page changes first, then the code.
- Projects agree through the contract and never by reading each other's source. Don't open
  the games, the lobby or the lab to decide how conduit behaves, and don't copy from them.
- Left out: any frontend but the admin page, jamma, deployment files, and everything
  under "Not decided" in the contract.
- Work in small stages, and wait for an OK before starting one.
- A model field, setting or dependency is added when something reads it, not before.
- The arcade's nine principles apply here. The ninth means every version stays pinned,
  and Dependabot proposes the updates.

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
  them: a Ninja route, a pytest fixture, gunicorn's hook, Django's `manage.py`.
- **SOLID.** Small classes with one job, depending on each other through their public
  methods.
- **Ruff** formats and lints, at 88 columns. Django conventions. Type hints on everything
  new.

## Architecture

These were chosen on purpose. Follow them, and ask before changing one.

- **One app per concept**, with shared code and who is playing in `core`. A new concept
  gets a new app.
- **One package per kind of class** inside each app: `models/`, `managers/`, `services/`,
  `auth/`, `cookies/`, `admin/`, `forms/`, `api/` and so on.
- **Every app's API has the same two packages**, `api/routes/` and `api/schemas/`.
- **A route is one plain function in its own file**, named after it:
  `devices/api/routes/join_device.py` holds `join_device`. The file shows the method, the
  path and the response, so a route is found by its name. `api/routes/router.py` holds
  the app's Ninja router, and `api/routes/__init__.py` imports the routes so they
  register.
- **A route is a few lines**: it reads the request, hands off to a class, and returns.
  Logic never lives in the route.
- **Logic lives in `services/`**, one class per job: `DeviceRegistry` joins a device,
  `PlayerRoster` adds and changes players, `Profile` says who is playing. A service raises
  `ApiError` for anything the caller should see.
- **Schemas are three to a resource**: `Base<Thing>Schema` holds the fields both
  directions share, `<Thing>SchemaOutbound` is what a route returns, and
  `<Thing>SchemaInbound` is what a route accepts. Add the inbound one with the first
  route that takes a body.
- **`IdConstraint.for_prefix` returns a plain `CheckConstraint`**, not a subclass.
  Migrations then record the pattern itself, so changing it produces a new migration.
- **Tests are one `Test…` class per file**, named after the class or route under test:
  `test_join_device.py` holds `TestJoinDevice`.

## Branches and commits

- Each stage is built on its own branch off `main`, named `crr/<what-it-does>`, such as
  `crr/who-is-playing`.
- **Atomic commits**, written as the stage is built. Each does one thing, passes the
  checks on its own, and together they tell the story of the stage. Nothing is pushed
  or merged without being asked.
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
`bin/smoke-image` also runs `python -m play_through` against the container.

## Layout

Laid out like cookiecutter-django, with one package per kind of class inside each app.

- `config/` holds the settings (`base`, `local`, `test`, `production`), `urls.py`,
  `api.py`, which joins each app's routers into the API at `/api/v1/`,
  `arcade_admin_config.py`, which names the admin page's site, and `formats/`, which
  says how the admin page writes a time.
- `conduit/templates/admin/` and `conduit/static/css/` hold the admin page's look.
- `conduit/core/` holds two layers. The lower one is what every app builds on: `ids/`,
  `fields/`, `constraints/`, the abstract `TimeStampedModel`, `errors/`, `middleware/`,
  `views/`, `probes/`, `times/`, `log_filters/`, `admin/` and `GroupScope`. The upper
  one is who is playing: the `Session` model, the `Profile` service, and the profile routes in `api/`.
- Every other concept has its own app, so each can grow on its own:
  - `conduit/users/`: users, who sign in. A user is a plain Django user with a `usr_`
    id, and `User.is_admin` says whether they may use the admin page. An admin's PIN,
    the call that checks one, and the wrong ones that lock them all are here too.
  - `conduit/groups/`: the group, and the rule that there is one.
  - `conduit/players/`: players, adding and changing them, and the shape of an avatar.
  - `conduit/devices/`: devices, the cookie, joining, and working out which device is
    calling.
  - `conduit/runs/`: runs, one game played once within a session, and which runs fall
    between two days.
  - `conduit/events/`: what happened during a run, the set-aside pile, whether a run is
    complete, and the readers of what an event carries.
  - `conduit/saves/`: every version of what a game saved for a player.
  - `conduit/items/`: what a player has, and their points. Gifts and purchases are stored
    here. What was won, and what was earned, are read out of events when asked.
  - `conduit/adjustments/`: the settings an admin has changed, for the arcade and for
    each game. Every change is a `Setting` row. It isn't called `settings`, which is
    Django's word.
  - `conduit/reports/`: what a player has done, added up when asked. It stores nothing,
    so it has no models and isn't in `INSTALLED_APPS`.
  - `conduit/leaderboards/`: a game's players in order, worked out when asked. It stores
    nothing either.
- `groups`, `players` and `devices` depend on each other in that order and import only
  core's lower layer. Core's upper layer imports their models. Nothing in core's lower
  layer may import an app, or the imports loop. `runs` sits above all of them,
  `events` above `runs`, and `saves` beside them. `reports`, `leaderboards` and `items`
  read `runs` and `events`, and nothing imports any of the three. What both need lives below them, in
  `runs` or `events`. `adjustments` reads `users`, for the PIN, and nothing imports it.
- `play_through/` is the script that plays a made-up game through the API over HTTP, on
  two computers. `PlayThrough` is the first, today. `LatePlay` is the second, sending a
  run from three days ago with its events out of order. `Story` holds what both use. It
  imports nothing from `conduit/` and uses only the standard library. A new call gets a
  step in one of the two.
- Tests sit in each app's `tests/`. Shared fixtures are in `conduit/conftest.py`.

## How the code does things

- **Ids.** `PrefixedId.generate(IdPrefix.PLAYER)` makes one and `PrefixedId.is_valid(value,
  IdPrefix.PLAYER)` checks one. A model's id is `PrefixedIdField(prefix=IdPrefix.PLAYER,
  primary_key=True)`, with `auto=True` when the API makes the id and without it when a
  device does. Every model also lists `IdConstraint.for_prefix(...)` in its `Meta`, so the
  database checks the id too.
- **Routes.** `config/api.py` adds each app's `router` to the API. A route that returns a
  status other than 200 returns `Status(201, thing)`.
- **The API describes itself.** `/api/v1/openapi.json` and `/api/v1/docs` are generated
  from the code and open to read, so they have to be accurate. Every route gives a
  `summary` and declares its responses with `RouteResponses.of(status, body, errors=[...])`,
  listing every error it can answer. Every schema field has a `description` and an
  example. A router names its tag. `test_arcade_api.py` lists the routes that exist, so a
  new route is added there too. The contract page still decides what the API should do.
- **Errors.** Raise `ApiError(status, "a sentence a person can read")`. Every error under
  `/api/` leaves as `ErrorResponse`'s `{"error": ...}`, including ones Django or Ninja
  raise themselves. A schema's validator raises `ValueError` with its own sentence, and
  `ValidationSentence` writes the rest.
- **Who is calling.** A router takes `auth=DeviceAuth()`, and a route reads the device from
  `request.auth`. `DeviceCookie` holds only a signed device id; who is playing is
  `Device.current_player`. Only `GET /profile` needs someone to be playing.
- **What a route can reach.** `GroupDevices(request.auth.group_id)` and `GroupPlayers(...)`
  list and find things in the caller's group and nothing else: 422 for an id of the wrong
  kind, 404 for anything missing or in another group. Each is a `GroupScope` from `core`,
  and a new kind of thing gets its own.
- **Writes from elsewhere.** `OriginMiddleware` refuses any write under `/api/` whose
  `Origin` isn't `ARCADE_ORIGIN`, so a test that writes uses the `lobby` fixture.
- **Times** leave as `ContractTime.format(...)`: UTC, to the second, ending in `Z`. They
  arrive through `InboundTime.validate` on a schema field, which reads any ISO 8601 time.
  A time a device sends goes through `ContractTime.no_later_than_now` before it is stored.
- **Things a device sends** are recorded by a `…Recorder` service with `get_or_create`
  on the device-made id, so a repeat changes nothing. A repeat that names a different
  parent is a 422.
- **Events are taken as they come.** `Event.data` holds the whole event as it was sent,
  and only its id, seq, time and type are checked, by `EventEnvelope`. Never validate what
  else an event carries, and never keep a list of allowed types or skills. Anything that
  reads an event's data later has to cope with whatever is there.
- **Set aside means kept.** An event that can't be filed goes to `SetAsideEvent` with the
  reason. Nothing a device sends is ever dropped.
- **A run's state** comes from `RunStatus(run).state()`, worked out when asked and never
  stored, so a late event changes it.
- **Reading what an event carries** is a `…Reading` class's job: `AnswerReading`,
  `AwardReading` and `FinishReading`, in the events app, take an event's data and give back
  each value, or none when it is missing or the wrong kind. Nothing else looks inside
  `Event.data`.
- **What a player has is worked out when asked** too. `PlayerItems(player).held()` reads
  their `award` events and their gifts and gives each item once, as a `HeldItem`, from the
  first time they got it. Nothing is written when an award arrives, so a late one shows the
  next time anyone looks. A new way to get an item is another source in `PlayerItems`.
- **Points are worked out when asked** as well. `PlayerPoints(player)` adds up their
  `points` events, through `PointsReading`, and takes off what their purchases cost.
  Nothing is written when points arrive.
- **A player's schema asks `PlayerPointsSource` for their points.** Players sits below the
  apps that know about events and purchases, so `ItemsConfig.ready` hands the answer down
  to core. Never import `items` from `players` to get them.
- **Buying is `PlayerShop(player).buy(item, cost)`**, which locks the player's row, so two
  purchases can't spend the same points. It gives back what they already have, at no cost,
  if they have the item however they got it. Conduit never checks a cost against anything
  but the player's points: the lobby says what things cost.
- **A PIN is kept like a password**, hashed, in `User.pin_hash`. `UserPin(user)` sets
  one and says whether one matches, and `PinShape` says what one looks like. The users
  page sets it through `UserAdminForm`, which refuses one someone else has.
- **Whose PIN it is** comes from `PinHolders().holder_of(pin)`: the admin, a 403 that
  notes the wrong guess, or a 429 from `PinLock` once there are five within ten minutes.
  Every route that takes a PIN goes through it, so they all share one lock. A guess made
  while locked isn't noted, or the lock would never open.
- **An error that says how long to wait** is `ApiError(429, sentence, retry_after=seconds)`,
  which leaves with a `Retry-After` header.
- **Settings are taken as they come**, like events and avatars. `SettingsShape` checks
  the keys and values the contract gives and nothing more, and conduit keeps no list of
  what a setting means.
- **What is in force is worked out when asked.** `GroupSettings(group_id, game, player)`
  reads the latest `Setting` for each key and leaves out one that was put back. A change
  adds rows and never edits one, and a change to what is already in force adds nothing.
  `game` is blank for the arcade's own, and `player` is none for everyone.
- **A player's settings are a layer of their own.** Conduit never merges a player's with
  everyone's: the lobby and jamma take the player's, then everyone's, then the default.
- **A release is a change to `VERSION`.** Merging to `main` publishes the image and tags
  the commit when `VERSION` names a version with no tag yet. Raise it in the stage's own
  pull request.
- **A gift is made on the admin page and nowhere else**, and can't be changed or taken
  back. `GiftAdmin` sets who gave it. The item box is filled in by
  `conduit/static/js/gift-items.js`, which reads the lobby's list in the browser, so conduit
  itself still knows no item by name.
- **Runs are loaded with their events** by `PlayedRuns(runs).statuses()`, in two queries
  however many there are. Each `RunStatus` it hands back holds its events, so its state
  and its `finish` cost nothing more. The finish is the first one, by seq.
- **A report is worked out when asked** and never stored. `PlayerReport` feeds a
  `GameTally` and a `SkillTally`, so a late event changes the next report. Add a number
  to a report by adding it to a tally.
- **A leaderboard is worked out when asked** too. `Leaderboard` gives each player one
  `Standing`, and `LeaderboardBy` reads `by` and picks the kind: `ScoreStanding`,
  `StatStanding` or `WinsStanding`. A new way to rank is a new standing and a line in
  `LeaderboardBy`.
- **Days** arrive through `InboundDay.validate` on a query parameter. `RunPeriod` holds
  the first and the last day and is told the time zone when it is asked for runs, so
  one period serves players in different zones.
- **A name ending in `_at` is always a time**, as is `…At` or a bare `at` on the wire.
  Name every time that way, and nothing else.
- **A query parameter** is `Query(None, alias="from", description=...)`. Ruff's
  `extend-immutable-calls` lists `ninja.Query` so that default is allowed. Add the next
  Ninja parameter class there when a route first needs it.
- **The admin page** is Django's admin at `/admin/`, served as `ArcadeAdminSite`. A page
  is one `ModelAdmin` in its app's `admin/` package, registered with `@admin.register`.
  A page whose columns come from a higher app lives in that app: the runs page is in
  `events`, because a run's state and outcome are worked out there.
- **Nothing is deleted from the admin page.** Build a page on `KeptForeverAdmin` when an
  admin may add or change, on `ReadOnlyAdmin` when they may only read, and a table inside
  a page on `ReadOnlyInline`. Results are always read-only.
- **A new admin page goes in `ArcadeAdminSite.SECTIONS`**, which sorts the first page
  into two lists. One left out still shows, under "Everything else". A model Django
  registers that the arcade doesn't want goes in `LEFT_OUT`.
- **A test builds an admin address with `quote(id)`**, from `django.contrib.admin.utils`.
  The admin escapes the `_` in an id, so `dev_5C…` typed in raw is read as another id
  about once in two hundred, and the test fails only then.
- **What a game sent is shown with `PrettyJson.of`**, which escapes it. Never mark a
  game's data safe by hand.
- **The admin page's look** is one sheet, `conduit/static/css/arcade-admin.css`, loaded
  last by `conduit/templates/admin/base_site.html`. It sets Django's own CSS variables
  and adds a few rules. Dark is written twice, for the system setting and for the
  switch, and `test_admin_theme.py` keeps the two the same.
- **Times on the admin page are UTC and say so**, through `config/formats`.
- **The admin page's cookies go only to `/admin/`**, as the device's goes only to
  `/api/`. Django's admin guards its own forms, so there is no CSRF middleware, and
  the API's writes are guarded by `OriginMiddleware` as before.
- **Who signs in is a user, and admin is a flag.** `User.is_admin` is true when both of
  Django's `is_staff` and `is_superuser` are, and setting it sets both. The users page
  shows it as one box. Never call a user an adult: adults may play one day, and age is
  not what lets someone run the arcade.
- **The first admin** is made by `FirstAdmin`, which `bin/start` runs through
  `manage.py ensure_first_admin` after migrating. It does nothing once a user is an
  admin.
- **Style sheets and scripts** are served by WhiteNoise from `/static/`, gathered into
  the image by `collectstatic` when it is built.
- **A game's name** is checked with `GameSlug.is_valid`, wherever it arrives.
- **An item** is checked with `ItemSlug.is_valid`, and `ItemSlug.slot_of` says which slot it
  goes in. Conduit keeps no list of items or slots, as it keeps none of games.
- **An avatar** arrives through `AvatarShape(sent).checked()`, which checks the shape the
  contract gives and nothing more. Whether a player has what they wear is the lobby's to
  check, not conduit's.
- **Things under a player and a game** are addressed as
  `/players/{player_id}/games/{game}/<things>/{id}`, as saves are. A fixed word such as
  `current` may sit where an id would, and its route has to be imported before the one
  that takes an id, or the id route answers first.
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
- There is one group. The first device to join makes it, and every later device joins it.
- `GET /players` and `GET /devices` answer `{"players": [...]}` and `{"devices": [...]}`,
  in the order added.
- `PUT /profile` records the session with the time the call arrived, and a later
  `PUT /sessions/<same id>` changes nothing. A session id already used by another player
  or device is refused with 422.
- A nickname is 1 to 20 characters and unique in its group whatever its case.
- `POST /players` needs only a nickname. An avatar left out is `{}`.
- A device's name is null until it is named, then 1 to 40 characters. Names may repeat.
- `PUT /devices/<device>` hands the cookie back every time, so any browser at home can
  become any device by naming its id.
- The cookie lasts 30 days and is renewed whenever the device joins or a player is
  picked. After that the device has to join again, which loses nothing.
- A write with no `Origin` header is refused like one from another site.
- A field in a request body that the contract doesn't list is ignored.
- A body that isn't JSON is a 422.
- The API describes itself at `/api/v1/openapi.json` and `/api/v1/docs`, open to read.
- A time can be any ISO 8601 time, with or without a fraction of a second or a zone. One
  with no zone is taken as UTC, and one in the future is stored as the moment it arrived.
- Sending a session or run again changes nothing, even when its time differs. One that
  names a different player, device, session or game than the first time is a 422.
- A run whose session the API doesn't have is a 404 that names the session, so jamma
  sends the session first.
- A game is any name of lowercase letters, digits and hyphens, up to 63 characters. The
  API keeps no list of games. A version is any text that isn't blank.
- A run's `room` has to be null for now. It will probably become an object, not an id.
- Events are agnostic. A game may send any type, any skill and any extra data without
  declaring it, and the API keeps all of it. This replaces three things on the contract
  page: "there are three types", "a new skill goes on this list before a game sends it",
  and the example of an event set aside because `ms` wasn't a whole number.
- An event still needs an id, a seq, an `at` and a type. One without them, a different
  event under a used id, and a second event on a taken seq are set aside, which means
  kept with the reason. An exact repeat counts as accepted.
- More than 100 events, or a body over one megabyte, is a 413. Events for a run the API
  doesn't have are a 404 that names the run.
- A run with a missing seq is incomplete however long it has been silent, and a run with
  a finish and a gap is incomplete, never won.
- Saves are at `PUT /players/<player>/games/<game>/saves/<save>` and
  `GET /players/<player>/games/<game>/saves/current`. These replace the contract page's
  `/players/<player>/saves/<game>`, and the save's id moves from the body to the path.
- A save has to be made in a session of the player it is for, or it is a 422.
- Suggested and not objected to: of two saves at the same moment the one that arrived
  last is current, and 64 KB is counted as the compact UTF-8 bytes of `data`.
- A save's `savedAt` comes back with the fraction of a second the device sent.
- A player has a `timeZone`, by its name, such as `America/New_York`. The lobby sends it
  when adding or changing a player, it is UTC until set, and it comes back wherever a
  player does. Every time on the wire stays UTC.
- Reports stay at the contract's one address, `GET /players/<player>/report`, covering
  every game at once.
- `from` and `to` are days where the player lives, by their `timeZone`, both included.
- A game's `seconds` is each run from its start to its latest event, in whole seconds.
  A run with no events adds none.
- Only a complete run counts as won, lost, tied or completed, and only a complete run
  can set `bestScore`.
- An answer the report can't judge is left out of the report and stays kept: one with
  no skill, no `correct`, or an `attempt` that isn't 1.
- Suggested for reports and not objected to:
  - A skill's `answers` counts first tries only, so `percentCorrect` is the right ones
    out of `answers`.
  - `runs` counts every run. One still being played is in `runs` and under no ending,
    as is a complete run whose outcome isn't one of the contract's four.
  - A run counts on the day it started, however late its events arrive. Answers count
    whether or not their run was finished.
  - Running out of time is a miss, and `mostPicked` is null when that is the usual
    miss. A miss with no `question` counts towards `percentCorrect` and isn't listed.
  - `percentCorrect` and `medianMs` round a half up. Games and skills are listed by
    name, and questions missed equally often by their text.
  - `from` and `to` read any ISO 8601 date and nothing else, and `from` after `to` is a
    422.
- A player's `points` are their `points` events added up, less what they spent. A
  `points` event that isn't a whole number from 1 to 100 is kept and counts for nothing.
  A purchase's `cost` is a whole number from 1 to 10000.
- A player's items come from `award` events, gifts and purchases, each listed once from
  the first time they got it. An award counts whatever becomes of its run, and one with no item, or
  an item that isn't shaped like one, is kept as an event and gives nothing.
- Settings are at `GET` and `PATCH /settings` for the arcade's own and
  `/games/<game>/settings` for a game's, and the same two under `/players/<player>/` for
  one player. Reading needs no PIN. A key is lowercase letters and digits in parts joined
  by dots or hyphens, up to 60 characters. A value is a whole number from -1000000 to
  1000000 or text of 1 to 200 characters, and null puts one back. More than 100 in one
  call is a 413.
- A PIN is 4 to 8 digits, one admin's, and no two users have the same. Only an admin who
  is switched on has one that works. A PIN shaped wrong is a 422 and isn't a wrong guess.
  One that is nobody's is a 403. Five of those within ten minutes lock every PIN with a
  429 until the oldest is ten minutes old, counted across every device.
- A leaderboard's `at` is a time: when the run that set the value finished, and for
  `wins`, when the latest win finished.
- Players level on the same value are a tie, listed in no promised order.
- A `by` that is left out means `score`. One that isn't `score`, `wins` or
  `stats.<name>` is a 422.
- The admin page is at `/admin/` on the arcade's address, and its style sheets are at
  `/static/`. Conduit serves both, so the gateway routes both to it.
- The admin page has the arcade's own look, not Django's default.
- Whoever signs in to the admin page is a user, and being an admin is a flag on that
  user. The contract page calls this person an adult, which is to change: an adult may
  be a player one day.
- The first admin is made when the container starts, from `FIRST_ADMIN_USERNAME` and
  `FIRST_ADMIN_PASSWORD`, if no user is an admin yet.
- Nothing can be deleted from the admin page, and sessions, runs, events, saves and the
  set-aside pile can't be changed there. Anything beyond that is done by hand in a
  shell.
- Putting an older save back is not built. It waits for real saves that show what is
  needed.
- Suggested for the admin page and not objected to:
  - It shows every time in UTC.
  - A user added there is an admin unless the box is unticked, and is switched off,
    not deleted. A user who isn't an admin can't sign in anywhere yet.
  - A password that is easy to guess stops the container from starting, with the reason.
  - A player added there before any device has joined makes the group.
  - A player's nickname and time zone, and a device's name, are all an admin can change.
- Suggested for leaderboards and not objected to:
  - `from` and `to` are days where each player lives, so the same dates cover different
    hours for players in different time zones.
  - Only a complete run counts, and it counts on the day it started.
  - A player with nothing to show isn't listed: no score, no such stat, or no wins. A
    stat that isn't a whole number is skipped.
  - A game nobody has played has an empty board, since the API keeps no list of games.
  - A best reached twice keeps the first time it was reached.
