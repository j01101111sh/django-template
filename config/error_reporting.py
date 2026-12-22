"""Optional error reporting to Sentry, off unless ``SENTRY_DSN`` is set.

Request data, users, the host name and local variables are never sent. Every string
that is sent goes through the same redaction as the logs.
"""

import logging
from typing import cast

import sentry_sdk
from sentry_sdk.types import Breadcrumb, Event, Hint
from sentry_sdk.utils import BadDsn

from core.log.redaction import REDACTED, is_secret_name, redact

logger = logging.getLogger(__name__)


def scrub[T](value: T) -> T:
    """Return ``value`` with secrets masked, at any depth."""
    result: object = value
    if isinstance(value, str):
        result = redact(value)
    elif isinstance(value, dict):
        result = {
            key: REDACTED if is_secret_name(str(key)) else scrub(item)
            for key, item in value.items()
        }
    elif isinstance(value, list | tuple):
        result = type(value)(scrub(item) for item in value)
    return cast("T", result)


def scrub_event(event: Event, hint: Hint) -> Event | None:
    """Drop personal data from an event and mask secrets in the rest."""
    event.pop("user", None)
    event.pop("request", None)
    event.pop("server_name", None)
    return scrub(event)


def scrub_breadcrumb(crumb: Breadcrumb, hint: Hint) -> Breadcrumb | None:
    """Mask secrets in a breadcrumb."""
    return scrub(crumb)


def start_error_reporting(dsn: str, *, environment: str) -> bool:
    """Start Sentry if ``dsn`` is set, and return whether it started."""
    if not dsn:
        return False
    try:
        sentry_sdk.init(
            dsn=dsn,
            environment=environment,
            before_send=scrub_event,
            before_breadcrumb=scrub_breadcrumb,
            # Do not collect what would only be dropped.
            data_collection={
                "user_info": False,
                "cookies": {"mode": "off"},
                "http_headers": {"request": {"mode": "off"}},
                "http_bodies": [],
                "url_query_params": {"mode": "off"},
                "database_query_data": False,
                "queues": False,
                "stack_frame_variables": False,
            },
            max_request_body_size="never",
            # Errors only: no traces and no session counts.
            traces_sample_rate=0.0,
            auto_session_tracking=False,
        )
    except BadDsn:
        # A typo in an optional feature must not stop the app.
        logger.warning("SENTRY_DSN is not a valid DSN, so error reporting is off")
        return False
    return True
