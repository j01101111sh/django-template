"""Settings shared by every environment.

Every value that varies between environments is read through ``config.env.env``,
which registers it for the configuration reference. The environment modules
(``dev``, ``test``, ``prod``) import everything from here and override what they need.
"""

from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from config.base_url import (
    DEFAULT_BASE_URL,
    allowed_hosts,
    is_https,
    parse_base_url,
    parse_extra_hosts,
    trusted_origins,
)
from config.csp import content_security_policy
from config.database import DATABASE_CHOICES, cache_from_url, database_from_url
from config.env import env
from config.hardening import (
    DEFAULT_ADMIN_URL,
    check_https_options,
    parse_admin_url,
    parse_header_name,
)
from config.log_config import (
    build_logging,
    parse_format,
    parse_level,
    parse_logger_levels,
)
from config.mail import mailers_from_url
from config.runtime_settings import register_runtime_settings
from config.secret_keys import DATA_DIR_DESCRIPTION, load_saved_keys

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Load variables from a local .env file. Real environment variables always win.
load_dotenv(BASE_DIR / ".env")

# Joining an absolute path replaces BASE_DIR, and joining an empty one keeps it.
DATA_DIR = BASE_DIR / env.get_str(
    "DATA_DIR",
    default="",
    description=DATA_DIR_DESCRIPTION,
)

# Commands run beside the entrypoint, such as `docker exec`, need the keys it saved.
load_saved_keys(DATA_DIR)

SECRET_KEY = env.get_str(
    "SECRET_KEY",
    default="django-insecure-dev-only-change-me",
    description="Django secret key used for signing. Changing it logs everyone out. "
    "The Docker image generates one when it is empty.",
    required_in_prod=True,
    secret=True,
)

DEBUG = False

# The site's address, and what follows from it. See docs/base-url.md.
APP_BASE_URL = env.get_parsed(
    "APP_BASE_URL",
    parser=parse_base_url,
    type_name="url",
    default=DEFAULT_BASE_URL,
    description="The address people use to reach the site, such as "
    "`https://www.example.com`. Allowed hosts, trusted origins, secure cookies and "
    "proxy settings follow from it.",
    required_in_prod=True,
)
EXTRA_ALLOWED_HOSTS = env.get_parsed(
    "EXTRA_ALLOWED_HOSTS",
    parser=parse_extra_hosts,
    type_name="list",
    default=[],
    description="Comma-separated other hosts that reach the same site, each with an "
    "optional port.",
)
TRUST_PROXY_HEADERS = env.get_bool(
    "TRUST_PROXY_HEADERS",
    default=True,
    description="Whether an https site believes the X-Forwarded-Proto header. Turn it "
    "off if no proxy in front of the app sets that header itself.",
)

_https = is_https(APP_BASE_URL)
ALLOWED_HOSTS = allowed_hosts(APP_BASE_URL, EXTRA_ALLOWED_HOSTS)
CSRF_TRUSTED_ORIGINS = trusted_origins(APP_BASE_URL, EXTRA_ALLOWED_HOSTS)
SESSION_COOKIE_SECURE = _https
CSRF_COOKIE_SECURE = _https
SECURE_PROXY_SSL_HEADER = (
    ("HTTP_X_FORWARDED_PROTO", "https") if _https and TRUST_PROXY_HEADERS else None
)

# HTTPS options, off until chosen. See docs/security.md.
SECURE_HSTS_SECONDS = env.get_int(
    "SECURE_HSTS_SECONDS",
    default=0,
    description="How long browsers must insist on HTTPS after a visit (HSTS), in "
    "seconds. 0 turns it off. Hard to undo.",
)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.get_bool(
    "SECURE_HSTS_INCLUDE_SUBDOMAINS",
    default=False,
    description="Whether HSTS also covers every subdomain of the site's host.",
)
SECURE_HSTS_PRELOAD = env.get_bool(
    "SECURE_HSTS_PRELOAD",
    default=False,
    description="Whether browsers may ship the host in their built-in HSTS list. Very "
    "hard to undo.",
)
SECURE_SSL_REDIRECT = env.get_bool(
    "SECURE_SSL_REDIRECT",
    default=False,
    description="Whether the app redirects HTTP to HTTPS itself. Leave it off if the "
    "proxy does so.",
)
check_https_options(
    https=_https,
    hsts_seconds=SECURE_HSTS_SECONDS,
    hsts_include_subdomains=SECURE_HSTS_INCLUDE_SUBDOMAINS,
    hsts_preload=SECURE_HSTS_PRELOAD,
    ssl_redirect=SECURE_SSL_REDIRECT,
)

# Django's defaults, repeated so that an upgrade cannot loosen them unnoticed.
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# The content security policy. See docs/csp.md.
CSP_REPORT_ONLY = env.get_bool(
    "CSP_REPORT_ONLY",
    default=False,
    description="Whether browsers only report what the content security policy would "
    "block, in their console. For finding problems.",
)
SECURE_CSP = {} if CSP_REPORT_ONLY else content_security_policy()
SECURE_CSP_REPORT_ONLY = content_security_policy() if CSP_REPORT_ONLY else {}

ADMIN_URL = env.get_parsed(
    "ADMIN_URL",
    parser=parse_admin_url,
    type_name="str",
    default=DEFAULT_ADMIN_URL,
    description="URL path of the admin.",
)

# Settings staff can change in the admin. Read them with
# core.services.runtime_settings, not from here. See docs/runtime-settings.md.
register_runtime_settings(env)

FIELD_ENCRYPTION_KEY = env.get_str(
    "FIELD_ENCRYPTION_KEY",
    default="",
    description="Fernet key that encrypts secret runtime settings in the database. "
    "Needed only to save one. Saved secrets are unreadable without it. The Docker "
    "image generates one when it is empty and DATA_DIR is on a volume.",
    secret=True,
)

# What is running, for the footer and the admin. See docs/releasing.md.
APP_VERSION = env.get_str(
    "APP_VERSION",
    default="dev",
    description="Version of the running image, such as 1.2.3 or edge. The image build "
    "sets it; do not set it yourself.",
)
APP_COMMIT = env.get_str(
    "APP_COMMIT",
    default="",
    description="Git commit of the running image. The image build sets it; do not set "
    "it yourself.",
)
RAILWAY_GIT_COMMIT_SHA = env.get_str(
    "RAILWAY_GIT_COMMIT_SHA",
    default="",
    description="Git commit that Railway deployed. Railway sets it, and it is used when "
    "APP_COMMIT is empty.",
)
APP_COMMIT = APP_COMMIT or RAILWAY_GIT_COMMIT_SHA

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "core",
    "accounts",
    "notifications",
    "blog",
]

MIDDLEWARE = [
    # First, so that every log line of a request has its ID and the full duration.
    "core.middleware.RequestIdMiddleware",
    # Before host validation, sessions and authentication, so probes skip them all.
    "core.middleware.HealthCheckMiddleware",
    "core.middleware.RequestSummaryMiddleware",
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise's documentation asks for it directly after SecurityMiddleware.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "core.middleware.FeatureGateMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

# Typed loosely so environment modules can override single options.
TEMPLATES: list[dict[str, Any]] = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.csp",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.layout.layout",
                "notifications.context_processors.unread.unread_notifications",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database: PostgreSQL by default, or SQLite. See docs/database-and-cache.md.
DATABASE_URL = env.get_str(
    "DATABASE_URL",
    default="",
    description="Database connection URL: postgres://user:password@host:5432/name for "
    "PostgreSQL, or sqlite:///db.sqlite3 for SQLite, in DATA_DIR. Wins over the PG* "
    "variables.",
    required_everywhere=True,
    hint=DATABASE_CHOICES,
    alternative="PGDATABASE",
    secret=True,
)
PGDATABASE = env.get_str(
    "PGDATABASE",
    default="",
    description="PostgreSQL database name. Used with the other PG* variables when "
    "DATABASE_URL is not set.",
)
PGUSER = env.get_str("PGUSER", default="", description="PostgreSQL user.")
PGPASSWORD = env.get_str(
    "PGPASSWORD",
    default="",
    description="PostgreSQL password.",
    secret=True,
)
PGHOST = env.get_str("PGHOST", default="", description="PostgreSQL host.")
PGPORT = env.get_int("PGPORT", default=5432, description="PostgreSQL port.")

# With neither set this stays empty, and the environment modules stop startup through
# env.check_required, which can then name every missing variable at once.
DATABASES: dict[str, Any] = {}
if DATABASE_URL:
    DATABASES["default"] = database_from_url(DATABASE_URL, base_dir=DATA_DIR)
elif PGDATABASE:
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": PGDATABASE,
        "USER": PGUSER,
        "PASSWORD": PGPASSWORD,
        "HOST": PGHOST,
        "PORT": PGPORT,
    }

# Container startup. See docs/docker.md.
DB_WAIT_SECONDS = env.get_int(
    "DB_WAIT_SECONDS",
    default=60,
    description="How long a starting container waits for PostgreSQL, in seconds.",
)
PORT = env.get_int(
    "PORT",
    default=8000,
    description="Port that Gunicorn listens on.",
)

# Dotted paths of callables that take no arguments. Every container start runs them
# after migrating, in this order, so running one again must change nothing.
STARTUP_HOOKS = ["accounts.services.first_admin.ensure_first_admin"]

# Signing in. See docs/accounts.md.
AUTHENTICATION_BACKENDS = ["accounts.backends.ThrottledModelBackend"]
LOGIN_MAX_FAILURES_PER_USERNAME = env.get_int(
    "LOGIN_MAX_FAILURES_PER_USERNAME",
    default=5,
    description="Failed sign-ins after which a username is locked out.",
)
LOGIN_MAX_FAILURES_PER_IP = env.get_int(
    "LOGIN_MAX_FAILURES_PER_IP",
    default=20,
    description="Failed sign-ins after which an IP address is locked out.",
)
LOGIN_FAILURE_WINDOW_SECONDS = env.get_int(
    "LOGIN_FAILURE_WINDOW_SECONDS",
    default=900,
    description="How long failed sign-ins count, in seconds. A lockout ends when the "
    "first of them is this old.",
)
CLIENT_IP_HEADER = env.get_parsed(
    "CLIENT_IP_HEADER",
    parser=parse_header_name,
    type_name="str",
    default="",
    description="Header in which the proxy passes on the visitor's IP address, such as "
    "X-Forwarded-For or X-Real-IP. An https site without it has no limit per address.",
)

# Creating accounts. See docs/accounts.md.
ADMIN_USERNAME = env.get_str(
    "ADMIN_USERNAME",
    default="",
    description="Username of the administrator that a starting container creates if "
    "the site has none. Used with ADMIN_PASSWORD.",
)
ADMIN_PASSWORD = env.get_str(
    "ADMIN_PASSWORD",
    default="",
    description="Password of that administrator. Remove it after the first start.",
    secret=True,
)
SIGNUP_MAX_PER_IP = env.get_int(
    "SIGNUP_MAX_PER_IP",
    default=5,
    description="Accounts that one IP address can create in each window while "
    "REGISTRATION_MODE is open. If addresses are unknown, all visitors share the "
    "limit.",
)
SIGNUP_WINDOW_SECONDS = env.get_int(
    "SIGNUP_WINDOW_SECONDS",
    default=3600,
    description="Length of that window, in seconds.",
)

# Notifications. See docs/notifications.md.
NOTIFICATION_MAX_AGE_DAYS = env.get_int(
    "NOTIFICATION_MAX_AGE_DAYS",
    default=90,
    description="Days to keep a notification, read or not. Older ones are deleted when "
    "the same person gets a new one. 0 keeps them.",
)
NOTIFICATION_MAX_PER_USER = env.get_int(
    "NOTIFICATION_MAX_PER_USER",
    default=200,
    description="Notifications to keep for each person. A new one replaces the oldest. "
    "0 sets no limit.",
)

# How long a password reset link works, in seconds.
PASSWORD_RESET_TIMEOUT = 24 * 60 * 60

# Mail. See docs/accounts.md.
EMAIL_URL = env.get_str(
    "EMAIL_URL",
    default="",
    description="Mail server: smtp://user:password@host:587 or "
    "smtps://user:password@host:465, or console: to print mail. When empty, the app "
    "sends no mail and password reset by email is off.",
    secret=True,
)
MAILERS = mailers_from_url(EMAIL_URL)
DEFAULT_FROM_EMAIL = env.get_str(
    "DEFAULT_FROM_EMAIL",
    default="webmaster@localhost",
    description="Sender of the mail that the app sends.",
)

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Internationalization
LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Define where you will put your source static files (e.g., global css/js)
STATICFILES_DIRS = [
    BASE_DIR / "static",
]

# Written by `npm run build`. The `frontend` template tags read it to find the hashed
# file names. See docs/frontend.md.
FRONTEND_MANIFEST_PATH = BASE_DIR / "static" / "dist" / "manifest.json"

# Custom User Model
AUTH_USER_MODEL = "accounts.User"

# Login and Logout Redirect URLs
LOGIN_URL = "login"  # Points to the named URL pattern 'login'
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

# Logging and error reporting. See docs/logging.md and docs/error-reporting.md.
LOG_LEVEL = parse_level(
    env.get_str(
        "LOG_LEVEL",
        default="INFO",
        description="Lowest level to log: DEBUG, INFO, WARNING, ERROR or CRITICAL.",
    ),
)
LOG_LEVELS = parse_logger_levels(
    env.get_list(
        "LOG_LEVELS",
        default=[],
        description="Comma-separated levels for single loggers, such as "
        "blog=DEBUG,django.request=ERROR. They win over LOG_LEVEL.",
    ),
)
LOG_FORMAT = env.get_str(
    "LOG_FORMAT",
    default="",
    description="text or json. When empty: json in production, text elsewhere.",
)
LOGGING = build_logging(
    level=LOG_LEVEL,
    log_format=parse_format(LOG_FORMAT or "text"),
    logger_levels=LOG_LEVELS,
)

SLOW_REQUEST_MS = env.get_int(
    "SLOW_REQUEST_MS",
    default=2000,
    description="Requests that take at least this many milliseconds log a summary "
    "line. 0 logs every request.",
)

SENTRY_DSN = env.get_str(
    "SENTRY_DSN",
    default="",
    description="Sentry project DSN. When empty, no errors are reported.",
    secret=True,
)
SENTRY_ENVIRONMENT = "development"

# Caching: Redis by default, or a database table. See docs/database-and-cache.md.
REDIS_URL = env.get_str(
    "REDIS_URL",
    default="",
    description="Redis connection URL for the cache, such as redis://host:6379/0. "
    "When empty, the cache is a database table.",
    secret=True,
)
CACHES = {"default": cache_from_url(REDIS_URL)}
