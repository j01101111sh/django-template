"""The 500 Internal Server Error page."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def server_error(request: HttpRequest) -> HttpResponse:
    """Custom 500 Internal Server Error handler.

    Args:
        request: The HTTP request.

    Returns:
        HttpResponse: The rendered 500 error page.
    """
    return render(request, "errors/500.html", status=500)
