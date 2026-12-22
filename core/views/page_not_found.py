"""The 404 Page Not Found page."""

import logging

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

logger = logging.getLogger(__name__)


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    """Custom 404 Page Not Found handler.

    Args:
        request: The HTTP request.
        exception: The exception that triggered this error.

    Returns:
        HttpResponse: The rendered 404 error page.
    """
    logger.warning("404 Not Found: %s", request.path)
    return render(request, "errors/404.html", status=404)
