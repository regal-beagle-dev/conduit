from ninja import NinjaAPI

from conduit.core.errors import ErrorHandlers
from conduit.devices.api.routes import devices
from conduit.play.api.routes import profile
from conduit.players.api.routes import players

# The contract page is the API's only description, so Ninja's generated one is off.
api = NinjaAPI(title="conduit", version="1", docs_url=None, openapi_url=None)
ErrorHandlers(api).install()

api.add_router("", devices.router)
api.add_router("", players.router)
api.add_router("", profile.router)
