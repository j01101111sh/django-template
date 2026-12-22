"""Settings shared by every environment.

Every value that varies between environments is read through ``config.env.env``,
which registers it for the configuration reference. The environment modules
(``dev``, ``test``, ``prod``) import everything from here and override what they need.
"""

from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from config.database import DATABASE_CHOICES, cache_from_url, database_from_url
from config.env import env

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Load variables from a local .env file. Real environment variables always win.
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = env.get_str(
    "SECRET_KEY",
    default="django-insecure-dev-only-change-me",
    description="Django secret key used for signing. Changing it logs everyone out.",
    required_in_prod=True,
    secret=True,
)

DEBUG = False

ALLOWED_HOSTS = env.get_list(
    "ALLOWED_HOSTS",
    default=[],
    description="Comma-separated host names the site is served from.",
    required_in_prod=True,
)

CSRF_TRUSTED_ORIGINS = env.get_list(
    "CSRF_TRUSTED_ORIGINS",
    default=[],
    description="Comma-separated origins, with scheme, trusted for unsafe requests "
    "such as form posts.",
)

# The product's display name lives here only; no code or module names it.
SITE_NAME = env.get_str(
    "SITE_NAME",
    default="Django Template",
    description="Display name shown in page titles, the navigation bar and the footer.",
)

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "crispy_forms",
    "crispy_bootstrap5",
    "core",
    "accounts",
    "blog",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise's documentation asks for it directly after SecurityMiddleware.
    "whitenoise.middleware.WhiteNoiseMiddleware",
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
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.layout.layout",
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
    "PostgreSQL, or sqlite:///db.sqlite3 for SQLite. Wins over the PG* variables.",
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
    DATABASES["default"] = database_from_url(DATABASE_URL, base_dir=BASE_DIR)
elif PGDATABASE:
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": PGDATABASE,
        "USER": PGUSER,
        "PASSWORD": PGPASSWORD,
        "HOST": PGHOST,
        "PORT": PGPORT,
    }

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

# Custom User Model
AUTH_USER_MODEL = "accounts.User"

# Login and Logout Redirect URLs
LOGIN_URL = "login"  # Points to the named URL pattern 'login'
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

# Logging Configuration
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

LOG_LEVEL = env.get_str(
    "LOG_LEVEL",
    default="WARNING",
    description="Lowest level written to the log file: DEBUG, INFO, WARNING, ERROR "
    "or CRITICAL.",
)
LOG_BACKUP_INTERVAL_HOURS = env.get_int(
    "LOG_BACKUP_INTERVAL_HOURS",
    default=1,
    description="Hours between log file rotations.",
)
LOG_BACKUP_COUNT = env.get_int(
    "LOG_BACKUP_COUNT",
    default=24 * 30,
    description="Number of rotated log files to keep.",
)

# Typed loosely so environment modules can override single options.
LOGGING: dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} [{levelname}] {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "file": {
            "level": LOG_LEVEL,
            "class": "logging.handlers.TimedRotatingFileHandler",
            "filename": LOGS_DIR / "django.log",
            "formatter": "verbose",
            "when": "H",
            "interval": LOG_BACKUP_INTERVAL_HOURS,
            "backupCount": LOG_BACKUP_COUNT,
        },
    },
    "root": {
        "handlers": ["file"],
        "level": "WARNING",
    },
    "loggers": {
        "django": {
            "handlers": ["file"],
            "level": "INFO",
            "propagate": False,
        },
        "django.db.backends": {
            "handlers": ["file"],
            "level": "DEBUG",  # Only logs SQL if DEBUG=True in settings
            "propagate": False,
        },
        "django.request": {
            "handlers": ["file"],
            "level": "WARNING",  # Logs 4xx as WARNING, 5xx as ERROR
            "propagate": False,
        },
        "django.security": {
            "handlers": ["file"],
            "level": "INFO",
            "propagate": False,
        },
        "config": {
            "handlers": ["file"],
            "level": "INFO",
            "propagate": False,
        },
        "core": {
            "handlers": ["file"],
            "level": "INFO",
            "propagate": False,
        },
        "accounts": {
            "handlers": ["file"],
            "level": "INFO",
            "propagate": False,
        },
        "blog": {
            "handlers": ["file"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

ADMIN_URL = env.get_str(
    "ADMIN_URL",
    default="admin/",
    description="Reserved for the admin's URL path. Not used yet: the admin is always "
    "served at admin/.",
)

# Crispy Forms
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# Caching: Redis by default, or a database table. See docs/database-and-cache.md.
REDIS_URL = env.get_str(
    "REDIS_URL",
    default="",
    description="Redis connection URL for the cache, such as redis://host:6379/0. "
    "When empty, the cache is a database table.",
    secret=True,
)
CACHES = {"default": cache_from_url(REDIS_URL)}
