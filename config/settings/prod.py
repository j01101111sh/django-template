"""Settings for production (the WSGI and ASGI entry points use these)."""

from config.env import env
from config.settings.base import *  # noqa: F403  # extends the base settings

DEBUG = False

# collectstatic writes compressed files with a content hash in their names, and
# WhiteNoise serves them with far-future cache headers.
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Fail at startup, naming every missing variable, rather than run on dev defaults.
env.check_required(production=True)
