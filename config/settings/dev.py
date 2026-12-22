"""Settings for local development (``manage.py`` uses these by default)."""

from config.env import env
from config.settings.base import *  # noqa: F403  # extends the base settings

DEBUG = True

env.check_required(production=False)
