from datetime import UTC, datetime


class ContractTime:
    FORMAT = "%Y-%m-%dT%H:%M:%SZ"

    @classmethod
    def format(cls, moment: datetime) -> str:
        return moment.astimezone(UTC).strftime(cls.FORMAT)
