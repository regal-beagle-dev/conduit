import logging


class QuietHealthyProbes(logging.Filter):
    PATH = "/healthz"
    GUNICORN_PATH_KEY = "U"
    GUNICORN_STATUS_KEY = "s"

    def filter(self, record: logging.LogRecord) -> bool:
        request = record.args if isinstance(record.args, dict) else {}
        is_healthy_probe = (
            request.get(self.GUNICORN_PATH_KEY) == self.PATH
            and str(request.get(self.GUNICORN_STATUS_KEY)) == "200"
        )
        return not is_healthy_probe
