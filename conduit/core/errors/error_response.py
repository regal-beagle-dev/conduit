from django.http import JsonResponse


class ErrorResponse(JsonResponse):
    DEFAULT_MESSAGES = {
        400: "The request couldn't be read",
        401: "Nobody is playing on this device",
        403: "This write came from another site",
        404: "No such thing, or it belongs to another group",
        405: "This address doesn't take that kind of request",
        413: "That is too big to take in one request",
        422: "The request doesn't match what this call expects",
        429: "Too many tries",
        500: "Something went wrong in the API",
        503: "The API can't answer right now",
    }
    FALLBACK_MESSAGE = "Something went wrong"

    def __init__(self, status: int, message: str | None = None) -> None:
        super().__init__(
            {"error": message or self.default_message(status)}, status=status
        )

    @classmethod
    def default_message(cls, status: int) -> str:
        return cls.DEFAULT_MESSAGES.get(status, cls.FALLBACK_MESSAGE)
