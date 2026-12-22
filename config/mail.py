"""Build the ``MAILERS`` setting from ``EMAIL_URL``."""

from typing import Any
from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured

_BACKENDS = "django.core.mail.backends"
# Each scheme's port and TLS option: STARTTLS after connecting, or TLS from the start.
_SMTP = {"smtp": (587, "use_tls"), "smtps": (465, "use_ssl")}


def _required(host: str | None) -> str:
    """Return ``host``, or raise ``ValueError`` if there is none."""
    if host is None:
        raise ValueError("no host")
    return host


def mailers_from_url(url: str) -> dict[str, dict[str, Any]]:
    """Return the ``MAILERS`` setting for ``url``.

    ``console:`` prints mail instead of sending it, for development. An empty ``url``
    leaves Django's default, and the app then sends no mail.

    Raises:
        ImproperlyConfigured: If ``url`` cannot be used. The message leaves it out,
            because it may hold a password.
    """
    if not url:
        return {"default": {"BACKEND": f"{_BACKENDS}.smtp.EmailBackend"}}
    if url == "console:":
        return {"default": {"BACKEND": f"{_BACKENDS}.console.EmailBackend"}}
    try:
        parts = urlsplit(url)
        default_port, tls_option = _SMTP[parts.scheme]
        port = parts.port or default_port
        host = _required(parts.hostname)
    except KeyError, ValueError:
        raise ImproperlyConfigured(
            "EMAIL_URL cannot be used. Set it to smtp://user:password@host:587, to "
            "smtps://user:password@host:465, or to console: to print mail.",
        ) from None
    return {
        "default": {
            "BACKEND": f"{_BACKENDS}.smtp.EmailBackend",
            "OPTIONS": {
                "host": host,
                "port": port,
                "username": unquote(parts.username or ""),
                "password": unquote(parts.password or ""),
                tls_option: True,
                "timeout": 10,
            },
        },
    }
