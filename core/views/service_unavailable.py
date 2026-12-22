"""The 503 Service Unavailable page."""

import logging

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

logger = logging.getLogger(__name__)


def service_unavailable(
    request: HttpRequest,
    exception: Exception | None = None,
) -> HttpResponse:
    """Custom 503 Service Unavailable view.

    Note: Django does not have a default handler for 503. This view can be used
    by custom middleware (e.g., for maintenance mode) or manual triggers.

    Args:
        request: The HTTP request.
        exception: Optional exception details.

    Returns:
        HttpResponse: The rendered 503 error page.
    """
    logger.error("503 Service Unavailable")
    return render(request, "errors/503.html", status=503)
