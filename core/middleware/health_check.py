"""Middleware that answers the health endpoints before anything else runs."""

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from core.health_paths import HEALTHZ_PATH, READYZ_PATH
from core.views import HealthzView, ReadyzView


class HealthCheckMiddleware:
    """Serve ``/healthz`` and ``/readyz`` without the layers below.

    Probes often use a host name that is not in ``ALLOWED_HOSTS``, and must not
    depend on HTTPS redirects, sessions or authentication. Being outside the
    URLconf, they also stay clear of any login rule added there later.
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Wrap ``get_response``, the next layer."""
        self.get_response = get_response
        self.views: dict[str, Callable[..., HttpResponse]] = {
            HEALTHZ_PATH: HealthzView.as_view(),
            READYZ_PATH: ReadyzView.as_view(),
        }

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Answer a probe, or pass any other request on."""
        view = self.views.get(request.path_info)
        if view is None:
            return self.get_response(request)
        return view(request)
