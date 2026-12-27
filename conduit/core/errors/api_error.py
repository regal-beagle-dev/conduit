class ApiError(Exception):
    def __init__(
        self,
        status: int,
        message: str | None = None,
        *,
        retry_after: int | None = None,
    ) -> None:
        self.status = status
        self.message = message
        self.retry_after = retry_after
        super().__init__(status, message)
