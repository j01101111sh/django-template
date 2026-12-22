"""The 500 Internal Server Error page."""

import logging

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

logger = logging.getLogger(__name__)


def server_error(request: HttpRequest) -> HttpResponse:
    """Custom 500 Internal Server Error handler.

    Args:
        request: The HTTP request.

    Returns:
        HttpResponse: The rendered 500 error page.
    """
    logger.error("500 Internal Server Error")
    return render(request, "errors/500.html", status=500)
