from conduit.core.slugs import SettingKey


class SettingsShape:
    LEAST = -1_000_000
    MOST = 1_000_000
    TEXT_MAX_LENGTH = 200
    EXAMPLE = {"points.win": 10, "cost.head.wizard-hat": 80, "points.later-try": None}
    NOT_AN_OBJECT = "settings must be an object"
    NOT_A_KEY = (
        "settings.{key} isn't a key: lowercase letters and digits, in parts joined "
        f"by dots or hyphens, up to {SettingKey.MAX_LENGTH} characters"
    )
    NOT_A_VALUE = (
        "settings.{key} must be a whole number from "
        f"{LEAST} to {MOST}, text of 1 to {TEXT_MAX_LENGTH} characters, or null"
    )

    def __init__(self, sent: object) -> None:
        self.sent = sent

    def checked(self) -> dict[str, int | str | None]:
        if not isinstance(self.sent, dict):
            raise ValueError(self.NOT_AN_OBJECT)
        for key, value in self.sent.items():
            if not SettingKey.is_valid(key):
                raise ValueError(self.NOT_A_KEY.format(key=key))
            if not self._is_a_value(value):
                raise ValueError(self.NOT_A_VALUE.format(key=key))
        return self.sent

    def _is_a_value(self, value: object) -> bool:
        if value is None:
            return True
        if isinstance(value, bool):
            return False
        if isinstance(value, int):
            return self.LEAST <= value <= self.MOST
        return isinstance(value, str) and 1 <= len(value) <= self.TEXT_MAX_LENGTH
