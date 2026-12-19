from typing import Any

import environ


class DatabaseUrl:
    LOCAL = "postgres://conduit:conduit@127.0.0.1:54330/conduit"
    CONNECT_TIMEOUT_SECONDS = 3
    CONNECTION_MAX_AGE_SECONDS = 60

    def __init__(self, url: str) -> None:
        self.url = url

    def as_settings(self) -> dict[str, Any]:
        settings = environ.Env.db_url_config(self.url)
        settings["CONN_MAX_AGE"] = self.CONNECTION_MAX_AGE_SECONDS
        settings["CONN_HEALTH_CHECKS"] = True
        options = settings.setdefault("OPTIONS", {})
        options["connect_timeout"] = self.CONNECT_TIMEOUT_SECONDS
        return settings
