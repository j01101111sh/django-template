"""Container entrypoint: prepare the app, then become the requested role.

Run as ``python -m config.entrypoint <role> [arguments for the role]``. It generates
missing secret keys, prepares the database (``core.services.startup``), and replaces
itself with the role's command, so the role is PID 1 and gets Docker's SIGTERM.

See docs/docker.md.
"""

import argparse
import logging
import os
import signal
import sys
from collections.abc import Sequence
from pathlib import Path
from types import FrameType
from typing import NoReturn

import django
from django.apps import apps
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connections
from dotenv import load_dotenv

from config.secret_keys import ensure_secret_keys
from core.services.startup import DatabaseUnavailableError, prepare_database

# Spelled out, because __name__ is "__main__" when run with -m.
logger = logging.getLogger("config.entrypoint")

BASE_DIR = Path(__file__).resolve().parent.parent

# What each role runs, after this Python interpreter. Add new roles here.
ROLES: dict[str, tuple[str, ...]] = {
    "web": ("-m", "gunicorn", "--config", "python:config.gunicorn", "config.wsgi"),
    # Django's development server, for compose.dev.yaml. Never use it in production.
    "runserver": ("manage.py", "runserver", "0.0.0.0:8000"),
}

EXIT_DATABASE_UNAVAILABLE = 1
EXIT_CONFIGURATION_ERROR = 2


def role_command(role: str, extra: Sequence[str]) -> list[str]:
    """Return the command line that runs ``role`` with the ``extra`` arguments."""
    return [sys.executable, *ROLES[role], *extra]


def parse_args(argv: Sequence[str]) -> tuple[str, list[str]]:
    """Return the role, and the arguments to pass on to its command."""
    parser = argparse.ArgumentParser(
        prog="python -m config.entrypoint",
        description="Prepare the app, then run a container role.",
    )
    parser.add_argument("role", choices=ROLES, help="The role this container runs.")
    parser.add_argument(
        "extra",
        nargs=argparse.REMAINDER,
        help="Arguments passed on to the role's command.",
    )
    namespace = parser.parse_args(argv)
    return str(namespace.role), [str(arg) for arg in namespace.extra]


def exit_on_signal(signum: int, frame: FrameType | None) -> NoReturn:
    """Exit with the conventional 128 + signal code.

    PID 1 ignores SIGTERM unless it handles it, so without this ``docker stop`` would
    hang while the database is being prepared.
    """
    raise SystemExit(128 + signum)


def main(argv: Sequence[str] | None = None) -> int:
    """Prepare the app and become the role. Returns an exit code only on failure."""
    role, extra = parse_args(sys.argv[1:] if argv is None else argv)
    signal.signal(signal.SIGTERM, exit_on_signal)

    # A key in .env must count as set, so read the file before looking for keys.
    load_dotenv(BASE_DIR / ".env")
    try:
        ensure_secret_keys()
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")
        if not apps.ready:
            django.setup()
    except ImproperlyConfigured as error:
        # The message says what to fix; a traceback would only bury it.
        logger.error("%s", error)
        return EXIT_CONFIGURATION_ERROR

    try:
        prepare_database(settings.DB_WAIT_SECONDS)
    except DatabaseUnavailableError as error:
        logger.error("%s", error)
        return EXIT_DATABASE_UNAVAILABLE

    # The role opens its own connections.
    connections.close_all()
    command = role_command(role, extra)
    logger.info("Starting the %s role", role)
    # Buffered output is lost at exec unless it is flushed first.
    sys.stdout.flush()
    sys.stderr.flush()
    os.execv(command[0], command)  # nosec B606  # this interpreter, arguments from ROLES
    return 0  # only reached in tests, which replace execv


if __name__ == "__main__":
    sys.exit(main())
