"""Middleware that logs one line for each slow request or server error."""

import logging
import time
from collections.abc import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse

logger = logging.getLogger(__name__)


class RequestSummaryMiddleware:
    """Log the method, path, status and duration of slow or failed requests.

    The query string is left out, because it can hold personal data.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Wrap ``get_response``, the next layer."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Time the request, and log it if it was slow or a server error."""
        started = time.monotonic()
        response = self.get_response(request)
        duration_ms = round((time.monotonic() - started) * 1000)
        slow = duration_ms >= settings.SLOW_REQUEST_MS
        if slow or response.status_code >= 500:
            logger.warning(
                "Request %s %s status=%d duration_ms=%d slow=%s",
                request.method,
                request.path,
                response.status_code,
                duration_ms,
                str(slow).lower(),
            )
        return response
