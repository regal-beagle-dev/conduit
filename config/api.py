from ninja import NinjaAPI

from conduit.core.errors import ErrorHandlers
from conduit.devices.api import devices_api
from conduit.play.api import profile_api
from conduit.players.api import players_api

# The contract page is the API's only description, so Ninja's generated one is off.
api = NinjaAPI(title="conduit", version="1", docs_url=None, openapi_url=None)
ErrorHandlers(api).install()

api.add_router("", devices_api.router)
api.add_router("", players_api.router)
api.add_router("", profile_api.router)
