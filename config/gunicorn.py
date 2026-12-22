"""Gunicorn settings, loaded with ``gunicorn --config python:config.gunicorn``."""

import os
import socket

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

from django.conf import settings  # needs the variable above

# Gunicorn's own messages get the same format and redaction as the app's.
logconfig_dict = settings.LOGGING

# [::] accepts IPv4 too, and some hosts' private networks use only IPv6. Kernels with
# IPv6 turned off need the IPv4 address.
_host = "[::]" if socket.has_dualstack_ipv6() else "0.0.0.0"  # nosec B104  # a container port is private until published
bind = f"{_host}:{settings.PORT}"

# The socket for Gunicorn's gunicornc tool would go in the home directory, which the
# image's user cannot write.
control_socket_disable = True
