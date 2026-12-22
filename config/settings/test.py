"""Settings for the test suite (pytest uses these)."""

import os

# Tests expect the defaults, whatever .env sets. The settings below read these when
# they are imported, and a blank value wins over .env and counts as unset.
for _name in (
    "ADMIN_PASSWORD",
    "ADMIN_URL",
    "ADMIN_USERNAME",
    "APP_BASE_URL",
    "CLIENT_IP_HEADER",
    "CSP_REPORT_ONLY",
    "DEFAULT_FROM_EMAIL",
    "EMAIL_URL",
    "EXTRA_ALLOWED_HOSTS",
    "LOGIN_FAILURE_WINDOW_SECONDS",
    "LOGIN_MAX_FAILURES_PER_IP",
    "LOGIN_MAX_FAILURES_PER_USERNAME",
    "NOTIFICATION_MAX_AGE_DAYS",
    "NOTIFICATION_MAX_PER_USER",
    "SECURE_HSTS_INCLUDE_SUBDOMAINS",
    "SECURE_HSTS_PRELOAD",
    "SECURE_HSTS_SECONDS",
    "SECURE_SSL_REDIRECT",
    "SIGNUP_MAX_PER_IP",
    "SIGNUP_WINDOW_SECONDS",
):
    os.environ[_name] = ""

from config.env import env  # noqa: E402  # after the loop above
from config.settings.base import *  # noqa: E402, F403  # extends the base settings
from config.settings.base import LOGGING, TEMPLATES  # noqa: E402  # as above

# A fast, insecure hasher keeps user-creating tests quick. Never use it elsewhere.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Tests check logs with caplog, and report no errors whatever .env says.
LOGGING["handlers"]["console"] = {"class": "logging.NullHandler"}
SENTRY_DSN = ""

# django_coverage_plugin measures templates only when template debugging is on.
TEMPLATES[0]["OPTIONS"]["debug"] = True

# Nothing is collected into STATIC_ROOT in tests, so WhiteNoise looks files up per
# request (as with DEBUG on) instead of warning that the directory is missing.
WHITENOISE_AUTOREFRESH = True

env.check_required(production=False)
