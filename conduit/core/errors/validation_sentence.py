from typing import Any

from conduit.core.errors.error_response import ErrorResponse
from conduit.core.times import ContractTime, InboundDay, InboundTime


class ValidationSentence:
    NO_BODY = "The request needs a JSON body"
    BODY_NOT_AN_OBJECT = "The request body must be a JSON object"
    NOT_JSON = "The request body isn't JSON"
    UNEXPECTED = "{field} isn't what this call expects"
    BY_TYPE = {
        "missing": "{field} is missing",
        "string_type": "{field} must be text",
        "dict_type": "{field} must be an object",
        "none_required": "{field} must be null",
        InboundDay.ERROR_TYPE: "{field} must be a date like " + InboundDay.EXAMPLE,
        InboundTime.ERROR_TYPE: "{field} must be a time like " + ContractTime.EXAMPLE,
    }
    OWN_SENTENCE_TYPE = "value_error"
    BODY_SOURCE = "body"

    def __init__(self, errors: list[dict[str, Any]]) -> None:
        self.errors = errors

    def __str__(self) -> str:
        if not self.errors:
            return ErrorResponse.default_message(422)
        return self._sentence_for(self.errors[0])

    def _sentence_for(self, error: dict[str, Any]) -> str:
        own_sentence = error.get("ctx", {}).get("error")
        if error["type"] == self.OWN_SENTENCE_TYPE and own_sentence:
            return str(own_sentence)
        field = self._field_named_by(error["loc"])
        if field is None:
            return (
                self.NO_BODY if error["type"] == "missing" else self.BODY_NOT_AN_OBJECT
            )
        return self.BY_TYPE.get(error["type"], self.UNEXPECTED).format(field=field)

    def _field_named_by(self, location: tuple[Any, ...]) -> str | None:
        source, *rest = location
        parts = rest[1:] if source == self.BODY_SOURCE else rest
        return ".".join(str(part) for part in parts) or None
