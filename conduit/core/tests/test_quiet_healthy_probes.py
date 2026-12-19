import logging

from conduit.core.log_filters import QuietHealthyProbes


class TestQuietHealthyProbes:
    @staticmethod
    def access_log_record(path: str, status: str) -> logging.LogRecord:
        return logging.LogRecord(
            name="gunicorn.access",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="%(U)s %(s)s",
            args=({"U": path, "s": status},),
            exc_info=None,
        )

    def test_drops_a_probe_that_found_the_api_healthy(self) -> None:
        record = self.access_log_record("/healthz", "200")

        assert not QuietHealthyProbes().filter(record)

    def test_keeps_a_probe_that_found_the_api_unhealthy(self) -> None:
        record = self.access_log_record("/healthz", "503")

        assert QuietHealthyProbes().filter(record)

    def test_keeps_every_other_request(self) -> None:
        record = self.access_log_record("/api/v1/profile", "200")

        assert QuietHealthyProbes().filter(record)

    def test_keeps_a_record_that_isnt_about_a_request(self) -> None:
        record = logging.LogRecord(
            name="gunicorn.access",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="Booting worker with pid: %s",
            args=(8,),
            exc_info=None,
        )

        assert QuietHealthyProbes().filter(record)
