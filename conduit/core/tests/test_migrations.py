import pytest
from django.core.management import call_command


class TestMigrations:
    @pytest.mark.django_db
    def test_match_the_models(self) -> None:
        call_command("makemigrations", "--check", "--dry-run")
