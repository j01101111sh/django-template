"""Gunicorn settings, loaded with ``gunicorn --config python:config.gunicorn``."""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

from django.conf import settings  # needs the variable above

# Gunicorn's own messages get the same format and redaction as the app's.
logconfig_dict = settings.LOGGING
