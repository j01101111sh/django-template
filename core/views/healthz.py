"""Liveness endpoint: is the web process up?"""

from django.http import HttpRequest, JsonResponse
from django.utils.cache import add_never_cache_headers
from django.views import View


class HealthzView(View):
    """Answer 200 whenever the process can serve a request.

    It touches nothing else, so a database outage never gets a healthy web
    container restarted.
    """

    def get(self, request: HttpRequest) -> JsonResponse:
        """Return ``{"status": "ok"}``."""
        response = JsonResponse({"status": "ok"})
        add_never_cache_headers(response)
        return response
