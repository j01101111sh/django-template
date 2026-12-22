"""Settings for local development (``manage.py`` uses these by default)."""

from config.env import env
from config.settings.base import *  # noqa: F403  # extends the base settings
from config.settings.base import ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS

DEBUG = True

# Editors and Codespaces forward the development server to other addresses, and can
# pass a request on with localhost as its host.
ALLOWED_HOSTS = [
    *ALLOWED_HOSTS,
    "localhost",
    "127.0.0.1",
    "[::1]",
    ".app.github.dev",
]
CSRF_TRUSTED_ORIGINS = [
    *CSRF_TRUSTED_ORIGINS,
    "http://localhost:8000",
    "https://localhost:8000",
    "https://*.app.github.dev",
]

env.check_required(production=False)
