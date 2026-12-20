import json
from http.client import HTTPConnection, HTTPSConnection
from http.cookies import SimpleCookie
from typing import Any
from urllib.parse import urlsplit

from play_through.arcade_response import ArcadeResponse


class ArcadeBrowser:
    READS = frozenset({"GET", "HEAD"})
    TIMEOUT_SECONDS = 10

    def __init__(self, base_url: str, origin: str, host: str) -> None:
        self.address = urlsplit(base_url)
        self.origin = origin
        self.host = host
        self.cookies: dict[str, str] = {}

    def another(self) -> ArcadeBrowser:
        return ArcadeBrowser(self.address.geturl(), self.origin, self.host)

    def call(
        self,
        method: str,
        path: str,
        body: Any = None,
        *,
        origin: str | None = None,
        send_cookies: bool = True,
    ) -> ArcadeResponse:
        connection = self._connect()
        try:
            connection.request(
                method,
                path,
                body=None if body is None else json.dumps(body),
                headers=self._headers(method, body, origin, send_cookies),
            )
            reply = connection.getresponse()
            return self._read(
                reply.status, reply.read(), reply.msg.get_all("Set-Cookie")
            )
        finally:
            connection.close()

    def _connect(self) -> HTTPConnection:
        secure = self.address.scheme == "https"
        connection_class = HTTPSConnection if secure else HTTPConnection
        return connection_class(
            self.address.hostname, self.address.port, timeout=self.TIMEOUT_SECONDS
        )

    def _headers(
        self, method: str, body: Any, origin: str | None, send_cookies: bool
    ) -> dict[str, str]:
        headers = {"Host": self.host}
        if method not in self.READS:
            headers["Origin"] = origin or self.origin
        if body is not None:
            headers["Content-Type"] = "application/json"
        if send_cookies and self.cookies:
            headers["Cookie"] = "; ".join(
                f"{name}={value}" for name, value in self.cookies.items()
            )
        return headers

    def _read(
        self, status: int, raw_body: bytes, set_cookie_headers: list[str] | None
    ) -> ArcadeResponse:
        cookie = None
        for header in set_cookie_headers or []:
            for name, morsel in SimpleCookie(header).items():
                self.cookies[name] = morsel.value
                cookie = morsel
        body = json.loads(raw_body) if raw_body else None
        return ArcadeResponse(status, body, cookie)
