"""Settings for the test suite (pytest uses these)."""

from config.settings.base import *  # noqa: F403  # extends the base settings
from config.settings.base import LOGGING, TEMPLATES

# A fast, insecure hasher keeps user-creating tests quick. Never use it elsewhere.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# In-memory caching, so tests do not need the database cache table.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    },
}

# Tests write no log files.
LOGGING["handlers"]["file"] = {"class": "logging.NullHandler"}

# django_coverage_plugin measures templates only when template debugging is on.
TEMPLATES[0]["OPTIONS"]["debug"] = True

# Nothing is collected into STATIC_ROOT in tests, so WhiteNoise looks files up per
# request (as with DEBUG on) instead of warning that the directory is missing.
WHITENOISE_AUTOREFRESH = True
