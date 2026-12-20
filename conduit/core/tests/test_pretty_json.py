from django.utils.safestring import SafeString

from conduit.core.admin import PrettyJson


class TestPrettyJson:
    def test_lays_json_out_over_lines_with_its_keys_in_order(self) -> None:
        shown = PrettyJson.of({"score": 1200, "outcome": "won"})

        assert shown == (
            '<pre class="arcade-json">{\n'
            "  &quot;outcome&quot;: &quot;won&quot;,\n"
            "  &quot;score&quot;: 1200\n"
            "}</pre>"
        )

    def test_is_safe_to_put_in_a_page_whatever_a_game_sent(self) -> None:
        shown = PrettyJson.of({"question": "<script>alert(1)</script>"})

        assert isinstance(shown, SafeString)
        assert "<script>" not in shown
        assert "&lt;script&gt;" in shown

    def test_keeps_letters_and_signs_as_they_were_sent(self) -> None:
        assert "7 × 8" in PrettyJson.of({"question": "7 × 8"})

    def test_shows_json_that_isnt_an_object(self) -> None:
        assert PrettyJson.of(None) == '<pre class="arcade-json">null</pre>'
        assert PrettyJson.of([1, 2]) == '<pre class="arcade-json">[\n  1,\n  2\n]</pre>'
