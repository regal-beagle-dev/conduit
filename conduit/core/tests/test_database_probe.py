import logging
from unittest.mock import Mock

import pytest
from django.db import OperationalError

from conduit.core.probes import DatabaseProbe


class TestDatabaseProbe:
    @pytest.fixture
    def refusing_connection(self) -> Mock:
        connection = Mock()
        connection.cursor.side_effect = OperationalError("connection refused")
        return connection

    @pytest.mark.django_db
    def test_reaches_a_database_that_answers(self) -> None:
        assert DatabaseProbe().is_reachable()

    def test_does_not_reach_a_database_that_refuses(
        self, refusing_connection: Mock
    ) -> None:
        assert not DatabaseProbe(refusing_connection).is_reachable()

    def test_logs_why_the_database_cant_be_reached(
        self, refusing_connection: Mock, caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.WARNING):
            DatabaseProbe(refusing_connection).is_reachable()

        assert "connection refused" in caplog.text
