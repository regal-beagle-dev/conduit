import re
import secrets

import pytest

from conduit.core.ids import IdPrefix, PrefixedId


class TestPrefixedId:
    CONTRACT_RULE = re.compile(r"^[a-z]{3}_[0-9A-Za-z]{24}$")
    CONTRACT_EXAMPLES = (
        "plr_2EPRDw3pe1X3GnxBfUpHgo30",
        "dev_543a2xEDC0lLkBu47wi09qTJ",
        "ses_gia2h14tN0X6W5tQHHZjDGyu",
        "evt_qp2ocBwjYsyAcfWVpdrhLZdf",
        "evt_Xq81mBn2Lk0PzR4tYw7uVc3a",
        "sav_qNlm4NsbqLtOUaug2L5uOe16",
    )
    NOT_IDS = (
        "",
        "plr",
        "plr_",
        "plr_2EPRDw3pe1X3GnxBfUpHgo3",
        "plr_2EPRDw3pe1X3GnxBfUpHgo300",
        "plr_2EPRDw3pe1X3GnxBfUpHgo30\n",
        " plr_2EPRDw3pe1X3GnxBfUpHgo30",
        "PLR_2EPRDw3pe1X3GnxBfUpHgo30",
        "pl_2EPRDw3pe1X3GnxBfUpHgo30x",
        "plrr_2EPRDw3pe1X3GnxBfUpHgo3",
        "plr-2EPRDw3pe1X3GnxBfUpHgo30",
        "plr_2EPRDw3pe1X3Gnx-fUpHgo30",
        "plr_2EPRDw3pe1X3Gnx_fUpHgo30",
        "plr_٢EPRDw3pe1X3GnxBfUpHgo30",
        "plr_2ÉPRDw3pe1X3GnxBfUpHgo30",
        b"plr_2EPRDw3pe1X3GnxBfUpHgo30",
        None,
        42,
        ["plr_2EPRDw3pe1X3GnxBfUpHgo30"],
    )

    @pytest.mark.parametrize("prefix", list(IdPrefix))
    def test_generates_an_id_that_matches_the_contracts_rule(
        self, prefix: IdPrefix
    ) -> None:
        generated = PrefixedId.generate(prefix)

        assert self.CONTRACT_RULE.match(generated)
        assert generated.startswith(f"{prefix.value}_")
        assert len(generated) == PrefixedId.LENGTH == 28
        assert PrefixedId.is_valid(generated, prefix)

    def test_generates_from_a_prefix_given_as_text(self) -> None:
        assert PrefixedId.generate("plr").startswith("plr_")

    def test_refuses_to_generate_for_a_prefix_the_contract_doesnt_have(self) -> None:
        with pytest.raises(ValueError, match="xyz"):
            PrefixedId.generate("xyz")

    def test_does_not_repeat_itself(self) -> None:
        generated = {PrefixedId.generate(IdPrefix.EVENT) for _ in range(20_000)}

        assert len(generated) == 20_000

    def test_uses_every_letter_and_digit(self) -> None:
        random_parts = "".join(
            PrefixedId.generate(IdPrefix.EVENT)[4:] for _ in range(2_000)
        )

        assert set(random_parts) == set(PrefixedId.ALPHABET)
        assert len(PrefixedId.ALPHABET) == 62

    def test_draws_from_the_secure_random_source(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        alphabets_asked_for = []

        def always_a(alphabet: str) -> str:
            alphabets_asked_for.append(alphabet)
            return "A"

        monkeypatch.setattr(secrets, "choice", always_a)

        assert PrefixedId.generate(IdPrefix.PLAYER) == "plr_" + "A" * 24
        assert alphabets_asked_for == [PrefixedId.ALPHABET] * 24

    @pytest.mark.parametrize("example", CONTRACT_EXAMPLES)
    def test_accepts_the_contracts_examples(self, example: str) -> None:
        assert PrefixedId.is_valid(example)
        assert PrefixedId.is_valid(example, example[:3])

    @pytest.mark.parametrize("not_an_id", NOT_IDS)
    def test_rejects_anything_else(self, not_an_id: object) -> None:
        assert not PrefixedId.is_valid(not_an_id)
        assert not PrefixedId.is_valid(not_an_id, IdPrefix.PLAYER)

    def test_rejects_an_id_of_another_kind(self) -> None:
        session_id = PrefixedId.generate(IdPrefix.SESSION)

        assert PrefixedId.is_valid(session_id)
        assert PrefixedId.is_valid(session_id, IdPrefix.SESSION)
        assert not PrefixedId.is_valid(session_id, IdPrefix.PLAYER)

    def test_accepts_any_three_letters_when_no_kind_is_asked_for(self) -> None:
        assert PrefixedId.is_valid("xyz_2EPRDw3pe1X3GnxBfUpHgo30")

    @pytest.mark.parametrize("prefix", list(IdPrefix))
    def test_database_pattern_accepts_only_its_own_kind(self, prefix: IdPrefix) -> None:
        pattern = PrefixedId.database_pattern(prefix).removesuffix("$") + r"\Z"

        assert re.match(pattern, PrefixedId.generate(prefix))
        for other in IdPrefix:
            if other is not prefix:
                assert not re.match(pattern, PrefixedId.generate(other))
