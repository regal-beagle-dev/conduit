import os

from conduit.core.log_filters import QuietHealthyProbes

bind = "0.0.0.0:8080"
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
worker_class = "gthread"
threads = 4

# Both keep gunicorn from writing to the container's own files, which may be read-only.
worker_tmp_dir = "/dev/shm"  # noqa: S108
control_socket_disable = True

accesslog = "-"


def on_starting(server) -> None:
    server.log.access_log.addFilter(QuietHealthyProbes())
