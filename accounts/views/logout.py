"""Signing out."""

from typing import Any, override

from django.contrib import messages
from django.contrib.auth.views import LogoutView as DjangoLogoutView
from django.http import HttpRequest
from django.template.response import TemplateResponse


class LogoutView(DjangoLogoutView):
    """End the session. Only a POST does, so that a link or an image cannot."""

    @override
    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> TemplateResponse:
        """Sign out, then confirm it on the next page."""
        response = super().post(request, *args, **kwargs)
        messages.success(request, "You are logged out.")
        return response
