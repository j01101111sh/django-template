"""Middleware that gives every request an ID for its log lines."""

import secrets
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from core.log.context import REQUEST_ID_META_KEY, current_request_id

# The response header that carries the ID, so it can be quoted in a bug report.
REQUEST_ID_HEADER = "X-Request-ID"


class RequestIdMiddleware:
    """Set a new request ID for the duration of each request.

    An ``X-Request-ID`` header sent by the client is ignored, so nobody can make
    their requests look like someone else's.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Wrap ``get_response``, the next layer."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Handle ``request`` under its own ID and return the ID in a header."""
        request_id = secrets.token_hex(8)
        request.META[REQUEST_ID_META_KEY] = request_id
        token = current_request_id.set(request_id)
        try:
            response = self.get_response(request)
        finally:
            current_request_id.reset(token)
        response[REQUEST_ID_HEADER] = request_id
        return response
