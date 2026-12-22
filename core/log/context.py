"""The ID of the request in progress, shared with log records.

A ``ContextVar`` keeps the ID per thread and per asyncio task, so concurrent
requests never see each other's.
"""

from contextvars import ContextVar

# Shown on lines logged outside a request, such as at startup or by a command.
NO_REQUEST_ID = "-"

# Where the middleware also keeps the ID, in ``request.META``.
REQUEST_ID_META_KEY = "core.request_id"

current_request_id: ContextVar[str] = ContextVar("request_id", default=NO_REQUEST_ID)
