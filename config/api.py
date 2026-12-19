from ninja import NinjaAPI

from conduit.core.errors import ErrorHandlers

# The contract page is the API's only description, so Ninja's generated one is off.
api = NinjaAPI(title="conduit", version="1", docs_url=None, openapi_url=None)
ErrorHandlers(api).install()
