"""The 403 Permission Denied page."""

import logging

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

logger = logging.getLogger(__name__)


def permission_denied(request: HttpRequest, exception: Exception) -> HttpResponse:
    """Custom 403 Permission Denied handler.

    Args:
        request: The HTTP request.
        exception: The exception that triggered this error.

    Returns:
        HttpResponse: The rendered 403 error page.
    """
    logger.warning("403 Permission Denied: %s", request.path)
    return render(request, "errors/403.html", status=403)
