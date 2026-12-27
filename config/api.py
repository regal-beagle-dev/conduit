from conduit.adjustments.api import routes as adjustments
from conduit.core.api import ArcadeApi
from conduit.core.api import routes as profile
from conduit.devices.api import routes as devices
from conduit.events.api import routes as events
from conduit.items.api import routes as items
from conduit.leaderboards.api import routes as leaderboards
from conduit.players.api import routes as players
from conduit.reports.api import routes as reports
from conduit.runs.api import routes as runs
from conduit.saves.api import routes as saves
from conduit.users.api import routes as users

api = ArcadeApi()

api.add_router("", devices.router)
api.add_router("", players.router)
api.add_router("", profile.router)
api.add_router("", runs.router)
api.add_router("", events.router)
api.add_router("", saves.router)
api.add_router("", reports.router)
api.add_router("", leaderboards.router)
api.add_router("", items.router)
api.add_router("", users.router)
api.add_router("", adjustments.router)
