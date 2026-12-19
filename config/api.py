from conduit.core.api import ArcadeApi
from conduit.core.api import routes as profile
from conduit.devices.api import routes as devices
from conduit.events.api import routes as events
from conduit.players.api import routes as players
from conduit.runs.api import routes as runs

api = ArcadeApi()

api.add_router("", devices.router)
api.add_router("", players.router)
api.add_router("", profile.router)
api.add_router("", runs.router)
api.add_router("", events.router)
