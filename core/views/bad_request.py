"""The 400 Bad Request page."""

import logging

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

logger = logging.getLogger(__name__)


def bad_request(request: HttpRequest, exception: Exception) -> HttpResponse:
    """Custom 400 Bad Request handler.

    Args:
        request: The HTTP request.
        exception: The exception that triggered this error.

    Returns:
        HttpResponse: The rendered 400 error page.
    """
    logger.warning("400 Bad Request: %s", exception)
    return render(request, "errors/400.html", status=400)
