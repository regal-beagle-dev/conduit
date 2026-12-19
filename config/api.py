from conduit.core.api import ArcadeApi
from conduit.core.api import routes as profile
from conduit.devices.api import routes as devices
from conduit.players.api import routes as players

api = ArcadeApi()

api.add_router("", devices.router)
api.add_router("", players.router)
api.add_router("", profile.router)
