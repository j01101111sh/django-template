"""The answer to an invite or setup link that does not work."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def invalid_link(request: HttpRequest) -> HttpResponse:
    """Give one answer for every reason, so that it tells nothing about the link."""
    return render(request, "registration/invalid_link.html", status=404)
