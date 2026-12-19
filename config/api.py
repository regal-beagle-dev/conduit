from ninja import NinjaAPI

from conduit.core.api import routes as profile
from conduit.core.errors import ErrorHandlers
from conduit.devices.api import routes as devices
from conduit.players.api import routes as players

# The contract page is the API's only description, so Ninja's generated one is off.
api = NinjaAPI(title="conduit", version="1", docs_url=None, openapi_url=None)
ErrorHandlers(api).install()

api.add_router("", devices.router)
api.add_router("", players.router)
api.add_router("", profile.router)
