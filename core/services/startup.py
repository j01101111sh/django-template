"""Prepare the database before a container starts its role.

On PostgreSQL this waits for the server, then migrates and runs the startup hooks
under an advisory lock, so containers that start together take turns. SQLite is a
local file, so there is nothing to wait for and no lock.

See docs/docker.md.
"""

import logging
import time
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from typing import Protocol

from django.conf import settings
from django.core.management import call_command
from django.db import DEFAULT_DB_ALIAS, OperationalError, connections
from django.utils.module_loading import import_string

logger = logging.getLogger(__name__)

# Any fixed bigint works, as long as nothing else in the project uses it. This one is
# the ASCII bytes "prepare\0".
PREPARE_LOCK_KEY = int.from_bytes(b"prepare\x00", "big")

FIRST_RETRY_DELAY_SECONDS = 0.5
MAX_RETRY_DELAY_SECONDS = 5.0


class DatabaseUnavailableError(Exception):
    """The database cannot be opened. The message is safe to log."""


class Connectable(Protocol):
    """The part of a database connection that ``wait_for_database`` uses."""

    def ensure_connection(self) -> None:
        """Open the connection if it is not open."""
        ...

    def close(self) -> None:
        """Close the connection."""
        ...


def wait_for_database(
    timeout_seconds: float,
    *,
    connection: Connectable | None = None,
    sleep: Callable[[float], None] = time.sleep,
    monotonic: Callable[[], float] = time.monotonic,
) -> None:
    """Block until PostgreSQL accepts a connection, retrying with growing delays.

    Args:
        timeout_seconds: Give up after this long.
        connection: The connection to try; the default database's when ``None``.
        sleep: Waits between attempts. Replaced in tests.
        monotonic: The clock that measures the timeout. Replaced in tests.

    Raises:
        DatabaseUnavailableError: If no attempt succeeded in time.
    """
    target = connections[DEFAULT_DB_ALIAS] if connection is None else connection
    deadline = monotonic() + timeout_seconds
    delay = FIRST_RETRY_DELAY_SECONDS
    while True:
        try:
            target.ensure_connection()
        except OperationalError as error:
            target.close()
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise DatabaseUnavailableError(
                    f"PostgreSQL did not accept a connection within "
                    f"{timeout_seconds:g} seconds. Check DATABASE_URL and that the "
                    "server is running.",
                ) from error
            pause = min(delay, remaining)
            logger.warning("PostgreSQL is not ready; retrying in %.1f s", pause)
            sleep(pause)
            delay = min(delay * 2, MAX_RETRY_DELAY_SECONDS)
        else:
            return


def open_sqlite() -> None:
    """Open the SQLite database, creating the file if there is none.

    Raises:
        DatabaseUnavailableError: If the file cannot be opened.
    """
    connection = connections[DEFAULT_DB_ALIAS]
    try:
        connection.ensure_connection()
    except OperationalError as error:
        raise DatabaseUnavailableError(
            f"Cannot open the SQLite database {connection.settings_dict['NAME']}. "
            "Check that its folder exists and that this user can write to it.",
        ) from error


@contextmanager
def advisory_lock() -> Generator[None]:
    """Hold a PostgreSQL advisory lock for the ``with`` block.

    Another process waits here until this one releases it. PostgreSQL releases it by
    itself if this process dies.
    """
    connection = connections[DEFAULT_DB_ALIAS]
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s)", [PREPARE_LOCK_KEY])
        row = cursor.fetchone()
        if row is None or not row[0]:
            logger.info("Another container is preparing the database; waiting")
            cursor.execute("SELECT pg_advisory_lock(%s)", [PREPARE_LOCK_KEY])
    try:
        yield
    finally:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_unlock(%s)", [PREPARE_LOCK_KEY])


def migrate_and_run_hooks(hooks: Sequence[str]) -> None:
    """Apply missing migrations, then call each hook, named by its dotted path."""
    call_command("migrate", interactive=False)
    for path in hooks:
        logger.info("Running startup hook %s", path)
        import_string(path)()


def prepare_database(wait_seconds: float) -> None:
    """Get the default database ready to use.

    Raises:
        DatabaseUnavailableError: If the database cannot be opened.
    """
    if connections[DEFAULT_DB_ALIAS].vendor == "sqlite":
        open_sqlite()
        migrate_and_run_hooks(settings.STARTUP_HOOKS)
    else:
        wait_for_database(wait_seconds)
        with advisory_lock():
            migrate_and_run_hooks(settings.STARTUP_HOOKS)
    logger.info("The database is ready")
