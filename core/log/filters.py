"""Filters on the console handler: add the request ID, then mask secrets."""

import logging
from typing import override

from django.http import HttpRequest

from config.env import env
from core.log.context import NO_REQUEST_ID, REQUEST_ID_META_KEY, current_request_id
from core.log.redaction import REDACTED, is_secret_name, redact, register_secrets

# What every record has. Anything else came from ``extra=``.
_STANDARD_ATTRS = frozenset(vars(logging.makeLogRecord({}))) | {
    "message",
    "asctime",
    "request_id",
}


def record_extras(record: logging.LogRecord) -> dict[str, object]:
    """Return what was added to ``record`` through ``extra=``."""
    return {
        key: value for key, value in vars(record).items() if key not in _STANDARD_ATTRS
    }


class RequestIdFilter(logging.Filter):
    """Add ``request_id`` to every record."""

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        """Set ``record.request_id`` and keep the record.

        Django logs some 4xx responses after the middleware has finished. Those
        records carry the request, which still has its ID.
        """
        request_id = current_request_id.get()
        request = getattr(record, "request", None)
        if request_id == NO_REQUEST_ID and isinstance(request, HttpRequest):
            request_id = request.META.get(REQUEST_ID_META_KEY, NO_REQUEST_ID)
        record.request_id = request_id
        return True


class SecretRedactionFilter(logging.Filter):
    """Mask secrets in a record's message, traceback, stack and extras."""

    def __init__(self) -> None:
        """Learn the values of the secret environment variables."""
        super().__init__()
        register_secrets(env.secret_values())

    @override
    def filter(self, record: logging.LogRecord) -> bool:
        """Replace the record's text with masked copies and keep the record."""
        try:
            message = record.getMessage()
        except Exception:
            # A bad format string must not break the code that logged it.
            message = f"{record.msg} {record.args!r}"
        record.msg = redact(message)
        record.args = None
        if bool(record.exc_info) and not bool(record.exc_text):
            # Formatters reuse exc_text, so they never see the unmasked traceback.
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if bool(record.exc_text):
            record.exc_text = redact(record.exc_text)
        if bool(record.stack_info):
            record.stack_info = redact(record.stack_info)
        for key, value in record_extras(record).items():
            if is_secret_name(key):
                setattr(record, key, REDACTED)
            elif isinstance(value, str):
                setattr(record, key, redact(value))
        return True
