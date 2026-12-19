from typing import Any

import pytest

from conduit.core.errors import ErrorResponse, ValidationSentence


class TestValidationSentence:
    @staticmethod
    def error(kind: str, *location: Any, **details: Any) -> dict[str, Any]:
        return {"type": kind, "loc": location, "msg": "from pydantic", **details}

    def test_says_which_field_is_missing(self) -> None:
        errors = [self.error("missing", "body", "payload", "nickname")]

        assert str(ValidationSentence(errors)) == "nickname is missing"

    @pytest.mark.parametrize(
        ("kind", "sentence"),
        [
            ("string_type", "nickname must be text"),
            ("dict_type", "nickname must be an object"),
            ("none_required", "nickname must be null"),
            ("contract_day", "nickname must be a date like 2026-12-17"),
        ],
    )
    def test_says_what_a_field_of_the_wrong_kind_must_be(
        self, kind: str, sentence: str
    ) -> None:
        errors = [self.error(kind, "body", "payload", "nickname")]

        assert str(ValidationSentence(errors)) == sentence

    def test_shows_what_a_time_should_look_like(self) -> None:
        errors = [self.error("contract_time", "body", "payload", "startedAt")]

        assert str(ValidationSentence(errors)) == (
            "startedAt must be a time like 2026-12-17T18:30:00Z"
        )

    def test_uses_the_sentence_a_schema_wrote_itself(self) -> None:
        errors = [
            self.error(
                "value_error",
                "body",
                "payload",
                "nickname",
                ctx={"error": "nickname must be 1 to 20 characters"},
            )
        ]

        assert str(ValidationSentence(errors)) == "nickname must be 1 to 20 characters"

    def test_says_when_there_is_no_body_at_all(self) -> None:
        errors = [self.error("missing", "body", "payload")]

        assert str(ValidationSentence(errors)) == ValidationSentence.NO_BODY

    def test_says_when_the_body_isnt_an_object(self) -> None:
        errors = [self.error("model_attributes_type", "body", "payload")]

        assert str(ValidationSentence(errors)) == ValidationSentence.BODY_NOT_AN_OBJECT

    def test_names_a_field_inside_a_list(self) -> None:
        errors = [self.error("missing", "body", "payload", "events", 3, "seq")]

        assert str(ValidationSentence(errors)) == "events.3.seq is missing"

    def test_names_a_field_that_isnt_in_the_body(self) -> None:
        errors = [self.error("missing", "query", "from")]

        assert str(ValidationSentence(errors)) == "from is missing"

    def test_reports_the_first_problem_only(self) -> None:
        errors = [
            self.error("missing", "body", "payload", "nickname"),
            self.error("dict_type", "body", "payload", "avatar"),
        ]

        assert str(ValidationSentence(errors)) == "nickname is missing"

    def test_still_names_the_field_for_a_kind_of_problem_it_doesnt_know(self) -> None:
        errors = [self.error("something_new", "body", "payload", "nickname")]

        assert (
            str(ValidationSentence(errors)) == "nickname isn't what this call expects"
        )

    def test_falls_back_when_ninja_gives_no_details(self) -> None:
        assert str(ValidationSentence([])) == ErrorResponse.default_message(422)
