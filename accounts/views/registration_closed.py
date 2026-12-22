"""The answer to someone who cannot create an account."""

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from accounts.services.registration import invites_allowed


def registration_closed(request: HttpRequest) -> HttpResponse:
    """Say whether an invite would help."""
    return render(
        request,
        "registration/signup_closed.html",
        {"invites_allowed": invites_allowed()},
        status=403,
    )
