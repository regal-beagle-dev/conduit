import pytest
from pydantic import ValidationError

from conduit.devices.api.schemas import DeviceSchemaInbound


class TestDeviceSchemaInbound:
    def test_takes_a_name(self) -> None:
        assert DeviceSchemaInbound(name="kitchen laptop").name == "kitchen laptop"

    def test_trims_the_space_around_a_name(self) -> None:
        assert DeviceSchemaInbound(name="  kitchen laptop \n").name == "kitchen laptop"

    @pytest.mark.parametrize("length", [1, 40])
    def test_takes_a_name_of_1_to_40_characters(self, length: int) -> None:
        assert len(DeviceSchemaInbound(name="k" * length).name) == length

    @pytest.mark.parametrize("name", ["", "   ", "k" * 41])
    def test_refuses_a_name_that_is_blank_or_too_long(self, name: str) -> None:
        with pytest.raises(ValidationError) as refusal:
            DeviceSchemaInbound(name=name)

        assert "name must be 1 to 40 characters" in str(refusal.value)

    def test_counts_characters_after_trimming(self) -> None:
        assert DeviceSchemaInbound(name=" " * 10 + "k" * 40).name == "k" * 40

    @pytest.mark.parametrize("not_text", [None, 5, ["kitchen laptop"]])
    def test_refuses_a_name_that_isnt_text(self, not_text: object) -> None:
        with pytest.raises(ValidationError):
            DeviceSchemaInbound(name=not_text)

    def test_needs_a_name(self) -> None:
        with pytest.raises(ValidationError):
            DeviceSchemaInbound()

    def test_ignores_a_field_the_contract_doesnt_list(self) -> None:
        device = DeviceSchemaInbound(name="kitchen laptop", colour="red")

        assert device.model_dump() == {"name": "kitchen laptop"}
