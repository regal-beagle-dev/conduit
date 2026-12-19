import logging

from django.db import Error
from django.db import connection as default_connection
from django.db.backends.base.base import BaseDatabaseWrapper

logger = logging.getLogger(__name__)


class DatabaseProbe:
    def __init__(self, connection: BaseDatabaseWrapper | None = None) -> None:
        self.connection = default_connection if connection is None else connection

    def is_reachable(self) -> bool:
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Error as error:
            logger.warning("The database can't be reached: %s", error)
            return False
        return True
